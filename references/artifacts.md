> Read when generating, updating or explaining the **HTML wiki**, `llms.txt`, the embedding export, or when serving a base over **MCP** to another client. Referenced from `SKILL.md`.

# Artifacts — wiki, llms.txt, RAG export, MCP

## HTML artifacts (navigable, searchable wiki)

Optional, enabled by `html_artifacts: true` in `.kb.yml`. Generates a static wiki under `<base>/wiki/` (configurable via `wiki_dir`/`pasta_wiki` in `.kb.yml`; set it to `docs` for GitHub Pages) that opens directly in the browser (including via `file://`, no server) with search by title, tag, and content.

- Generate / update: `python <skill>/assets/build-wiki.py <path-to-base>`. The script reads `.kb.yml`, scans `.md` files (ignores `wiki/`, `docs/`, `scripts/`, `.git`, `node_modules`, `assets/`, `raw/`, plus `log.md` and `CLAUDE.md`), and writes `wiki/index.html`, `wiki/app.js`, `wiki/styles.css`, `wiki/data/search-index.js`, `wiki/data/entries/<slug>.js` (per-entry chunks), and `wiki/data/rag-index.jsonl`.
- Auto-regenerate while editing: `python <skill>/assets/watch-wiki.py <path-to-base>` watches the base (`.md` + `.kb.yml`, 1s polling, no dependencies) and rebuilds the wiki on every save. Leave it running in a terminal.
- Search is **sharded** for scale (single mode, no toggle): `search-index.js` exports a lightweight `window.KNOWLEDGE_INDEX` — per-entry metadata + backlinks + temperature + a flattened `searchText` (full-text searchable), but **without** the heavy renderable `blocks` — plus `window.KB_STATS`. Each entry's body lives in its own `data/entries/<slug>.js` chunk, injected on demand when the entry is opened (via `<script>`, not `fetch`, so `file://` still works). This keeps the upfront payload small as the base grows.
- `rag-index.jsonl` exports one JSON line per entry with flattened text, ready for ingestion into Chroma, Pinecone, or any embedding pipeline.
- `llms.txt` (written at the **base root**, following the [llms.txt](https://llmstxt.org) standard) is a curated machine index: H1 with the base name, a one-line summary, then links to the real `.md` files grouped by module/collection, hot entries first, each with a one-line note. Because it lives at the root, its links resolve to the actual source entries — an agent (or any LLM crawler) reads `llms.txt` and opens only the relevant entry. This is the index → entry flow as a portable, standard file.
- The wiki has: sidebar with dynamic type filters and a collapsible explorer tree grouped by module → collection; full-text search with accent normalization and inline highlight; dark mode toggle and per-base theme palettes (accent-tinted, set via `theme:` in `.kb.yml`); hero with base stats; document-flow article rendering with inline Markdown (bold/italic/code/links, blockquotes, rules, tables) and Mermaid diagrams; quality badges (low confidence / gap); "Cited by" panel with automatic backlinks; force-directed graph of backlinks with drag, zoom/pan, and hover focus.
- The wiki folder is a **derived artifact**: never edit by hand. Edit the `.md` files and regenerate. Regenerate whenever any `.md` in the base changes.
- Markdown remains the source of truth and the primary retrieval path for the agent (index → entry). The HTML wiki is for human consumption in the browser.


## MCP server (any client)

The same base can be served to any MCP client (Cursor, Windsurf, Claude Desktop) by `assets/mcp-kb.py` — a stdio JSON-RPC server in pure stdlib (no `mcp` SDK, no `pip`). Register it in the client's `mcpServers` (template: `references/mcp.json`) with the base path as the argument. It exposes the index-first flow as tools: `kb_index` (read first), `kb_hot`, `kb_search`, `kb_get`, and `kb_capture` (create-only). `kb_capture` writes a new `.md` entry and logs it; regenerate the wiki afterward to publish it. Inside Claude Code / Codex you already have the base as files — the MCP server is for *other* clients.

**Base in Google Drive** (`mundo: drive`, see `references/mundo.md`): pass the pointer folder to any of these scripts — they follow it to the entries in Drive. The wiki is then built into the pointer folder, not into Drive (a build rewrites hundreds of files; each would be an upload and, with two people building, a conflict); `llms.txt` stays next to the entries. The MCP server registered with the pointer serves the Drive copy.
