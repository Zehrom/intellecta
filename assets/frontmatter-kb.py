"""Normaliza o frontmatter de todos os .md de uma base da skill intellecta.

Uso:
    python frontmatter-kb.py <caminho-da-base>            # dry-run (so mostra)
    python frontmatter-kb.py <caminho-da-base> --write    # aplica no disco

Por que existe: a wiki e movida a frontmatter. Docs livres (sem bloco ---)
ficam sem `updated`, `type`, `collection` etc. Este comando preenche o que
falta, de uma vez, sem depender de fallback no build.

Regras:
  - FILL-ONLY: nunca sobrescreve um valor que ja existe; so adiciona o que falta.
  - Sem frontmatter: cria o bloco no topo (mantem o H1/corpo como esta).
  - Com frontmatter parcial: insere as chaves faltantes antes do --- de fecho.
  - `updated`: usa a data achada no corpo ("atualizado em DD/MM/YYYY" ou ISO),
    senao a data de modificacao do arquivo (mtime).
  - Pula README.md (indice) e os arquivos/pastas excluidos.

Markdown e a fonte da verdade; em --write este e o unico script que a edita.
"""
from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows (cp1252) nao quebra em ✓ / —

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md"}  # readme = indice, nao entrada


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


# Ordem canonica das chaves no bloco criado/completado.
FIELD_ORDER = ["id", "title", "type", "collection", "status", "updated", "tags", "temperatura"]

DATE_BR = re.compile(r"atualizad[oa]\s+em\s+(\d{1,2})/(\d{1,2})/(\d{4})", re.IGNORECASE)
DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)

# Tipo inferido pela pasta-mae (singular), em PT e EN. Determinístico — tira
# `type` da lista de campos que o autor precisa preencher na captura.
TYPE_BY_FOLDER = {
    "decisoes": "decisao", "decisions": "decisao",
    "conceitos": "conceito", "concepts": "conceito",
    "procedimentos": "procedimento", "procedures": "procedimento",
    "ideias": "ideia", "ideas": "ideia",
    "estudos": "estudo", "studies": "estudo",
    "fontes": "fonte", "sources": "fonte",
    "perguntas": "pergunta", "questions": "pergunta",
    "insights": "insight",
    "lexico": "termo", "lexicon": "termo",
    "glossario": "termo", "glossary": "termo",
    "entidades": "entidade", "entities": "entidade",
    "analises": "analise", "analyses": "analise",
}


def infer_type(folder: str) -> str:
    """Tipo a partir do nome da pasta; cai para 'nota' quando nao reconhecido."""
    return TYPE_BY_FOLDER.get(folder.lower(), "nota")


def parse_scalar(value: str):
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        return [v.strip() for v in value[1:-1].split(",") if v.strip()]
    return value


def read_config(root: Path) -> dict:
    cfg: dict = {}
    f = root / ".kb.yml"
    aliases = {"default_temperature": "temperatura_padrao"}
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = aliases.get(key.strip(), key.strip())
            cfg[key] = parse_scalar(value)
    return cfg


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


def split_frontmatter(raw: str) -> tuple[dict, str, bool]:
    """Retorna (meta, corpo, tem_frontmatter). Preserva o corpo intacto."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if not m:
        return {}, raw, False
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, raw[m.end():], True


def date_from_body(body: str, mtime: str) -> str:
    mbr = DATE_BR.search(body)
    if mbr:
        d, mth, y = mbr.groups()
        try:
            return datetime.date(int(y), int(mth), int(d)).isoformat()
        except ValueError:
            pass
    miso = DATE_ISO.search(body)
    if miso:
        return "-".join(miso.groups())
    return mtime


def derive(path: Path, root: Path, meta: dict, body: str, cfg: dict) -> dict:
    """Calcula os valores que DEVERIAM existir; o caller usa so os que faltam."""
    rel = path.relative_to(root).as_posix()
    parent = path.parent.name
    mtime = datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()
    h1 = H1_RE.search(body)
    # overview.md na raiz e a sintese narrativa da base — quente por definicao.
    is_overview = path.parent == root and path.stem.lower() == "overview"
    return {
        "id": rel[:-3],
        "title": h1.group(1) if h1 else path.stem.replace("-", " ").title(),
        "type": "overview" if is_overview else infer_type(parent),
        "collection": parent.title() if path.parent != root else "Raiz",
        "status": "rascunho",
        "updated": date_from_body(body, mtime),
        "tags": "[]",
        "temperatura": "quente" if is_overview
                       else str(cfg.get("temperatura_padrao", "fria")),
    }


def serialize(key: str, value) -> str:
    return f"{key}: {value}"


def process(path: Path, root: Path, cfg: dict, write: bool) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    meta, body, has_fm = split_frontmatter(raw)
    wanted = derive(path, root, meta, body, cfg)

    missing = [k for k in FIELD_ORDER if k not in meta]
    if not missing:
        return []

    added_lines = [serialize(k, wanted[k]) for k in missing]

    if not has_fm:
        new_block = "---\n" + "\n".join(serialize(k, wanted[k]) for k in FIELD_ORDER) + "\n---\n\n"
        new_raw = new_block + raw.lstrip("\n")
    else:
        # Insere as chaves faltantes antes do --- de fecho, preservando o resto.
        m = re.match(r"^---\s*\n(.*?\n)(---\s*\n?)", raw, re.DOTALL)
        head, close = m.group(1), m.group(2)
        rest = raw[m.end():]
        new_raw = "---\n" + head + "\n".join(added_lines) + "\n" + close + rest

    if write:
        path.write_text(new_raw, encoding="utf-8")

    tag = "criar bloco" if not has_fm else "completar"
    return [f"{tag}: {path.relative_to(root).as_posix()} (+{', '.join(missing)})"]


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    write = "--write" in sys.argv
    root = resolve_base(Path(args[0]) if args else Path.cwd())
    cfg = read_config(root)

    changes: list[str] = []
    total = 0
    for p in iter_md(root):
        total += 1
        changes.extend(process(p, root, cfg, write))

    mode = "WRITE" if write else "dry-run"
    print(f"[frontmatter] base '{root.name}' | {total} entradas | "
          f"{len(changes)} a ajustar | modo {mode}")
    for c in changes:
        print(f"  {c}")
    if not changes:
        print("  tudo com frontmatter completo ✓")
    elif not write:
        print("  (dry-run — rode com --write para aplicar)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
