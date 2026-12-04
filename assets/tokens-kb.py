"""Mede a economia de tokens da recuperacao index-first vs carregar a base inteira.

Uso:
    python tokens-kb.py <caminho-da-base>
    python tokens-kb.py <caminho-da-base> --query <id-ou-trecho-do-titulo>

Compara duas estrategias de recuperacao para responder UMA pergunta:
  - Dump        : indice + TODAS as entradas (o "joga a base inteira no contexto").
  - Index-first : indice + entradas quentes + UMA entrada fria (a do --query, ou
                  a maior entrada fria como pior caso).

Reporta os tokens de cada uma e a economia %. Tokens via tiktoken (se instalado)
ou heuristica ~4 chars/token — o que importa aqui e a razao, e ela independe do
tokenizador. Sem dependencias obrigatorias; le, nunca edita.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md"}  # readme = indice, contado a parte


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


try:
    import tiktoken  # opcional — precisao maior se disponivel
    _enc = tiktoken.get_encoding("cl100k_base")
    def est_tokens(s: str) -> int:
        return len(_enc.encode(s or ""))
    TOKENIZER = "tiktoken/cl100k_base"
except Exception:
    def est_tokens(s: str) -> int:
        return max(0, round(len(s or "") / 4))
    TOKENIZER = "heuristica ~4 chars/token (instale tiktoken p/ precisao)"


def read_config(root: Path) -> dict:
    cfg = {"indice": "README.md"}
    f = root / ".kb.yml"
    aliases = {"index": "indice"}
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            k, v = line.split(":", 1)
            k = aliases.get(k.strip(), k.strip())
            cfg[k] = v.strip()
    return cfg


def split_body(raw: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if not m:
        return {}, raw
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, raw[m.end():]


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    query = None
    if "--query" in sys.argv:
        i = sys.argv.index("--query")
        query = sys.argv[i + 1] if i + 1 < len(sys.argv) else None
    root = resolve_base(Path(args[0]) if args else Path.cwd())
    cfg = read_config(root)

    entries = []
    for p in iter_md(root):
        meta, body = split_body(p.read_text(encoding="utf-8"))
        rel = p.relative_to(root).as_posix()
        entries.append({
            "id": meta.get("id", rel[:-3]),
            "title": meta.get("title", p.stem),
            "hot": str(meta.get("temperatura", "")).lower() == "quente",
            "tokens": est_tokens(body),
        })

    index_file = root / str(cfg.get("indice", "README.md"))
    index_tokens = est_tokens(index_file.read_text(encoding="utf-8")) if index_file.exists() else 0

    hot = [e for e in entries if e["hot"]]
    cold = [e for e in entries if not e["hot"]]

    # Entrada-alvo: a do --query, senao a maior fria (pior caso).
    target = None
    if query:
        q = query.lower()
        target = next((e for e in entries if q in e["id"].lower() or q in e["title"].lower()), None)
        if target is None:
            print(f"[tokens] nenhuma entrada casa '--query {query}'")
            return 1
    elif cold:
        target = max(cold, key=lambda e: e["tokens"])

    all_tokens = sum(e["tokens"] for e in entries)
    hot_tokens = sum(e["tokens"] for e in hot)
    target_tokens = target["tokens"] if (target and not target["hot"]) else 0

    dump = index_tokens + all_tokens
    index_first = index_tokens + hot_tokens + target_tokens
    saving = (1 - index_first / dump) * 100 if dump else 0.0

    print(f"[tokens] base '{root.name}' | {len(entries)} entradas "
          f"({len(hot)} quentes) | tokenizador: {TOKENIZER}")
    print(f"  indice ({index_file.name}): {index_tokens:>7} tok")
    print(f"  todas as entradas:        {all_tokens:>7} tok")
    if target:
        kind = "quente, ja no contexto" if target["hot"] else "fria"
        print(f"  entrada-alvo ({kind}): {target['title']} = {target['tokens']} tok")
    print(f"  {'-'*46}")
    print(f"  Dump (indice + tudo):        {dump:>7} tok")
    print(f"  Index-first (indice+quentes+1 fria): {index_first:>7} tok")
    print(f"  >> economia: {saving:.0f}% menos tokens para responder uma pergunta")
    return 0


if __name__ == "__main__":
    sys.exit(main())
