"""Gera a wiki HTML estatica e pesquisavel de uma base de conhecimento.

Uso:
    python build-wiki.py <caminho-da-base>   # default: diretorio atual

Le o .kb.yml da base (nome, idioma, indice), varre os .md, e escreve:
    <base>/docs/index.html
    <base>/docs/app.js
    <base>/docs/styles.css
    <base>/docs/data/search-index.js   (window.KNOWLEDGE_INDEX + window.KB_STATS)

A wiki abre direto do file:// (o indice e um .js carregado por <script>,
sem fetch, entao nao esbarra em CORS local). Markdown e a fonte da verdade;
docs/ e artefato derivado — nao editar a mao.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent / "wiki"
EXCLUDE_DIRS = {"docs", "scripts", ".git", "node_modules", ".obsidian", "assets"}


def parse_scalar(value: str):
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        return [item.strip() for item in value[1:-1].split(",") if item.strip()]
    return value


def read_kb_config(root: Path) -> dict:
    cfg = {"nome": root.name, "idioma": "pt-BR", "indice": "README.md", "artefatos_html": False}
    f = root / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            key, value = line.split(":", 1)
            cfg[key.strip()] = parse_scalar(value)
    return cfg


def parse_blocks(body: str) -> list:
    """Divide o corpo em blocos por secao ## — texto, tabela ou lista."""
    blocks = []
    parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
    intro = parts[0].strip()
    if intro:
        blocks.append({"title": "", "text": intro})
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        content = parts[i + 1].strip() if i + 1 < len(parts) else ""
        lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        table_lines = [ln for ln in lines if ln.startswith("|")]
        if len(table_lines) >= 2:
            sep_idx = next(
                (j for j, ln in enumerate(table_lines) if re.match(r"^\|(?:\s*:?-+:?\s*\|)+$", ln)),
                None,
            )
            if sep_idx is not None:
                headers = [c.strip() for c in table_lines[0].split("|")[1:-1]]
                rows = [[c.strip() for c in ln.split("|")[1:-1]] for ln in table_lines[sep_idx + 1:]]
                blocks.append({"title": title, "table": {"headers": headers, "rows": rows}})
                continue
        blocks.append({"title": title, "text": content})
    return blocks


def parse_document(path: Path, root: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    metadata, body = {}, raw
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if match:
        for line in match.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                metadata[key.strip()] = parse_scalar(value)
        body = raw[match.end():].strip()

    paragraphs = [
        line.strip()
        for line in body.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", "|", "-", ">"))
        and not re.match(r"^\d+\.", line.strip())
    ]

    rel = path.relative_to(root).as_posix()
    parent = path.parent.name

    return {
        "id": metadata.get("id", rel[:-3]),
        "type": metadata.get("type", "Entrada"),
        "collection": metadata.get("collection", parent.title() if path.parent != root else "Raiz"),
        "title": metadata.get("title", path.stem.replace("-", " ").title()),
        "source": rel,
        "updated": metadata.get("updated", ""),
        "status": metadata.get("status", ""),
        "owner": metadata.get("owner", ""),
        "tags": metadata.get("tags", []),
        "favorite": metadata.get("favorite", False),
        "summary": paragraphs[0] if paragraphs else "",
        "blocks": parse_blocks(body),
    }


def compute_stats(entries: list, cfg: dict) -> dict:
    collections = len(set(e["collection"] for e in entries if e["collection"]))
    dates = sorted([e["updated"] for e in entries if e["updated"]], reverse=True)
    return {
        "total": len(entries),
        "collections": collections,
        "updated": dates[0] if dates else "",
        "nome": str(cfg["nome"]),
    }


def iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        if set(path.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        yield path


def main() -> None:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    cfg = read_kb_config(root)
    docs = root / "docs"
    (docs / "data").mkdir(parents=True, exist_ok=True)

    entries = [parse_document(p, root) for p in iter_markdown(root)]
    stats = compute_stats(entries, cfg)

    payload = json.dumps(entries, ensure_ascii=False, indent=2)
    stats_payload = json.dumps(stats, ensure_ascii=False)
    (docs / "data" / "search-index.js").write_text(
        f"window.KNOWLEDGE_INDEX = {payload};\nwindow.KB_STATS = {stats_payload};\n",
        encoding="utf-8",
    )

    index_html = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
    index_html = (
        index_html
        .replace("{{NOME}}", str(cfg["nome"]))
        .replace("{{LANG}}", str(cfg["idioma"]))
    )
    (docs / "index.html").write_text(index_html, encoding="utf-8")
    shutil.copyfile(TEMPLATE_DIR / "app.js", docs / "app.js")
    shutil.copyfile(TEMPLATE_DIR / "styles.css", docs / "styles.css")

    print(f"[knowledge] base '{cfg['nome']}' | {len(entries)} entradas -> {docs / 'index.html'}")


if __name__ == "__main__":
    main()
