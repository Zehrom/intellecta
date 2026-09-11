"""Linter para uma base de conhecimento da skill intellecta.

Uso:
    python lint-kb.py <caminho-da-base>   # default: diretorio atual

Checagens (sem dependencias externas):
  ERRO  -> exit 1 : links .md internos quebrados; mais quentes que max_quentes
  AVISO -> exit 0 : orfas (sem links de/para); status 'a validar' antigo (>90d);
                    confianca baixa; lacunas; titulos duplicados; frontmatter faltando

Markdown e a fonte da verdade; o linter so le, nunca edita.
"""
from __future__ import annotations

import posixpath
import re
import sys
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows (cp1252) nao quebra em ✓

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval"}
EXCLUDE_FILES = {"log.md", "claude.md"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#?\s]+\.md)")
STALE_DAYS = 90
KEY_ALIASES = {"max_hot": "max_quentes", "default_temperature": "temperatura_padrao"}


def parse_scalar(value: str):
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        return [v.strip() for v in value[1:-1].split(",") if v.strip()]
    return value


def read_config(root: Path) -> dict:
    cfg = {"max_quentes": 5}
    f = root / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = KEY_ALIASES.get(key.strip(), key.strip())
            cfg[key] = parse_scalar(value)
    return cfg


def parse_entry(path: Path, root: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = parse_scalar(v)
        body = raw[m.end():]
    rel = path.relative_to(root).as_posix()
    links = []
    for href in LINK_RE.findall(body):
        if href.startswith("http"):
            continue
        links.append(posixpath.normpath((Path(rel).parent / href).as_posix()))
    return {
        "id": meta.get("id", rel[:-3]),
        "rel": rel,
        "title": meta.get("title", path.stem),
        "type": str(meta.get("type", "")).lower(),
        "vigencia": str(meta.get("vigencia", "")).lower(),
        "correto_ref": meta.get("correto_ref", meta.get("correct_ref", "")),
        "status": str(meta.get("status", "")).lower(),
        "updated": str(meta.get("updated", "")),
        "temperatura": meta.get("temperatura", ""),
        "confidence": str(meta.get("confianca", meta.get("confidence", ""))).lower(),
        "gap": bool(meta.get("lacuna", meta.get("gap", False))),
        "has_frontmatter": bool(m),
        "is_index": path.name.lower() == "readme.md",
        "links": links,
    }


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    cfg = read_config(root)
    entries = [parse_entry(p, root) for p in iter_md(root)]
    by_rel = {e["rel"]: e for e in entries}

    errors: list[str] = []
    warnings: list[str] = []

    # Links .md internos quebrados (ERRO)
    for e in entries:
        for href in e["links"]:
            if href not in by_rel and not (root / href).exists():
                errors.append(f"link quebrado em {e['rel']} -> {href}")

    # Excesso de quentes (ERRO)
    quentes = [e for e in entries if e["temperatura"] == "quente"]
    limit = int(cfg.get("max_quentes", 5) or 5)
    if len(quentes) > limit:
        errors.append(f"{len(quentes)} entradas quentes (limite {limit}): "
                      + ", ".join(e["rel"] for e in quentes))

    # Indice reverso para orfas
    incoming: dict[str, int] = {e["rel"]: 0 for e in entries}
    for e in entries:
        for href in e["links"]:
            if href in incoming:
                incoming[href] += 1
    for e in entries:
        if e["is_index"]:
            continue  # indice e o mapa, nao uma entrada orfa
        if incoming[e["rel"]] == 0 and not e["links"]:
            warnings.append(f"orfa (sem links de/para): {e['rel']}")

    # Status 'a validar' antigo (AVISO)
    today = date.today()
    for e in entries:
        if e["status"] in {"a validar", "to validate", "a-validar"} and e["updated"]:
            try:
                age = (today - date.fromisoformat(e["updated"])).days
                if age > STALE_DAYS:
                    warnings.append(f"status '{e['status']}' ha {age}d: {e['rel']}")
            except ValueError:
                pass

    # Confianca baixa, lacunas, frontmatter (AVISO)
    for e in entries:
        if e["confidence"] in {"baixa", "low"}:
            warnings.append(f"confianca baixa: {e['rel']}")
        if e["gap"]:
            warnings.append(f"lacuna (a investigar): {e['rel']}")
        if not e["is_index"] and (not e["has_frontmatter"] or not e["updated"]):
            warnings.append(f"frontmatter incompleto (sem updated): {e['rel']}")

    # Léxico: vigência válida (ERRO) e correto_ref que resolve p/ errado|deprecated (AVISO)
    VIGENCIAS = {"", "canonical", "deprecated", "errado", "ambiguo"}
    for e in entries:
        if not (e["type"] == "termo" or e["rel"].startswith(("lexico/", "lexicon/"))):
            continue
        if e["vigencia"] not in VIGENCIAS:
            errors.append(f"vigência inválida '{e['vigencia']}' "
                          f"(use canonical|deprecated|errado|ambiguo): {e['rel']}")
        if e["vigencia"] in {"errado", "deprecated"}:
            ref = str(e["correto_ref"] or "")
            if not ref:
                warnings.append(f"léxico '{e['vigencia']}' sem correto_ref: {e['rel']}")
            elif ref not in by_rel and not (root / ref).exists():
                warnings.append(f"correto_ref nao resolve ({ref}): {e['rel']}")

    # Titulos duplicados (AVISO)
    seen: dict[str, list[str]] = {}
    for e in entries:
        seen.setdefault(e["title"].lower(), []).append(e["rel"])
    for title, rels in seen.items():
        if len(rels) > 1:
            warnings.append(f"titulo duplicado '{title}': {', '.join(rels)}")

    print(f"[lint] base '{root.name}' | {len(entries)} entradas | "
          f"{len(errors)} erro(s), {len(warnings)} aviso(s)")
    for x in errors:
        print(f"  ERRO  {x}")
    for x in warnings:
        print(f"  aviso {x}")
    if not errors and not warnings:
        print("  tudo limpo ✓")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
