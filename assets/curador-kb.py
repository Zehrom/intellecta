"""Curador — instala o contrato de persistencia da(s) base(s) num projeto.

Uso:
    python curador-kb.py <projeto> [--base <rel> ...] [--lang ..] [--no-hook]   # dry-run
    python curador-kb.py <projeto> ... --write                                  # aplica
    python curador-kb.py <projeto> --remind                                     # hook SessionStart
    python curador-kb.py <projeto> --sync                                       # hook SessionEnd (ponte)
    python curador-kb.py --remind --if-contract    # hook do plugin: projeto = $CLAUDE_PROJECT_DIR ou cwd

Problema que resolve: a memoria nativa do agente nao garante comportamento
"sempre". Para o projeto SEMPRE registrar conhecimento na base (em vez de so na
memoria), a regra precisa morar onde o agente carrega TODA sessao. O Curador
planta isso em dois niveis:

  1. Contrato (CLAUDE.md + AGENTS.md): bloco idempotente, entre marcadores, que
     diz ao agente para gravar conhecimento duravel na base e consultar o indice
     antes de responder (index-first). Carregado em todo contexto.
  2. Hook (.claude/settings.json, SessionStart): reforco deterministico — roda
     `curador-kb.py <projeto> --remind` no inicio da sessao e injeta o lembrete.

Base fora da pasta do projeto (mundo drive ou ponte, ver mundo-kb.py): o contrato
diz onde ela mora de verdade; o lembrete do inicio de sessao da o caminho real nesta
maquina e, em ponte, sincroniza antes. Com alguma base em ponte, o Curador instala
tambem um hook SessionEnd que sincroniza ao sair — o que o agente gravou chega ao
Drive sem depender de lembrar.

Varias bases no mesmo projeto: o Curador DESCOBRE todas as `.kb.yml` sozinho, le
o papel (role/papel) de cada uma e a regra de roteamento (routing.rule), e escreve
UM contrato que lista as bases e diz qual usar. Voce nao configura nada novo — ele
le as etiquetas que ja existem.

Instalado como plugin do Claude Code: o plugin traz os dois hooks (hooks/hooks.json,
com ${CLAUDE_PLUGIN_ROOT}), que rodam em todo projeto com `--if-contract` — saem na
hora se o CLAUDE.md/AGENTS.md do projeto nao tem o contrato. Por isso, rodando de
dentro do cache de plugins, o Curador NAO grava hook no .claude/settings.json: o
caminho do cache muda a cada versao e o hook gravado apontaria para uma pasta que some.

Aditivo e idempotente: nunca sobrescreve conteudo existente; re-rodar nao duplica.
Dry-run por padrao; `--write` aplica. So edita texto/JSON do projeto, nunca a base.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md", "agents.md"}
START = "<!-- intellecta:curador:start -->"
END = "<!-- intellecta:curador:end -->"
ROLE_PT = {"personal": "pessoal", "official": "oficial", "single": ""}


def from_plugin_cache() -> bool:
    """Este script roda de uma copia instalada pelo marketplace de plugins do Claude Code?"""
    return "/plugins/cache/" in Path(__file__).resolve().as_posix()


def has_contract(project: Path) -> bool:
    """O projeto aceitou o contrato do Curador? Checagem barata, sem varrer a arvore."""
    for name in ("CLAUDE.md", "AGENTS.md"):
        f = project / name
        try:
            if f.is_file() and START in f.read_text(encoding="utf-8", errors="ignore"):
                return True
        except OSError:
            pass
    return False


def _mundo():
    """mundo-kb.py, ao lado deste script: onde a base mora (local | drive | ponte)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MUNDO = _mundo()


def where(base: Path) -> dict:
    """mundo, spec do Drive e o caminho real (None se o Drive nao esta acessivel)."""
    try:
        mundo = MUNDO.mundo_of(base) or "local"
    except SystemExit:
        mundo = "local"
    cfg = MUNDO.read_cfg(base)
    real = base
    if mundo == "drive":
        real = MUNDO.resolve_drive(cfg["drive"])
    return {"mundo": mundo, "drive": cfg["drive"], "real": real, "wiki": cfg["pasta_wiki"]}


