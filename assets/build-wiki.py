"""Gera a wiki HTML estatica e pesquisavel de uma base de conhecimento.

Uso:
    python build-wiki.py <caminho-da-base>   # default: diretorio atual

Le o .kb.yml da base, varre os .md e escreve na pasta da wiki (wiki/ por padrao,
configuravel com `wiki_dir`/`pasta_wiki` no .kb.yml — use `docs` p/ GitHub Pages):
    index.html, app.js, styles.css
    data/search-index.js   — window.KNOWLEDGE_INDEX + window.KB_STATS
    data/rag-index.jsonl   — uma linha JSON por entrada, pronto para embedding
E na raiz da base:
    llms.txt               — indice curado para LLMs (padrao llms.txt), links
                             relativos aos .md reais; quentes em primeiro lugar

A wiki abre direto via file:// (sem servidor). Markdown e a fonte da verdade;
a pasta da wiki e artefato derivado — nao editar a mao.
"""
from __future__ import annotations

import datetime
import json
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows (cp1252) nao quebra em — / ✓

TEMPLATE_DIR = Path(__file__).resolve().parent / "wiki"
EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md"}  # log, instrucoes de agente e raw/ nao viram entradas


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


# Tokenizador para a economia index-first exibida no hero (mesma logica do tokens-kb.py).
# tiktoken se disponivel; senao heuristica ~4 chars/token. O que importa e a razao,
# e ela independe do tokenizador.
try:
    import tiktoken  # opcional
    _enc = tiktoken.get_encoding("cl100k_base")
    def est_tokens(s: str) -> int:
        return len(_enc.encode(s or ""))
    TOKENIZER = "tiktoken/cl100k_base"
except Exception:
    def est_tokens(s: str) -> int:
        return max(0, round(len(s or "") / 4))
    TOKENIZER = "heuristica ~4 chars/token"

