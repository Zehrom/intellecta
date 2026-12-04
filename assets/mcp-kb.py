"""MCP server para uma base de conhecimento da skill intellecta.

Expoe a recuperacao index-first (index -> quentes -> uma entrada) para QUALQUER
cliente MCP (Claude Desktop, Cursor, Windsurf, ...), nao so Claude Code/Codex.

Implementado em JSON-RPC 2.0 sobre stdio com a biblioteca padrao — sem o SDK
`mcp`, sem `pip install`. Coerente com o resto da skill: zero dependencias.

Uso (registrado pelo cliente MCP, nao rodado a mao):
    python mcp-kb.py <caminho-da-base>
    # ou via env: KB_ROOT=<caminho-da-base> python mcp-kb.py

Ferramentas expostas:
    kb_index    — lista o indice (id/titulo/tipo/colecao/temperatura/sintese), sem corpos
    kb_hot      — corpo completo de todas as entradas quentes (contexto sempre-ativo)
    kb_search   — busca full-text; devolve ids + trechos para localizar a entrada
    kb_get      — corpo Markdown de UMA entrada por id
    kb_capture  — cria uma entrada nova (nao sobrescreve); persiste memoria de projeto

stdout e o canal do protocolo: nada e impresso la fora do JSON-RPC. Logs vao no stderr.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
from pathlib import Path

# stdout = canal do protocolo (UTF-8, sem traducao de newline). Logs -> stderr.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")

SERVER_NAME = "intellecta"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL = "2024-11-05"

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md", "readme.md"}


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


TYPE_BY_FOLDER = {
    "decisoes": "decisao", "decisions": "decisao",
    "conceitos": "conceito", "concepts": "conceito",
    "procedimentos": "procedimento", "procedures": "procedimento",
    "ideias": "ideia", "ideas": "ideia",
    "estudos": "estudo", "studies": "estudo",
    "fontes": "fonte", "sources": "fonte",
    "perguntas": "pergunta", "questions": "pergunta",
    "insights": "insight",
}


def log(*a):
    print("[mcp-kb]", *a, file=sys.stderr, flush=True)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower().strip())
    return re.sub(r"-+", "-", s).strip("-") or "entrada"


# ── Base ────────────────────────────────────────────────────────────────────

def kb_root() -> Path:
    arg = next((a for a in sys.argv[1:] if not a.startswith("-")), None)
    return resolve_base(Path(arg or os.environ.get("KB_ROOT") or Path.cwd()))


def split_frontmatter(raw: str) -> tuple[dict, str]:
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


def first_paragraph(body: str) -> str:
    in_fence = False
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not s:
            continue
        if s.startswith(("#", "|", "-", ">")) or re.match(r"^\d+\.", s):
            continue
        return s
    return ""


def load_entries(root: Path) -> list[dict]:
    """Re-escaneia a base a cada chamada — mantem o servidor sempre fresco."""
    entries = []
    for p in iter_md(root):
        meta, body = split_frontmatter(p.read_text(encoding="utf-8"))
        rel = p.relative_to(root).as_posix()
        parent = p.parent.name
        title = meta.get("title")
        if not title:
            h1 = re.search(r"^#\s+(.+?)\s*$", body, re.MULTILINE)
            title = h1.group(1) if h1 else p.stem.replace("-", " ").title()
        mtime = datetime.date.fromtimestamp(p.stat().st_mtime).isoformat()
        entries.append({
            "id": meta.get("id", rel[:-3]),
            "title": title,
            "type": meta.get("type", TYPE_BY_FOLDER.get(parent.lower(), "nota")),
            "collection": meta.get("collection", parent.title() if p.parent != root else "Raiz"),
            "temperatura": str(meta.get("temperatura", "fria")).lower(),
            "gap": str(meta.get("lacuna", meta.get("gap", ""))).lower() == "true",
            "updated": str(meta.get("updated") or mtime),
            "summary": first_paragraph(body),
            "body": body.strip(),
            "source": rel,
        })
    return entries


# ── Tools ─────────────────────────────────────────────────────────────────────

def tool_index(_args, entries):
    hot = [e for e in entries if e["temperatura"] == "quente"]
    cold = [e for e in entries if e["temperatura"] != "quente"]
    lines = [f"# Index — {len(entries)} entries ({len(hot)} hot)", ""]
    def row(e):
        flags = []
        if e["temperatura"] == "quente":
            flags.append("HOT")
        if e["gap"]:
            flags.append("gap")
        tag = f" [{', '.join(flags)}]" if flags else ""
        note = f" — {e['summary']}" if e["summary"] else ""
        return f"- `{e['id']}` ({e['type']}/{e['collection']}){tag}: {e['title']}{note}"
    if hot:
        lines.append("## Hot (load these always)")
        lines += [row(e) for e in hot] + [""]
    lines.append("## All entries")
    lines += [row(e) for e in cold]
    return "\n".join(lines)


def tool_hot(_args, entries):
    hot = [e for e in entries if e["temperatura"] == "quente"]
    if not hot:
        return "No hot entries in this base."
    parts = []
    for e in hot:
        parts.append(f"# {e['title']}  (`{e['id']}`)\n\n{e['body']}")
    return "\n\n---\n\n".join(parts)


def tool_search(args, entries):
    query = str(args.get("query", "")).strip().lower()
    limit = int(args.get("limit", 8) or 8)
    if not query:
        return "Provide a non-empty 'query'."
    terms = [t for t in re.split(r"\s+", query) if t]
    scored = []
    for e in entries:
        hay = (e["title"] + " " + e["summary"] + " " + e["body"] + " " + e["type"]).lower()
        score = sum(hay.count(t) for t in terms)
        if score:
            scored.append((score, e))
    scored.sort(key=lambda x: (-x[0], x[1]["title"]))
    if not scored:
        return f"No matches for '{query}'."
    out = [f"{len(scored)} match(es) for '{query}' (top {min(limit, len(scored))}):", ""]
    for score, e in scored[:limit]:
        pos = e["body"].lower().find(terms[0])
        snip = e["body"][max(0, pos - 40): pos + 120].replace("\n", " ").strip() if pos >= 0 else e["summary"]
        out.append(f"- `{e['id']}` ({e['type']}): {e['title']}\n    …{snip}…")
    return "\n".join(out)


def tool_get(args, entries):
    eid = str(args.get("id", "")).strip()
    if not eid:
        return "Provide an entry 'id'."
    e = next((x for x in entries if x["id"] == eid), None)
    if e is None:
        e = next((x for x in entries if eid.lower() in x["id"].lower() or eid.lower() in x["title"].lower()), None)
    if e is None:
        return f"No entry matches id '{eid}'. Use kb_index or kb_search to find it."
    head = f"# {e['title']}\n\n*id:* `{e['id']}` · *type:* {e['type']} · *collection:* {e['collection']} · *updated:* {e['updated']} · *source:* {e['source']}"
    return f"{head}\n\n{e['body']}"


def tool_capture(args, _entries, root: Path):
    title = str(args.get("title", "")).strip()
    body = str(args.get("body", "")).strip()
    if not title or not body:
        return ("error", "kb_capture requires 'title' and 'body'.")
    folder = str(args.get("folder", "") or "").strip().strip("/\\")
    etype = str(args.get("type", "") or "").strip()
    if not folder:
        folder = "decisoes" if etype == "decisao" else "notas"
    if not etype:
        etype = TYPE_BY_FOLDER.get(folder.lower(), "nota")
    today = datetime.date.today().isoformat()
    slug = slugify(title)
    dest_dir = (root / folder).resolve()
    # Trava: o destino tem de ficar dentro da base.
    if root not in dest_dir.parents and dest_dir != root:
        return ("error", "folder escapes the base root.")
    dest = dest_dir / f"{slug}.md"
    if dest.exists():
        return ("error", f"{folder}/{slug}.md already exists — kb_capture never overwrites.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    fm = (f"---\ntitle: {title}\ntype: {etype}\nstatus: rascunho\n"
          f"updated: {today}\ntemperatura: fria\n---\n\n# {title}\n\n{body}\n")
    dest.write_text(fm, encoding="utf-8")
    logf = root / "log.md"
    entry_line = f"- capture (mcp): created [[{folder}/{slug}]] — {title}\n"
    if logf.exists():
        logf.write_text(logf.read_text(encoding="utf-8").rstrip() + "\n" + entry_line, encoding="utf-8")
    else:
        logf.write_text(f"# Operations log\n\n## {today}\n{entry_line}", encoding="utf-8")
    return ("ok", f"Created {folder}/{slug}.md. Regenerate the wiki with build-wiki.py to publish it.")


TOOLS = [
    {
        "name": "kb_index",
        "description": "List the knowledge base index — every entry's id, title, type, collection, temperature, and one-line summary, WITHOUT bodies. Read this FIRST to decide which entry to open.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "kb_hot",
        "description": "Return the full Markdown of all HOT (always-on) entries — architecture, conventions, live decisions. Load these once at the start of a task.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "kb_search",
        "description": "Full-text search across the base; returns matching entry ids with snippets. Use to locate the one cold entry to open.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Words to search for."},
                "limit": {"type": "integer", "description": "Max results (default 8)."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "kb_get",
        "description": "Return the full Markdown of ONE entry by id (exact, or fuzzy by id/title). Open only the entry you need.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Entry id (from kb_index/kb_search)."}},
            "required": ["id"],
        },
    },
    {
        "name": "kb_capture",
        "description": "Create a NEW atomic entry (Markdown) in the base to persist a decision/concept/learning. Never overwrites. After capture, the wiki must be regenerated to publish it.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "body": {"type": "string", "description": "Markdown body of the entry."},
                "type": {"type": "string", "description": "e.g. decisao | conceito | nota (inferred from folder if omitted)."},
                "folder": {"type": "string", "description": "Target subfolder, e.g. 'decisoes' (defaults by type)."},
            },
            "required": ["title", "body"],
        },
    },
]


def call_tool(name: str, args: dict, root: Path):
    """Retorna (text, is_error)."""
    entries = load_entries(root)
    if name == "kb_index":
        return tool_index(args, entries), False
    if name == "kb_hot":
        return tool_hot(args, entries), False
    if name == "kb_search":
        return tool_search(args, entries), False
    if name == "kb_get":
        return tool_get(args, entries), False
    if name == "kb_capture":
        status, text = tool_capture(args, entries, root)
        return text, status == "error"
    return f"Unknown tool: {name}", True


# ── JSON-RPC / stdio ────────────────────────────────────────────────────────

def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def reply(req_id, result):
    send({"jsonrpc": "2.0", "id": req_id, "result": result})


def reply_error(req_id, code, message):
    send({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})


def handle(msg: dict, root: Path):
    method = msg.get("method")
    req_id = msg.get("id")
    is_request = req_id is not None

    if method == "initialize":
        client_proto = (msg.get("params") or {}).get("protocolVersion") or DEFAULT_PROTOCOL
        reply(req_id, {
            "protocolVersion": client_proto,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
        return
    if method in ("notifications/initialized", "initialized"):
        return  # notification, no reply
    if method == "ping":
        if is_request:
            reply(req_id, {})
        return
    if method == "tools/list":
        reply(req_id, {"tools": TOOLS})
        return
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            text, is_err = call_tool(name, args, root)
        except Exception as exc:  # nunca derruba o servidor
            log("tool error:", repr(exc))
            text, is_err = f"Tool '{name}' failed: {exc}", True
        reply(req_id, {"content": [{"type": "text", "text": text}], "isError": is_err})
        return

    if is_request:
        reply_error(req_id, -32601, f"Method not found: {method}")


def main() -> int:
    root = kb_root()
    log(f"serving base: {root}  (tools: {', '.join(t['name'] for t in TOOLS)})")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            log("bad JSON line ignored")
            continue
        try:
            handle(msg, root)
        except Exception as exc:
            log("handler error:", repr(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
