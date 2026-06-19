"""Curador — instala o contrato de persistencia da base num projeto.

Uso:
    python curador-kb.py <projeto> [--base <rel>] [--lang pt-BR|en-US] [--no-hook]   # dry-run
    python curador-kb.py <projeto> ... --write                                       # aplica
    python curador-kb.py <base> --remind                                             # usado pelo hook

Problema que resolve: a memoria nativa do agente nao garante comportamento
"sempre". Para o projeto SEMPRE registrar conhecimento na base (em vez de so na
memoria), a regra precisa morar onde o agente carrega TODA sessao. O Curador
planta isso em dois niveis:

  1. Contrato (CLAUDE.md + AGENTS.md): bloco idempotente, entre marcadores, que
     diz ao agente para gravar conhecimento duravel na base e consultar o indice
     antes de responder (index-first). Carregado em todo contexto.
  2. Hook (.claude/settings.json, SessionStart): reforco deterministico — roda
     `curador-kb.py --remind` no inicio da sessao e injeta o lembrete, sem
     depender de o modelo "decidir" ler o CLAUDE.md.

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

EXCLUDE_DIRS = {"docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md", "agents.md"}
START = "<!-- intellecta:curador:start -->"
END = "<!-- intellecta:curador:end -->"


def read_lang(base: Path) -> str:
    f = base / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(language|idioma)\s*:\s*(\S+)", raw)
            if m:
                return m.group(2)
    return ""


def count_entries(base: Path) -> int:
    n = 0
    for p in base.rglob("*.md"):
        if set(p.relative_to(base).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        n += 1
    return n


def find_base(project: Path, rel: str | None) -> Path | None:
    if rel:
        cand = (project / rel).resolve()
        return cand if (cand / ".kb.yml").exists() or cand.exists() else None
    if (project / ".kb.yml").exists():
        return project
    hits = [p.parent for p in project.rglob(".kb.yml")
            if not set(p.relative_to(project).parts) & EXCLUDE_DIRS]
    return hits[0] if hits else None


def contract(base_rel: str, lang: str) -> str:
    en = lang.lower().startswith("en")
    if en:
        body = (
            f"## Knowledge base — Intellecta (Curador)\n\n"
            f"This project has an **Intellecta** knowledge base at `{base_rel}`.\n\n"
            f"- **Always** record durable knowledge here (decisions, learnings, procedures, "
            f"findings) — not only in the agent's native memory.\n"
            f"- **Before answering** about the project, consult the base index first "
            f"(`{base_rel}/README.md` / `llms.txt`) — index-first flow.\n"
            f"- Native memory is for personal/ephemeral hints; the project's shareable "
            f"knowledge lives in the base (versioned in git, becomes a wiki).\n"
            f"- When the base accrues noise (duplicates, orphans, drift), run the Curador: "
            f"`python <skill>/assets/intellecta-kb.py {base_rel}` and tidy it conversationally.\n"
        )
    else:
        body = (
            f"## Base de conhecimento — Intellecta (Curador)\n\n"
            f"Este projeto tem uma base de conhecimento **Intellecta** em `{base_rel}`.\n\n"
            f"- **Sempre** registre conhecimento durável aqui (decisões, aprendizados, "
            f"procedimentos, descobertas) — não apenas na memória nativa do agente.\n"
            f"- **Antes de responder** sobre o projeto, consulte o índice da base primeiro "
            f"(`{base_rel}/README.md` / `llms.txt`) — fluxo index-first.\n"
            f"- A memória nativa serve para pistas pessoais/efêmeras; o conhecimento "
            f"compartilhável do projeto vive na base (versionada em git, vira wiki).\n"
            f"- Quando a base acumular ruído (duplicatas, órfãs, deriva), rode o Curador: "
            f"`python <skill>/assets/intellecta-kb.py {base_rel}` e arrume conversando.\n"
        )
    return f"{START}\n{body}{END}\n"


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


def install_hook(project: Path, base: Path, write: bool) -> str:
    settings = project / ".claude" / "settings.json"
    cmd = f'python "{(Path(__file__).resolve())}" "{base}" --remind'
    data: dict = {}
    if settings.exists():
        try:
            data = json.loads(settings.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            return "PULADO (settings.json inválido — não mexi)"
    hooks = data.setdefault("hooks", {})
    sess = hooks.setdefault("SessionStart", [])
    for group in sess:
        for h in group.get("hooks", []):
            if "curador-kb.py" in h.get("command", "") and "--remind" in h.get("command", ""):
                return "já presente"
    sess.append({"hooks": [{"type": "command", "command": cmd}]})
    if write:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return "adicionar hook SessionStart"


def remind(base: Path) -> None:
    lang = read_lang(base)
    n = count_entries(base)
    rel = base.name
    if lang.lower().startswith("en"):
        print(f"[Intellecta · Curador] This project's knowledge base: {rel} ({n} entries). "
              f"Record durable knowledge in the base, not only in native memory. "
              f"Consult the index before answering (index-first): {rel}/README.md · llms.txt.")
    else:
        print(f"[Intellecta · Curador] Base de conhecimento deste projeto: {rel} ({n} entradas). "
              f"Registre conhecimento durável na base, não só na memória nativa. "
              f"Consulte o índice antes de responder (index-first): {rel}/README.md · llms.txt.")


def main() -> int:
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print("uso: curador-kb.py <projeto> [--base <rel>] [--lang ..] [--no-hook] [--write]")
        return 1
    target = Path(args[0]).resolve()

    if "--remind" in argv:
        remind(target)
        return 0

    write = "--write" in argv
    no_hook = "--no-hook" in argv
    rel = None
    if "--base" in argv:
        i = argv.index("--base")
        rel = argv[i + 1] if i + 1 < len(argv) else None
    lang = "pt-BR"
    if "--lang" in argv:
        i = argv.index("--lang")
        lang = argv[i + 1] if i + 1 < len(argv) else lang

    project = target
    base = find_base(project, rel)
    if base is None:
        print(f"[curador] nenhuma base (.kb.yml) encontrada em {project}. "
              f"Rode init-kb.py antes, ou passe --base <rel>.")
        return 1
    lang = read_lang(base) or lang
    base_rel = base.relative_to(project).as_posix() if base != project else "."
    block = contract(base_rel, lang)

    mode = "WRITE" if write else "dry-run"
    print(f"[curador] projeto: {project}")
    print(f"[curador] base: {base_rel} (lang {lang}) | modo {mode}")
    print(f"  CLAUDE.md  : {plant(project / 'CLAUDE.md', block, write)}")
    print(f"  AGENTS.md  : {plant(project / 'AGENTS.md', block, write)}")
    if no_hook:
        print("  hook       : (pulado por --no-hook)")
    else:
        print(f"  hook       : {install_hook(project, base, write)}")
    if not write:
        print("  (dry-run — rode com --write para aplicar)")
    else:
        print("  pronto. O projeto agora sabe manter o conhecimento na base.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