# Versão da skill (semver, fonte única em <skill>/VERSION). Bump manual ao alterar a
# skill; o build apenas carimba a versão vigente no rodapé da wiki. Sem o arquivo, fica vazia.
def _read_skill_version() -> str:
    try:
        return (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip()
    except Exception:
        return ""
SKILL_VERSION = _read_skill_version()

# Chaves do .kb.yml aceitas em ingles (docs) ou portugues (codigo). Normaliza
# qualquer grafia para a chave canonica que o resto do script consome.
KEY_ALIASES = {
    "name": "nome",
    "language": "idioma",
    "index": "indice",
    "structure": "estrutura",
    "role": "papel",
    "description": "descricao",
    "legacy_archive": "arquivo_legado",
    "html_artifacts": "artefatos_html",
    "default_temperature": "temperatura_padrao",
    "max_hot": "max_quentes",
    "wiki_dir": "pasta_wiki",
}


def entry_slug(entry_id: str) -> str:
    """Nome de arquivo seguro para o chunk de uma entrada (espelha bodySlug() no app.js)."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(entry_id))


# Tipo inferido pela pasta-mae (singular), em PT e EN. Deterministico — tira
# `type` da lista de campos obrigatorios na captura. (Espelha frontmatter-kb.py.)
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
}


def infer_type(folder: str) -> str:
    """Tipo a partir do nome da pasta; cai para 'nota' quando nao reconhecido."""
    return TYPE_BY_FOLDER.get(folder.lower(), "nota")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#?\s]+\.md)")
# [[alvo]], [[alvo|rotulo]], [[alvo#ancora]] — so o alvo interessa.
WIKILINK_RE = re.compile(r"\[\[\s*([^\]|#\n]+?)\s*(?:[|#][^\]]*)?\]\]")
FENCE_RE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")

# ── Theme palettes ────────────────────────────────────────────────────────────

PALETTES: dict[str, dict[str, str]] = {
    "forest":   {"accent": "#16745b", "accent_2": "#275c9d"},
    "ocean":    {"accent": "#1a6fa8", "accent_2": "#0d5c6b"},
    "amethyst": {"accent": "#7c3aed", "accent_2": "#4f46e5"},
    "amber":    {"accent": "#d97706", "accent_2": "#b45309"},
    "rose":     {"accent": "#be123c", "accent_2": "#9f1239"},
    "slate":    {"accent": "#334155", "accent_2": "#1e3a5f"},
}


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _darken(h: str, factor: float = 0.6) -> tuple[int, int, int]:
    r, g, b = _hex_to_rgb(h)
    return int(r * factor), int(g * factor), int(b * factor)


def _dark_surfaces(accent: str) -> dict[str, str]:
    """Very subtle accent-tinted dark surfaces derived from the accent color."""
    ar, ag, ab = _hex_to_rgb(accent)

    def tint(base: int, strength: float) -> str:
        r = int(base + (ar - base) * strength)
        g = int(base + (ag - base) * strength)
        b = int(base + (ab - base) * strength)
        return f"#{r:02x}{g:02x}{b:02x}"

    return {
        "bg":        tint(13,  0.09),
        "surface":   tint(24,  0.08),
        "surface_2": tint(33,  0.07),
        "line":      tint(44,  0.07),
    }


def build_theme_style(cfg: dict) -> str:
    """Returns a <style> block overriding accent tokens and dark-mode surfaces."""
    theme = str(cfg.get("theme", "forest")).lower()

    if theme == "custom":
        accent   = str(cfg.get("accent_color",   "#16745b"))
        accent_2 = str(cfg.get("accent_color_2", "#275c9d"))
    else:
        palette  = PALETTES.get(theme, PALETTES["forest"])
        accent   = palette["accent"]
        accent_2 = palette["accent_2"]

    r1, g1, b1 = _hex_to_rgb(accent)
    r2, g2, b2 = _hex_to_rgb(accent_2)
    dr1, dg1, db1 = _darken(accent)
    dr2, dg2, db2 = _darken(accent_2)
    dk = _dark_surfaces(accent)

    lines = ["<style>"]

    # Accent overrides (skip for forest — base CSS already has forest values)
    if theme != "forest":
        lines += [
            ":root {",
            f"  --accent: {accent};",
            f"  --accent-2: {accent_2};",
            "}",
        ]

    # Dark mode: tinted surfaces (always, every palette)
    lines += [
        "[data-theme=\"dark\"] {",
        f"  --bg:       {dk['bg']};",
        f"  --surface:  {dk['surface']};",
        f"  --surface-2:{dk['surface_2']};",
        f"  --line:     {dk['line']};",
        "}",
        ".hero {",
        f"  background: linear-gradient(120deg, rgba({r1},{g1},{b1},0.95), rgba({r2},{g2},{b2},0.9)), {accent};",
        "}",
        "[data-theme=\"dark\"] .hero {",
        f"  background: linear-gradient(120deg, rgba({dr1},{dg1},{db1},0.95), rgba({dr2},{dg2},{db2},0.9)), {dk['bg']};",
        "}",
        ".search-wrap input:focus {",
        f"  box-shadow: 0 0 0 3px rgba({r1},{g1},{b1},0.14);",
        "}",
        "</style>",
    ]

    return "\n".join(lines)


def parse_scalar(value: str):
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        return [item.strip() for item in value[1:-1].split(",") if item.strip()]
    return value


def read_kb_config(root: Path) -> dict:
    cfg = {
        "nome": root.name,
        "idioma": "pt-BR",
        "indice": "README.md",
        "artefatos_html": False,
        "temperatura_padrao": "fria",
        "max_quentes": 5,
        "pasta_wiki": "wiki",
    }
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


def parse_blocks(body: str) -> list:
    """Divide o corpo em blocos por secao ## — texto ou tabela."""
    blocks = []
    parts = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
    intro = parts[0].strip()
    # Remove um titulo H1 inicial — ja exibido no cabecalho do artigo, viraria bloco solto.
    intro = re.sub(r"^#\s+.*(?:\n|$)", "", intro, count=1).strip()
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


def parse_document(path: Path, root: Path, cfg: dict) -> dict:
    raw = path.read_text(encoding="utf-8")
    metadata, body = {}, raw
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if match:
        for line in match.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                metadata[key.strip()] = parse_scalar(value)
        body = raw[match.end():].strip()

    paragraphs = []
    in_fence = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        if stripped.startswith(("#", "|", "-", ">")) or re.match(r"^\d+\.", stripped):
            continue
        paragraphs.append(stripped)

    rel = path.relative_to(root).as_posix()
    parts = path.relative_to(root).parts
    parent = path.parent.name
    top_folder = parts[0] if len(parts) > 1 else None
    inferred_module = top_folder.replace("-", " ").title() if top_folder else ""

    # Sem `updated` no frontmatter: cai para a data de modificacao do arquivo,
    # para que docs livres (sem frontmatter) ainda mostrem "Atualizado em".
    mtime = datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()

    return {
        "id": metadata.get("id", rel[:-3]),
        "type": metadata.get("type", infer_type(parent)),
        "module": metadata.get("module", inferred_module),
        "collection": metadata.get("collection", parent.title() if path.parent != root else "Raiz"),
        "title": metadata.get("title", path.stem.replace("-", " ").title()),
        "source": rel,
        "updated": str(metadata.get("updated") or mtime),
        "status": metadata.get("status", ""),
        "owner": metadata.get("owner", ""),
        "tags": metadata.get("tags", []),
        "favorite": metadata.get("favorite", False),
        "temperatura": metadata.get("temperatura", cfg.get("temperatura_padrao", "fria")),
        "confidence": str(metadata.get("confianca", metadata.get("confidence", ""))).lower(),
        "gap": bool(metadata.get("lacuna", metadata.get("gap", False))),
        # Léxico (collection lexico/, type=termo): decode de termos/siglas/apelidos.
        "termo": metadata.get("termo", ""),
        "aliases": metadata.get("aliases", []),
        "vigencia": str(metadata.get("vigencia", "")).lower(),
        "significado": metadata.get("significado", metadata.get("meaning", "")),
        "correto_ref": metadata.get("correto_ref", metadata.get("correct_ref", "")),
        "summary": paragraphs[0] if paragraphs else "",
        "blocks": parse_blocks(body),
        "_raw_links": extract_raw_links(rel, body),
        "_wikilinks": WIKILINK_RE.findall(strip_code(body)),
        "_body_tokens": est_tokens(body),  # corpo pos-frontmatter, p/ economia index-first
    }


def strip_code(body: str) -> str:
    """Remove blocos cercados e trechos de crase antes de procurar links.

    Uma entrada que *documenta* a sintaxe — escrevendo `[[alvo]]` ou
    `[texto](x.md)` dentro de crase como exemplo — nao esta ligando a nada;
    sem isto o exemplo virava aresta fantasma no grafo de backlinks. Vale so
    para extracao de link: o corpo renderizado na wiki continua intacto.
    """
    body = FENCE_RE.sub("\n", body)
    return INLINE_CODE_RE.sub(" ", body)


def extract_raw_links(source: str, body: str) -> list[str]:
    """Extrai hrefs .md do corpo e resolve relativo ao arquivo-fonte."""
    entry_dir = Path(source).parent
    hrefs = []
    for href in LINK_RE.findall(strip_code(body)):
        if href.startswith("http"):
            continue
        resolved = (entry_dir / href).as_posix()
        hrefs.append(resolved)
    return hrefs


def build_wikilink_index(entries: list) -> dict:
    """Chave normalizada -> id, para resolver `[[alvo]]`.

    Aceita id completo (`colecao/slug`), caminho da fonte (com ou sem `.md`) e
    slug final. O slug final e a forma dominante: numa base real escreve-se
    `[[fim-de-turno]]`, nao `[[questoes-abertas/fim-de-turno]]`. Sem ele, os
    backlinks da wiki ignoravam praticamente toda ligacao feita por wikilink.

    Chave disputada por duas entradas e descartada — melhor nenhum backlink que
    um backlink errado.
    """
    index: dict = {}
    ambiguous = set()
    for e in entries:
        src = e["source"]
        for key in {str(e["id"]), src, src[:-3], src.rsplit("/", 1)[-1][:-3]}:
            key = key.strip().lower()
            if not key:
                continue
            if index.get(key, e["id"]) != e["id"]:
                ambiguous.add(key)
            else:
                index[key] = e["id"]
    for key in ambiguous:
        index.pop(key, None)
    return index


def resolve_backlinks(entries: list, root: Path) -> None:
    """Popula links_to e cited_by em cada entrada."""
    # Mapeia source relativa → id
    source_to_id = {e["source"]: e["id"] for e in entries}
    wiki_index = build_wikilink_index(entries)

    for entry in entries:
        resolved_ids = []
        for target in entry.pop("_wikilinks", []):
            key = target.strip().lower()
            tid = wiki_index.get(key[:-3] if key.endswith(".md") else key)
            if tid and tid != entry["id"]:
                resolved_ids.append(tid)
        for href in entry.pop("_raw_links", []):
            # Normaliza: remove ../ e ./
            try:
                normalized = Path(href).as_posix()
                # Tenta match direto
                target = source_to_id.get(normalized + ".md") or source_to_id.get(normalized)
                if not target:
                    # Tenta sem extensao
                    for src, eid in source_to_id.items():
                        if src.replace(".md", "") == normalized:
                            target = eid
                            break
                if target and target != entry["id"]:
                    resolved_ids.append(target)
            except Exception:
                pass
        entry["links_to"] = list(set(resolved_ids))

    # Computa cited_by (indice reverso)
    cited_by: dict[str, list[str]] = {e["id"]: [] for e in entries}
    for entry in entries:
        for target_id in entry["links_to"]:
            if target_id in cited_by:
                cited_by[target_id].append(entry["id"])

    for entry in entries:
        entry["cited_by"] = cited_by.get(entry["id"], [])


def entry_flat_text(entry: dict) -> str:
    """Texto achatado de uma entrada para RAG embedding."""
    parts = [entry.get("title", ""), entry.get("summary", "")]
    for block in entry.get("blocks", []):
        if block.get("title"):
            parts.append(block["title"])
        if block.get("text"):
            parts.append(block["text"])
        if block.get("table"):
            parts.extend(block["table"].get("headers", []))
            for row in block["table"].get("rows", []):
                parts.extend(row)
    parts.extend(entry.get("tags", []))
    return " ".join(p for p in parts if p)


def compute_stats(entries: list, cfg: dict, root: Path) -> dict:
    collections = len(set(e["collection"] for e in entries if e["collection"]))
    dates = sorted([e["updated"] for e in entries if e["updated"]], reverse=True)
    quentes = sum(1 for e in entries if e.get("temperatura") == "quente")
    low_conf = sum(1 for e in entries if e.get("confidence") in {"baixa", "low"})
    gaps = sum(1 for e in entries if e.get("gap"))

    # Economia index-first (espelha tokens-kb.py): comparar carregar TUDO (dump)
    # contra indice + entradas quentes + a maior fria (pior caso) para 1 pergunta.
    def body_tokens(e):
        return int(e.get("_body_tokens", 0))
    index_name = str(cfg.get("indice", cfg.get("index", "README.md")))
    index_file = root / index_name
    index_tokens = est_tokens(index_file.read_text(encoding="utf-8")) if index_file.exists() else 0
    # O indice e contado a parte; nao deve entrar nas somas de entradas (evita dupla contagem).
    corpus = [e for e in entries if e.get("source", "").lower() != index_name.lower()]
    all_tokens = sum(body_tokens(e) for e in corpus)
    hot_tokens = sum(body_tokens(e) for e in corpus if e.get("temperatura") == "quente")
    cold_tokens = [body_tokens(e) for e in corpus if e.get("temperatura") != "quente"]
    target_tokens = max(cold_tokens) if cold_tokens else 0
    dump_tokens = index_tokens + all_tokens
    index_first_tokens = index_tokens + hot_tokens + target_tokens
    saving_pct = round((1 - index_first_tokens / dump_tokens) * 100) if dump_tokens else 0

    return {
        "total": len(entries),
        "collections": collections,
        "quentes": quentes,
        "low_confidence": low_conf,
        "gaps": gaps,
        "updated": dates[0] if dates else "",
        "generated": datetime.date.today().isoformat(),
        "nome": str(cfg["nome"]),
        "skill_version": SKILL_VERSION,
        "dump_tokens": dump_tokens,
        "index_first_tokens": index_first_tokens,
        "saving_pct": saving_pct,
        "tokenizer": TOKENIZER,
    }


def iter_markdown(root: Path, index_name: str = "README.md"):
    # O indice (README.md ou o configurado em .kb.yml) e o mapa da base, nao uma
    # entrada: e contado a parte em compute_stats e vira o resumo do llms.txt. Excluido
    # aqui para nao inflar total/grafo nem aparecer como "Readme" na sidebar.
    # (Espelha EXCLUDE_FILES de tokens-kb.py, que ja exclui readme.md.)
    skip = EXCLUDE_FILES | {index_name.lower()}
    for path in sorted(root.rglob("*.md")):
        if set(path.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if path.name.lower() in skip:
            continue
        yield path


def _oneline(text: str, limit: int = 140) -> str:
    """Achata para uma linha e trunca, para o sumario de cada link no llms.txt."""
    flat = re.sub(r"\s+", " ", text or "").strip()
    return (flat[: limit - 1] + "…") if len(flat) > limit else flat


def build_llms_txt(entries: list, cfg: dict, root: Path) -> str:
    """Indice curado no padrao llms.txt (https://llmstxt.org).

    Links relativos a raiz da base — apontam para os .md reais, para um agente
    abrir so a entrada certa. Entradas quentes vem primeiro; o resto agrupado
    por modulo/colecao. E artefato derivado: regerar quando os .md mudarem.
    """
    nome = str(cfg["nome"])

    # Resumo (blockquote): descricao do .kb.yml, ou 1o paragrafo do indice.
    desc = str(cfg.get("descricao", cfg.get("description", ""))).strip()
    if not desc:
        index_name = str(cfg.get("indice", cfg.get("index", "README.md")))
        index_file = root / index_name
        if index_file.exists():
            for line in index_file.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if s and not s.startswith(("#", "|", "-", ">", "[")) and not re.match(r"^\d+\.", s):
                    desc = s
                    break

    out = [f"# {nome}", ""]
    if desc:
        out += [f"> {_oneline(desc, 200)}", ""]
    # Proveniencia: qual versao da skill gerou este indice (para quem consome a
    # base por LLM/embedding saber a origem). Linha de detalhe livre, permitida
    # pelo padrao llms.txt entre o resumo e as secoes.
    if SKILL_VERSION:
        out += [f"_Gerado pela skill intellecta v{SKILL_VERSION}._", ""]

    def link_line(e: dict) -> str:
        note = _oneline(e.get("summary", ""))
        marks = []
        if e.get("gap"):
            marks.append("a investigar")
        if e.get("confidence") in {"baixa", "low"}:
            marks.append("confiança: baixa")
        suffix = f" ⟨{', '.join(marks)}⟩" if marks else ""
        base = f"- [{e['title']}]({e['source']})"
        return base + (f": {note}" if note else "") + suffix

    def lex_line(e: dict) -> str:
        termo = e.get("termo") or e["title"]
        vig = e.get("vigencia") or "canonical"
        sig = _oneline(e.get("significado") or e.get("summary", ""), 160)
        al = e.get("aliases") or []
        al_s = f" · aliases: {', '.join(al)}" if al else ""
        ref = f" → {e['correto_ref']}" if e.get("correto_ref") else ""
        return f"- **{termo}** [{vig}]{al_s} — {sig}{ref}"

    def is_lex(e: dict) -> bool:
        return e.get("type") == "termo"

    # Léxico primeiro: o agente decodifica termos/siglas/apelidos ANTES de responder.
    # Entradas de léxico saem do agrupamento quente/frio para não duplicar.
    lex = [e for e in entries if is_lex(e)]
    if lex:
        out.append("## Léxico (decodifique termos antes de responder)")
        out += [lex_line(e) for e in sorted(lex, key=lambda e: (e.get("termo") or e["title"]).lower())]
        out.append("")

    hot = [e for e in entries if e.get("temperatura") == "quente" and not is_lex(e)]
    if hot:
        out.append("## Quentes (contexto sempre carregado)")
        out += [link_line(e) for e in sorted(hot, key=lambda e: e["title"])]
        out.append("")

    cold = [e for e in entries if e.get("temperatura") != "quente" and not is_lex(e)]
    groups: dict[str, list] = {}
    for e in cold:
        key = e.get("module") or e.get("collection") or "Geral"
        groups.setdefault(str(key), []).append(e)
    for key in sorted(groups):
        out.append(f"## {key}")
        out += [link_line(e) for e in sorted(groups[key], key=lambda e: e["title"])]
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def main() -> None:
    here = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    root = resolve_base(here)
    cfg = read_kb_config(root)
    # Mundo drive: a wiki e gerada na pasta-ponteiro, nao no Drive — o build reescreve
    # centenas de arquivos a cada rodada, e cada um viraria upload (e conflito, com
    # duas pessoas buildando). Os .md e o llms.txt ficam no Drive.
    docs = here / str(cfg.get("pasta_wiki", "wiki"))
    (docs / "data").mkdir(parents=True, exist_ok=True)

    index_name = str(cfg.get("indice", cfg.get("index", "README.md")))
    entries = [parse_document(p, root, cfg) for p in iter_markdown(root, index_name)]
    resolve_backlinks(entries, root)
    stats = compute_stats(entries, cfg, root)

    # Sharding: indice leve (metadados + searchText achatado, SEM blocks pesados)
    # carregado upfront; conteudo (blocks) por entrada em chunks .js sob demanda.
    entries_dir = docs / "data" / "entries"
    entries_dir.mkdir(parents=True, exist_ok=True)
    for old in entries_dir.glob("*.js"):
        old.unlink()  # remove chunks de entradas renomeadas/removidas

    slim = []
    for entry in entries:
        meta = {k: v for k, v in entry.items() if k != "blocks" and not k.startswith("_")}
        meta["searchText"] = entry_flat_text(entry)
        slim.append(meta)
        chunk = json.dumps(entry.get("blocks", []), ensure_ascii=False)
        eid = json.dumps(entry["id"], ensure_ascii=False)
        (entries_dir / (entry_slug(entry["id"]) + ".js")).write_text(
            f"window.__KB_BODY=window.__KB_BODY||{{}};window.__KB_BODY[{eid}]={chunk};\n",
            encoding="utf-8",
        )

    # search-index.js — indice leve para a wiki HTML
    payload = json.dumps(slim, ensure_ascii=False, indent=2)
    stats_payload = json.dumps(stats, ensure_ascii=False)
    (docs / "data" / "search-index.js").write_text(
        f"window.KNOWLEDGE_INDEX = {payload};\nwindow.KB_STATS = {stats_payload};\n",
        encoding="utf-8",
    )

    # rag-index.jsonl — para ingestao em pipeline de embedding
    rag_lines = []
    for entry in entries:
        rag_lines.append(json.dumps({
            "skill_version": SKILL_VERSION,  # proveniencia: versao que gerou o chunk
            "id": entry["id"],
            "title": entry["title"],
            "type": entry["type"],
            "collection": entry["collection"],
            "source": entry["source"],
            "updated": entry["updated"],
            "status": entry["status"],
            "owner": entry["owner"],
            "tags": entry["tags"],
            "temperatura": entry["temperatura"],
            "confidence": entry["confidence"],
            "gap": entry["gap"],
            "vigencia": entry.get("vigencia", ""),
            "aliases": entry.get("aliases", []),
            "links_to": entry["links_to"],
            "text": entry_flat_text(entry),
        }, ensure_ascii=False))
    (docs / "data" / "rag-index.jsonl").write_text(
        "\n".join(rag_lines) + "\n", encoding="utf-8"
    )

    # lexico.json — índice de decode (termo+aliases -> vigência+significado+correto_ref).
    # Artefato pequeno e dedicado: consumido pelo agente (decodificar antes de responder),
    # pela busca e por chat/RAG. Só termos (type=termo / collection lexico).
    lex_entries = [e for e in entries if e.get("type") == "termo"]
    if lex_entries:
        lexico = [{
            "termo": e.get("termo") or e["title"],
            "id": e["id"],
            "aliases": e.get("aliases") or [],
            "vigencia": e.get("vigencia") or "canonical",
            "significado": e.get("significado") or e.get("summary", ""),
            "correto_ref": e.get("correto_ref", ""),
            "source": e["source"],
        } for e in lex_entries]
        (docs / "data" / "lexico.json").write_text(
            json.dumps(lexico, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # llms.txt — indice curado para LLMs, na raiz da base (links -> .md reais)
    (root / "llms.txt").write_text(build_llms_txt(entries, cfg, root), encoding="utf-8")

    # Templates HTML/JS/CSS
    index_html = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
    index_html = (
        index_html
        .replace("{{NOME}}", str(cfg["nome"]))
        .replace("{{LANG}}", str(cfg.get("idioma", cfg.get("language", "en-US"))))
        .replace("{{THEME_STYLE}}", build_theme_style(cfg))
    )
    (docs / "index.html").write_text(index_html, encoding="utf-8")
    shutil.copyfile(TEMPLATE_DIR / "app.js", docs / "app.js")
    shutil.copyfile(TEMPLATE_DIR / "styles.css", docs / "styles.css")

    # vendor (ex.: mermaid.min.js) — copia para docs/ para a wiki rodar offline / file://
    vendor_src = TEMPLATE_DIR / "vendor"
    if vendor_src.is_dir():
        (docs / "vendor").mkdir(exist_ok=True)
        for f in sorted(vendor_src.glob("*")):
            if f.is_file():
                shutil.copyfile(f, docs / "vendor" / f.name)

    quentes = stats["quentes"]
    flags = f"{quentes} quente{'s' if quentes != 1 else ''}"
    if stats["gaps"]:
        flags += f", {stats['gaps']} lacuna{'s' if stats['gaps'] != 1 else ''}"
    if stats["low_confidence"]:
        flags += f", {stats['low_confidence']} baixa confianca"
    ver = f" | skill v{SKILL_VERSION}" if SKILL_VERSION else ""
    print(
        f"[knowledge] base '{cfg['nome']}'{ver} | {len(entries)} entradas ({flags}) "
        f"-> {docs / 'index.html'} + rag-index.jsonl + llms.txt"
    )


if __name__ == "__main__":
    main()