def rel_to(project: Path, b: Path) -> str:
    """Caminho da base relativo ao projeto; absoluto quando ela mora fora dele."""
    if b == project:
        return "."
    try:
        return b.relative_to(project).as_posix()
    except ValueError:
        return b.as_posix()


def read_meta(base: Path) -> dict:
    """Le .kb.yml (chaves PT ou EN): name, role, language, descricao, routing.rule."""
    meta = {"name": base.name, "role": "", "lang": "", "desc": "", "rule": ""}
    f = base / ".kb.yml"
    if not f.exists():
        return meta
    in_routing = False
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"\s+#.*$", "", raw.rstrip())
        if not line.strip():
            continue
        indented = line[0] in " \t"
        m = re.match(r"\s*([\w]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip('"\'')
        if key == "routing":
            in_routing = True
            continue
        if in_routing and not indented:
            in_routing = False
        if in_routing and key in ("rule", "regra"):
            meta["rule"] = val
        elif not indented:
            if key in ("name", "nome"):
                meta["name"] = val
            elif key in ("role", "papel"):
                meta["role"] = val
            elif key in ("language", "idioma"):
                meta["lang"] = val
            elif key in ("description", "descricao"):
                meta["desc"] = val
    return meta


def count_entries(base: Path) -> int:
    n = 0
    for p in base.rglob("*.md"):
        if set(p.relative_to(base).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        n += 1
    return n


def find_bases(project: Path, rels: list[str]) -> list[Path]:
    if rels:
        out = []
        for rel in rels:
            cand = (project / rel).resolve()
            if cand.exists():
                out.append(cand)
        return out
    if (project / ".kb.yml").exists():
        return [project]
    hits = []
    for p in sorted(project.rglob(".kb.yml")):
        if set(p.relative_to(project).parts[:-1]) & EXCLUDE_DIRS:
            continue
        hits.append(p.parent)
    return hits


def contract(project: Path, bases: list[Path], lang: str) -> str:
    en = lang.lower().startswith("en")
    metas = [(b, read_meta(b)) for b in bases]
    rule = next((m["rule"] for _, m in metas if m["rule"]), "")

    def rel(b: Path) -> str:
        return rel_to(project, b)

    if len(bases) == 1:
        b, m = metas[0]
        r = rel(b)
        world = mundo_lines(r, where(b), en)
        if en:
            body = (
                f"## Knowledge base — Intellecta (Curador)\n\n"
                f"This project has an **Intellecta** knowledge base at `{r}`.\n\n"
                f"- **Always** record durable knowledge here (decisions, learnings, procedures, "
                f"findings) — not only in the agent's native memory.\n"
                f"- **Before answering** about the project, consult the base index first "
                f"(`{r}/README.md` / `llms.txt`) — index-first flow.\n"
                f"- Native memory is for personal/ephemeral hints; the project's shareable "
                f"knowledge lives in the base (versioned in git, becomes a wiki).\n"
                f"- When the base accrues noise (duplicates, orphans, drift), run the Curador: "
                f"`python <skill>/assets/intellecta-kb.py {r}` and tidy it conversationally.\n"
                f"{world}"
            )
        else:
            body = (
                f"## Base de conhecimento — Intellecta (Curador)\n\n"
                f"Este projeto tem uma base de conhecimento **Intellecta** em `{r}`.\n\n"
                f"- **Sempre** registre conhecimento durável aqui (decisões, aprendizados, "
                f"procedimentos, descobertas) — não apenas na memória nativa do agente.\n"
                f"- **Antes de responder** sobre o projeto, consulte o índice da base primeiro "
                f"(`{r}/README.md` / `llms.txt`) — fluxo index-first.\n"
                f"- A memória nativa serve para pistas pessoais/efêmeras; o conhecimento "
                f"compartilhável do projeto vive na base (versionada em git, vira wiki).\n"
                f"- Quando a base acumular ruído (duplicatas, órfãs, deriva), rode o Curador: "
                f"`python <skill>/assets/intellecta-kb.py {r}` e arrume conversando.\n"
                f"{world}"
            )
        return f"{START}\n{body}{END}\n"

    # multi-base
    if en:
        lines = [f"## Knowledge bases — Intellecta (Curador)\n",
                 f"This project has **{len(bases)}** Intellecta knowledge bases:\n"]
        for b, m in metas:
            role = {"personal": "personal", "official": "official"}.get(m["role"], m["role"] or "base")
            desc = f" — {m['desc']}" if m["desc"] else ""
            lines.append(f"- `{rel(b)}` (**{role}**){desc}{mundo_tag(where(b), True)}")
        rule = rule or ("drafts, strategy and evolving ideas go in the personal base; "
                        "consolidated, shareable reference goes in the official one")
        lines.append(
            f"\n**Routing:** {rule}. Record durable knowledge in the base that matches the "
            f"topic's role; when it matures, promote from personal → official. **Before "
            f"answering**, consult the index of the relevant base (`README.md` / `llms.txt`) "
            f"— index-first. Native memory is only for personal/ephemeral hints.\n")
    else:
        lines = [f"## Bases de conhecimento — Intellecta (Curador)\n",
                 f"Este projeto tem **{len(bases)}** bases de conhecimento Intellecta:\n"]
        for b, m in metas:
            role = ROLE_PT.get(m["role"], m["role"] or "base")
            desc = f" — {m['desc']}" if m["desc"] else ""
            lines.append(f"- `{rel(b)}` (**{role}**){desc}{mundo_tag(where(b), False)}")
        rule = rule or ("rascunho, estratégia e ideias em evolução vão na base pessoal; "
                        "referência consolidada e compartilhável vai na oficial")
        lines.append(
            f"\n**Roteamento:** {rule}. Registre conhecimento durável na base certa pelo "
            f"papel; quando amadurecer, promova da pessoal → oficial. **Antes de responder**, "
            f"consulte o índice da base relevante (`README.md` / `llms.txt`) — index-first. "
            f"A memória nativa serve só para pistas pessoais/efêmeras.\n")
    extra = "".join(mundo_lines(rel(b), where(b), en) for b, _ in metas)
    return f"{START}\n" + "\n".join(lines) + (f"\n{extra}" if extra else "") + f"\n{END}\n"


def mundo_tag(w: dict, en: bool) -> str:
    if w["mundo"] == "drive":
        return " — lives in Google Drive" if en else " — mora no Google Drive"
    if w["mundo"] == "ponte":
        return " — bridged with Google Drive" if en else " — em ponte com o Google Drive"
    return ""


def mundo_lines(r: str, w: dict, en: bool) -> str:
    """Onde a base mora, quando nao e so a pasta local. Vazio em mundo local."""
    cmd = f"python <skill>/assets/mundo-kb.py {r}"
    if w["mundo"] == "drive":
        if en:
            return (f"- `{r}` is only a **pointer**: the base lives in Google Drive "
                    f"(`drive: {w['drive']}`). Read and write entries at the real path, which "
                    f"the session-start hook prints (or `{cmd} --where`) — never in the "
                    f"pointer folder.\n")
        return (f"- `{r}` é só um **ponteiro**: a base mora no Google Drive "
                f"(`drive: {w['drive']}`). Leia e grave as entradas no caminho real, que o "
                f"hook de início de sessão informa (ou `{cmd} --where`) — nunca na pasta-ponteiro.\n")
    if w["mundo"] == "ponte":
        if en:
            return (f"- `{r}` is **bridged** with Google Drive (`drive: {w['drive']}`): work on "
                    f"the local copy; it syncs at session start and end (`{cmd} --sync --write` "
                    f"syncs now). A conflict is never overwritten — resolve it before moving on.\n")
        return (f"- `{r}` está em **ponte** com o Google Drive (`drive: {w['drive']}`): trabalhe "
                f"na cópia local; ela sincroniza no início e no fim da sessão (`{cmd} --sync "
                f"--write` sincroniza na hora). Conflito nunca é sobrescrito — resolva antes de seguir.\n")
    return ""


def plant(path: Path, block: str, write: bool) -> str:
    """Insere/atualiza o bloco entre marcadores. Idempotente. Retorna acao."""
    if path.exists():
        txt = path.read_text(encoding="utf-8")
        if START in txt and END in txt:
            new = re.sub(re.escape(START) + r".*?" + re.escape(END), block.rstrip("\n"),
                         txt, count=1, flags=re.DOTALL)
            action = "atualizar bloco" if new != txt else "sem mudança"
        else:
            new = txt.rstrip("\n") + "\n\n" + block
            action = "anexar bloco"
    else:
        new = f"# {path.stem}\n\n{block}"
        action = "criar arquivo + bloco"
    if write and action != "sem mudança":
        path.write_text(new, encoding="utf-8")
    return action


def install_hook(project: Path, write: bool, event: str = "SessionStart",
                 flag: str = "--remind") -> str:
    if from_plugin_cache():
        return f"vem do plugin (hooks/hooks.json, {event}) — nada a gravar no projeto"
    settings = project / ".claude" / "settings.json"
    # `; exit 0`: sem Python na máquina o hook não vira "hook failed" a cada sessão.
    # `;` (não `||`) porque o hook roda em Git Bash ou, sem ele, em PowerShell 5.1.
    cmd = f'python "{Path(__file__).resolve()}" "{project}" {flag}; exit 0'
    data: dict = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return "PULADO (settings.json inválido — não mexi)"
    sess = data.setdefault("hooks", {}).setdefault(event, [])
    for group in sess:
        for h in group.get("hooks", []):
            if "curador-kb.py" in h.get("command", "") and flag in h.get("command", ""):
                if h["command"] != cmd:
                    h["command"] = cmd  # atualiza caminho/alvo se mudou
                    if write:
                        settings.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
                    return "atualizar hook"
                return "já presente"
    sess.append({"hooks": [{"type": "command", "command": cmd}]})
    if write:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"adicionar hook {event}"


def sync_bridges(project: Path, bases: list[Path]) -> list[str]:
    """Sincroniza (com --write) toda base em ponte. Uma linha por base."""
    out = []
    for b in bases:
        w = where(b)
        if w["mundo"] != "ponte":
            continue
        drive = MUNDO.resolve_drive(w["drive"])
        if drive is None:
            out.append(f"{rel_to(project, b)}: Drive inacessível ({w['drive']}) — não sincronizou")
            continue
        rep = MUNDO.sync(b, drive.resolve(), w["wiki"], write=True)
        out.append(f"{rel_to(project, b)} ⇄ Drive: {MUNDO.summary(rep)}")
    return out


def remind(project: Path) -> None:
    bases = find_bases(project, [])
    if not bases:
        return
    for line in sync_bridges(project, bases):  # ponte: chega em dia antes de ler
        print(f"[Intellecta · Ponte] {line}")
    metas = [(b, read_meta(b)) for b in bases]
    lang = next((m["lang"] for _, m in metas if m["lang"]), "pt-BR")
    en = lang.lower().startswith("en")

    def rel(b: Path) -> str:
        # Mundo drive: o agente precisa do caminho REAL, nao do ponteiro.
        w = where(b)
        if w["mundo"] == "drive":
            return (w["real"].as_posix() if w["real"]
                    else f"{rel_to(project, b)} (Drive inacessível: {w['drive']})")
        return rel_to(project, b)

    if len(bases) == 1:
        b, m = metas[0]
        real = where(b)["real"]
        n = count_entries(real) if real else 0
        if en:
            print(f"[Intellecta · Curador] This project's knowledge base: {rel(b)} ({n} entries). "
                  f"Record durable knowledge in the base, not only in native memory. "
                  f"Consult the index before answering (index-first): {rel(b)}/README.md.")
        else:
            print(f"[Intellecta · Curador] Base de conhecimento deste projeto: {rel(b)} ({n} entradas). "
                  f"Registre conhecimento durável na base, não só na memória nativa. "
                  f"Consulte o índice antes de responder (index-first): {rel(b)}/README.md.")
        return
    parts = ", ".join(f"{rel(b)} ({ROLE_PT.get(m['role'], m['role']) or '?'})" for b, m in metas)
    if en:
        roles = ", ".join(f"{rel(b)} ({m['role'] or '?'})" for b, m in metas)
        print(f"[Intellecta · Curador] {len(bases)} knowledge bases: {roles}. "
              f"Record durable knowledge in the base matching the topic's role (personal vs "
              f"official); promote personal → official when it matures. Consult the relevant "
              f"index before answering (index-first). Native memory only for ephemeral hints.")
    else:
        print(f"[Intellecta · Curador] {len(bases)} bases: {parts}. "
              f"Registre conhecimento durável na base certa pelo papel (pessoal vs oficial); "
              f"promova pessoal → oficial quando amadurecer. Consulte o índice da base relevante "
              f"antes de responder (index-first). Memória nativa só para efêmero.")


def main() -> int:
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    hook_mode = "--remind" in argv or "--sync" in argv
    if not args and not hook_mode:
        print("uso: curador-kb.py <projeto> [--base <rel> ...] [--lang ..] [--no-hook] [--write]")
        return 1
    if args:
        project = Path(args[0]).resolve()
    else:  # hook do plugin: o Claude Code exporta o diretorio do projeto
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()

    if "--if-contract" in argv and not has_contract(project):
        return 0
    if "--remind" in argv:
        remind(project)
        return 0
    if "--sync" in argv:
        for line in sync_bridges(project, find_bases(project, [])):
            print(f"[Intellecta · Ponte] {line}")
        return 0

    write = "--write" in argv
    no_hook = "--no-hook" in argv
    rels = [argv[i + 1] for i, a in enumerate(argv) if a == "--base" and i + 1 < len(argv)]
    lang = "pt-BR"
    if "--lang" in argv:
        i = argv.index("--lang")
        lang = argv[i + 1] if i + 1 < len(argv) else lang

    bases = find_bases(project, rels)
    if not bases:
        print(f"[curador] nenhuma base (.kb.yml) encontrada em {project}. "
              f"Rode init-kb.py antes, ou passe --base <rel>.")
        return 1
    lang = next((read_meta(b)["lang"] for b in bases if read_meta(b)["lang"]), lang)
    block = contract(project, bases, lang)

    mode = "WRITE" if write else "dry-run"
    print(f"[curador] projeto: {project}")
    print(f"[curador] {len(bases)} base(s) (lang {lang}) | modo {mode}")
    for b in bases:
        m = read_meta(b)
        w = where(b)
        tag = "" if w["mundo"] == "local" else f" [mundo {w['mundo']}: {w['drive']}]"
        print(f"    - {rel_to(project, b)} ({ROLE_PT.get(m['role'], m['role']) or '?'}){tag}")
    print(f"  CLAUDE.md  : {plant(project / 'CLAUDE.md', block, write)}")
    print(f"  AGENTS.md  : {plant(project / 'AGENTS.md', block, write)}")
    if no_hook:
        print("  hook       : (pulado por --no-hook)")
    else:
        print(f"  hook       : {install_hook(project, write)}")
        if any(where(b)["mundo"] == "ponte" for b in bases):
            print(f"  hook fim   : {install_hook(project, write, 'SessionEnd', '--sync')}")
    print("  (dry-run — rode com --write para aplicar)" if not write
          else "  pronto. O projeto agora sabe manter o conhecimento na(s) base(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
