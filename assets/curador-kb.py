"""Curador — instala o contrato de persistencia da(s) base(s) num projeto.

Uso:
    python curador-kb.py <projeto> [--base <rel> ...] [--lang ..] [--no-hook]   # dry-run
    python curador-kb.py <projeto> ... --write                                  # aplica
    python curador-kb.py <projeto> --remind                                     # usado pelo hook

Problema que resolve: a memoria nativa do agente nao garante comportamento
"sempre". Para o projeto SEMPRE registrar conhecimento na base (em vez de so na
memoria), a regra precisa morar onde o agente carrega TODA sessao. O Curador
planta isso em dois niveis:

  1. Contrato (CLAUDE.md + AGENTS.md): bloco idempotente, entre marcadores, que
     diz ao agente para gravar conhecimento duravel na base e consultar o indice
     antes de responder (index-first). Carregado em todo contexto.
  2. Hook (.claude/settings.json, SessionStart): reforco deterministico — roda
     `curador-kb.py <projeto> --remind` no inicio da sessao e injeta o lembrete.

Varias bases no mesmo projeto: o Curador DESCOBRE todas as `.kb.yml` sozinho, le
o papel (role/papel) de cada uma e a regra de roteamento (routing.rule), e escreve
UM contrato que lista as bases e diz qual usar. Voce nao configura nada novo — ele
le as etiquetas que ja existem.

Aditivo e idempotente: nunca sobrescreve conteudo existente; re-rodar nao duplica.
Dry-run por padrao; `--write` aplica. So edita texto/JSON do projeto, nunca a base.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md", "agents.md"}
START = "<!-- intellecta:curador:start -->"
END = "<!-- intellecta:curador:end -->"
ROLE_PT = {"personal": "pessoal", "official": "oficial", "single": ""}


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
        return b.relative_to(project).as_posix() if b != project else "."

    if len(bases) == 1:
        b, m = metas[0]
        r = rel(b)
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
            )
        return f"{START}\n{body}{END}\n"

    # multi-base
    if en:
        lines = [f"## Knowledge bases — Intellecta (Curador)\n",
                 f"This project has **{len(bases)}** Intellecta knowledge bases:\n"]
        for b, m in metas:
            role = {"personal": "personal", "official": "official"}.get(m["role"], m["role"] or "base")
            desc = f" — {m['desc']}" if m["desc"] else ""
            lines.append(f"- `{rel(b)}` (**{role}**){desc}")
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
            lines.append(f"- `{rel(b)}` (**{role}**){desc}")
        rule = rule or ("rascunho, estratégia e ideias em evolução vão na base pessoal; "
                        "referência consolidada e compartilhável vai na oficial")
        lines.append(
            f"\n**Roteamento:** {rule}. Registre conhecimento durável na base certa pelo "
            f"papel; quando amadurecer, promova da pessoal → oficial. **Antes de responder**, "
            f"consulte o índice da base relevante (`README.md` / `llms.txt`) — index-first. "
            f"A memória nativa serve só para pistas pessoais/efêmeras.\n")
    return f"{START}\n" + "\n".join(lines) + f"\n{END}\n"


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


def install_hook(project: Path, write: bool) -> str:
    settings = project / ".claude" / "settings.json"
    cmd = f'python "{Path(__file__).resolve()}" "{project}" --remind'
    data: dict = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return "PULADO (settings.json inválido — não mexi)"
    sess = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    for group in sess:
        for h in group.get("hooks", []):
            if "curador-kb.py" in h.get("command", "") and "--remind" in h.get("command", ""):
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
    return "adicionar hook SessionStart"


def remind(project: Path) -> None:
    bases = find_bases(project, [])
    if not bases:
        return
    metas = [(b, read_meta(b)) for b in bases]
    lang = next((m["lang"] for _, m in metas if m["lang"]), "pt-BR")
    en = lang.lower().startswith("en")

    def rel(b: Path) -> str:
        return b.relative_to(project).as_posix() if b != project else "."

    if len(bases) == 1:
        b, m = metas[0]
        n = count_entries(b)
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
    if not args:
        print("uso: curador-kb.py <projeto> [--base <rel> ...] [--lang ..] [--no-hook] [--write]")
        return 1
    project = Path(args[0]).resolve()

    if "--remind" in argv:
        remind(project)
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
        r = b.relative_to(project).as_posix() if b != project else "."
        print(f"    - {r} ({ROLE_PT.get(m['role'], m['role']) or '?'})")
    print(f"  CLAUDE.md  : {plant(project / 'CLAUDE.md', block, write)}")
    print(f"  AGENTS.md  : {plant(project / 'AGENTS.md', block, write)}")
    if no_hook:
        print("  hook       : (pulado por --no-hook)")
    else:
        print(f"  hook       : {install_hook(project, write)}")
    print("  (dry-run — rode com --write para aplicar)" if not write
          else "  pronto. O projeto agora sabe manter o conhecimento na(s) base(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
