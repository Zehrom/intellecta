# Intellecta

**English** · [Português (BR)](README.pt-BR.md) · [Español](README.es.md)

[![CI](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml/badge.svg)](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml)

<p align="center"><img src="media/hero.svg" alt="Intellecta — token-cheap project memory for AI agents, in plain Markdown" width="100%"></p>

**Durable, token-cheap project memory for AI agents — plain Markdown, no RAG.**
`capture → link → lint`

_An open product by **Zehrom**._

**Intellecta** builds and curates an LLM-wiki for your project: a skill for **Claude Code** and **Codex CLI** (invoked as `/intellecta`, or `/intellecta:intellecta` when installed as a plugin) — and an **MCP server** for any other client (Cursor, Windsurf, Claude Desktop). Knowledge lives as Markdown on disk; the agent reads a lightweight index first and opens only what it needs. The source files are the source of truth — the browsable wiki, the `llms.txt` machine index, and the embedding feed are all generated, and the wiki opens straight from `file://`: no server, no build pipeline, no Node.js.

---

## The problem

LLM sessions are stateless. Each new conversation starts cold — no memory of past decisions, conventions, or open questions. You re-explain everything (expensive) or lose context (costly the other way).

RAG is the usual answer: chunk, embed, index, retrieve. It works at scale, but it's heavy machinery for one developer or a small team working locally — and it turns your prose into lossy chunks you can't read back.

---

## The method — LLM-wiki

An **LLM-wiki** is a Markdown wiki an agent builds and maintains over immutable sources. Intellecta is one, and it is opinionated. Five tenets:

- **Markdown is the truth.** Everything else — wiki, indexes, embeddings — is generated and disposable. Edit the `.md`, regenerate.
- **Index before content.** The agent reads a light index, then opens *one* entry. It never loads the whole vault.
- **Hot and cold.** A handful of always-on entries (architecture, live decisions) ride in every session; the rest load on demand.
- **Every claim is traceable.** Immutable `raw/` sources plus an append-only `log.md` — no orphaned assertions.
- **Capture costs nothing.** Drop a note with a title and a body; type, id, date, and links are inferred.

The loop is **`capture → link → lint`**: write the note, let backlinks form, run the linter. That's the whole discipline.

**Prior art.** The shape has several parents: Zettelkasten's atomic linked notes, the source-then-derived split of docs-as-code, and [A-MEM](https://arxiv.org/abs/2502.12110) (NeurIPS 2025), which formalized agentic Zettelkasten memory. Andrej Karpathy named and popularized it as [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) in April 2026, and the family resemblance is real — immutable `raw/`, a generated wiki, a schema file, an ingest/query/lint triad. That is the skeleton. What Intellecta adds is everything that keeps a base alive past week three: a hot/cold context budget, `.kb.yml` per base, a persistence contract, a linter that is code rather than instruction, a Léxico, a TF-IDF curation dossier, a static wiki, and an MCP server. "LLM-wiki" is used here as a category, the way "docs-as-code" is.

**Why hot is declared, not measured.** The hot/cold budget rests on one claim: what an agent should always carry is the entry that says *where things live*, not the entry everyone cites. [Kleinberg's HITS](https://en.wikipedia.org/wiki/HITS_algorithm) drew that line in 1999 — an *authority* is pointed to by many (content); a *hub* points to many (the resource list that guides you to the authorities) — and the two are measured on opposite axes. Rank a vault by inbound links and the content rises while the map sinks, which is why `guia: true` is declared by the author and only *suggested* by out-degree. [Diátaxis](https://diataxis.fr/) makes the same move for documentation: classify a page by the need it serves, never by how popular it is. The failure mode is not hypothetical in agent retrieval either — graph-RAG systems that traverse by Personalized PageRank are [documented](https://arxiv.org/pdf/2503.04338) to get diverted into high-degree hub nodes before reaching the evidence that matters. And the argument for a small always-on context over a ranked one is the same one the [llms.txt playbook for coding agents](https://dev.to/toyama0919/using-llmstxt-with-cursor-and-claude-code-a-concrete-playbook-4jln) makes: the win is predictable entry points and less always-on context, not rankings.

---

## Why it's different

Plenty of tools now put Markdown in front of an agent — Karpathy's LLM Wiki as a pattern, Basic Memory and ReMe as products, Obsidian's own first-party agent skills. The edge isn't Markdown, and it isn't "no RAG" (the industry already moved there). It's what keeps a base alive after week three:

- **A persistence contract, not a good intention.** Intellecta wires the project's `CLAUDE.md`/`AGENTS.md` *and* session hooks, so "record this in the base" fires deterministically instead of depending on the model remembering. Hooks alone are not new — claude-mem records every session through them — but the contract decides *what* lands (durable, curated knowledge, in Markdown) and *which* base it lands in.
- **A context budget.** Hot/cold with a hard cap: a handful of always-on entries plus the one the index points to. Nothing else has a notion of what the agent should always know — or of what it must *not* carry.
- **Curation with a human in the loop.** Curador reads a cheap TF-IDF dossier, applies real judgment, and proposes merges / moves / links / status changes — you confirm per batch. Maintenance is what kills every second brain; this is the answer to it.
- **Zero infrastructure, every face generated.** stdlib only — no vector DB, no server, no Node. The same Markdown becomes a `file://` wiki, an `llms.txt` index, a JSONL embedding feed, and an MCP server.

See the [feature comparison](#comparison) below.

---

## Features

**For the agent (token efficiency)**
- Hot/cold temperature layers — `guia: true` + `temperatura: quente` entries load automatically every session. Hot is reserved for **index entries**: the synthesis, branch maps, a component's front door. Everything else is cold, loaded on demand, however often it is cited.
- Index-first retrieval: `README.md` → hot entries → one cold entry → done. Replaces RAG for most project knowledge at a fraction of the token cost.
- Automatic backlinks: `links_to` (forward references) and `cited_by` (reverse index) computed at build time from Markdown links.
- `llms.txt` curated index at the base root (llms.txt standard) — a machine-readable map linking to the real entries, hot first. Its real consumers today are coding agents (Cursor, Claude Code, Continue, Cline), not web crawlers.
- Source-level traceability: `raw/` immutable sources + `log.md` append-only operations log.

**For the wiki (human consumption)**
- Static HTML wiki generated by a single Python script — opens in any browser via `file://`
- Full-text search with accent normalization and inline highlight — sharded index: lightweight metadata + `searchText` upfront, per-entry content loaded on demand (scales without shipping the whole base)
- Document-flow article rendering: inline Markdown (bold/italic/code/links, blockquotes, rules, tables) and Mermaid diagrams (Mermaid is bundled locally — renders fully offline, no CDN)
- Dark mode toggle (persisted) + per-base theme palettes — accent-tinted, set via `theme:` in `.kb.yml`
- Collapsible explorer tree grouped by module → collection, state persisted per node
- Force-directed graph of backlinks — drag nodes, zoom/pan, hover to focus, click to navigate
- RAG export: `rag-index.jsonl` — one flat-text JSON line per entry, ready for Chroma, Pinecone, or any embedding pipeline
- Visual signals: hot entries (orange dot / graph halo / badge) and quality flags (low confidence, gap)

**For the workflow**
- One `.kb.yml` per base — the skill reads it and respects it, no global config
- Supports parallel bases with distinct roles (personal vs. official) and routing between them
- Linter (`lint-kb.py`): errors — broken `.md` links, hot overflow, an index grown past its cap, an invalid Léxico `vigencia`; warnings — hot without `guia`, orphans, unresolved wikilinks, stale `a validar`, low confidence, gaps, duplicate titles, missing frontmatter, a grown folder with no README of its own, Drive conflict copies
- Bulk frontmatter normalizer (`frontmatter-kb.py`): fills missing frontmatter across all `.md` in one pass (dry-run by default, `--write` to apply)
- Works with both Claude Code (`/intellecta`) and Codex CLI
- The base lives **locally, in Google Drive, or bridged between both** (`mundo` in `.kb.yml`) — and moves between them in either direction with one command (`mundo-kb.py`)

---

## Operations — what you ask /intellecta to do

`/intellecta` is a single trigger; ask in plain language and it runs the right step:

- **Capture** — drop a note (title + body in the right folder); `id`/`type`/`collection`/`updated` are inferred.
- **Ingest** — for material from outside (a document, transcript, paper): park it in `raw/`, agree the takeaways with you *before* writing, then write the entry **and update every neighbour it touches** — concepts it confirms or contradicts, `entidades/` pages it names, links on both ends.
- **Query** — index-first: `README` → hot entries → the one cold entry. Replaces RAG, saves tokens. Answering is a write: a synthesis across entries lands in `analises/`, a wrong entry gets fixed, a dead end becomes a `lacuna: true` stub.
- **Curador** — "tidy the base": a dossier proposes merges / moves / links / status promotions (you in the loop), plus the persistence contract.
- **Léxico** — decode terms (acronyms, nicknames, wrong or ambiguous) before answering.
- **Wiki / llms.txt** — generate the artifacts: the *contract* that external consumers read — a docs site, search/chat, a dashboard (e.g. a future companion tool, **Vox**).

---

## Zero dependencies

The wiki builder (`assets/build-wiki.py`) uses only the Python standard library. No `pip install`. No Node.js. No build pipeline.

```
python build-wiki.py <path-to-your-kb>
```

That's it. Outputs `wiki/index.html` + `wiki/data/search-index.js` + `wiki/data/rag-index.jsonl`, plus `llms.txt` at the base root (a curated index for LLMs, following the [llms.txt](https://llmstxt.org) standard).

---

## How it works

```
your-kb/
├── .kb.yml                  # base config (name, language, structure, role)
├── README.md                # index: the map — what exists and where
├── overview.md              # optional — the synthesis; hot by default
├── llms.txt                 # generated — curated index for LLMs (llms.txt standard)
├── log.md                   # append-only operations log (agent-written)
├── raw/                     # immutable sources — read-only, not ingested
├── conceitos/
│   └── some-concept.md      # atomic entry with frontmatter
├── decisoes/
│   └── some-decision.md
├── entidades/               # optional — people/teams/services, dated sourced facts
│   └── some-service.md
├── analises/                # optional — second-order: derived from other entries
│   └── some-comparison.md
└── wiki/                    # generated — do not edit by hand
    ├── index.html
    ├── app.js
    ├── styles.css
    └── data/
        ├── search-index.js  # lightweight metadata + searchText (no heavy blocks)
        ├── entries/         # one <slug>.js content chunk per entry, lazy-loaded
        └── rag-index.jsonl
```

### Entry frontmatter

A capture needs only a title and a body — the frontmatter block itself is optional. The build (and `frontmatter-kb.py`) infer `id`, `type` (from the folder), `collection`, and `updated` (from a date in the body, else file mtime):

```markdown
# A concept that stands on its own

Body goes here. Nothing else required.
```

Add frontmatter only to override an inference or opt into a feature:

```yaml
---
title: Entry title              # else the first H1, then the filename
type: conceito                  # else inferred from the folder (decisoes → decisao, …)
status: consolidado             # rascunho | consolidado | a validar | obsoleto | superseded
tags: [tag-a, tag-b]
favorite: false                 # true = selected by default when the wiki opens
guia: true                      # index entry: says where things live — the reason to be hot
temperatura: quente             # quente = loaded every session | fria (default) = on demand
confianca: alta                 # quality signal: alta | media | baixa  (lacuna: true marks a gap)
---
```

### `.kb.yml`

```yaml
nome: my-kb
idioma: pt-BR                   # or en-US, es, etc.
indice: README.md
estrutura: numerada-tematica    # numerada-tematica | tematica | plana
papel: oficial                  # unica | oficial | pessoal
arquivo_legado: _arquivo/
artefatos_html: true            # enables wiki generation
temperatura_padrao: fria
max_quentes: 5
mundo: local                    # local | drive | ponte — see below
```

---

## Versioning

A base is just files, so it makes a great Git repo. The rule: **version the source, ignore the build.**

- **Commit:** `*.md`, `.kb.yml`, `README.md`, `raw/`, `log.md`, and `llms.txt`.
- **Ignore:** the wiki folder (`wiki/` by default; `docs/` if you set `wiki_dir: docs`) — it is regenerated by `build-wiki.py`, and its `search-index.js` churns on every build. A ready-made ignore file lives at [`references/kb.gitignore`](references/kb.gitignore).
- **Commit messages** (Conventional Commits, scope `kb`): `docs(kb): add <entry>`, `docs(kb): update <entry>`, `chore(kb): lint pass YYYY-MM-DD`.

**Publishing the wiki?** The build writes to `wiki/` by default; GitHub Pages serves a branch's root or `/docs` natively. To publish via Pages, set `wiki_dir: docs` in `.kb.yml`, commit the folder (drop it from `.gitignore`), and point Settings → Pages → *Deploy from a branch* → `/docs`. Or keep `wiki/` and deploy via Actions — pick one path.

> Already committed `docs/` before adding the ignore? `.gitignore` only affects *untracked* files — run `git rm -r --cached wiki/` once (keeps files on disk), then commit.

---

## Local, Google Drive, or both

A base can live in the project folder (`mundo: local`, the default), in a shared Google Drive folder (`mundo: drive` — the project keeps only `.kb.yml`, as a pointer every script follows), or in both, kept in sync (`mundo: ponte`, "bridge": git history on the local copy, Drive for the people who are not in the repo).

```bash
python <skill>/assets/mundo-kb.py my-kb --to ponte --drive "Shared drives/Team/kb" --write
python <skill>/assets/mundo-kb.py my-kb --sync --write
python <skill>/assets/mundo-kb.py my-kb --to drive --write
```

- **Drive is a folder, not an API.** Google Drive for desktop already syncs; Intellecta just finds the folder — no OAuth, still stdlib only. `drive:` is written as you see it and resolves on every machine: any drive letter, macOS, and the Drive's language (`My Drive` = `Meu Drive` = `Mi unidad`).
- **Migrate in any direction** — local → drive, drive → local, into and out of the bridge, or connect a fresh clone to a base that already lives in Drive. Dry-run first; a local file leaves only after its copy in Drive is checked byte-for-byte.
- **The bridge never overwrites.** Three-way sync: a change on one side is copied; a change on both is a conflict that waits for you (or `--prefer local|drive`); `log.md` is merged by line; a deletion goes to a trash folder; an empty side (Drive not mounted) aborts the run.
- **Native, not remembered.** With a bridged base, the Curador syncs at session start and end; in `drive`, the session hook hands the agent the real path.

Details: [`references/mundo.md`](references/mundo.md).

---

## Installation

**Requirement: Python 3.10+ on the PATH** (stdlib only, no `pip install`). Without it the skill still works — the agent reads and writes the base index-first — but the scripts do not run: wiki, linter, Curador dossier, the session hook, `mundo` sync and the MCP server. On Windows: `winget install Python.Python.3.12`.

**Claude Code — plugin (recommended).** In a Claude Code session:

```
/plugin marketplace add Zehrom/intellecta
/plugin install intellecta@zehrom
```

The skill shows up as `/intellecta:intellecta` (or just ask; it triggers from its description). Update later with `/plugin marketplace update zehrom`. The plugin also brings Curador's session hooks: they run in every project but stay silent unless that project accepted the persistence contract (`curador-kb.py <project> --write`), so nothing is written to the project's `.claude/settings.json`.

**Any Agent Skills tool (Claude Code, Codex, Cursor and others):**

```bash
npx skills add Zehrom/intellecta
```

**Codex and ChatGPT — OpenAI plugin.** `npx skills add` above already installs it for Codex. For the OpenAI plugin directory, `python scripts/build-openai-package.py` builds `dist/intellecta-openai-<version>.zip`: skills only, without the session hooks the directory does not accept — Curador keeps working through the contract in `AGENTS.md`.

**Manual — clone and link** (development, or to pin a version). This repo is the skill itself; point your tools at it with directory junctions (no admin required on Windows):

**Windows**
```powershell
# Claude Code
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\intellecta" `
         -Target "C:\path\to\intellecta"

# Codex (older versions read ~/.codex/skills)
New-Item -ItemType Junction -Path "$env:USERPROFILE\.agents\skills\intellecta" `
         -Target "C:\path\to\intellecta"
```

**macOS / Linux**
```bash
# Claude Code
ln -s /path/to/intellecta ~/.claude/skills/intellecta

# Codex (older versions read ~/.codex/skills)
ln -s /path/to/intellecta ~/.agents/skills/intellecta
```

Both tools share the same repo via the junction/symlink — `git pull` once, both tools see the update immediately.

**Where the scripts live.** The commands in this README write `<skill>/assets/...`: `<skill>` is the folder Intellecta is installed in — your clone (linked as `~/.claude/skills/intellecta`) for a manual install, `~/.claude/plugins/cache/zehrom/intellecta/<version>/` for the plugin, or the folder `npx skills` chose. You rarely type them: ask `/intellecta` and the agent runs the right script from wherever it is installed.

---

## Any MCP client (Cursor, Windsurf, Claude Desktop)

The same base is reachable from any MCP client through a built-in server — implemented in pure Python stdlib, **no `mcp` SDK, no `pip install`**. Add it to your client's `mcpServers` (template in [`references/mcp.json`](references/mcp.json)):

```json
{
  "mcpServers": {
    "knowledge": {
      "command": "python",
      "args": ["/abs/path/to/intellecta/assets/mcp-kb.py", "/abs/path/to/your-kb"]
    }
  }
}
```

It exposes the index-first flow as tools:

| Tool | What it does |
|------|--------------|
| `kb_index` | the lightweight index — ids, titles, types, summaries, no bodies. Read first. |
| `kb_hot` | full text of all hot entries — load once per task |
| `kb_search` | full-text search → entry ids + snippets, to locate the cold entry |
| `kb_get` | full Markdown of one entry by id |
| `kb_capture` | create a new entry (never overwrites) — persist memory from any client |

Same retrieval discipline, same Markdown source — now from editors and desktop apps too.

---

## Quick start

```bash
# 1. Install — in a Claude Code session: /plugin marketplace add Zehrom/intellecta
#    then /plugin install intellecta@zehrom. Or clone and link it (steps 1-2):
git clone https://github.com/Zehrom/intellecta

# 2. Link it into your tool (see Installation above for Windows junctions)
ln -s "$(pwd)/intellecta" ~/.claude/skills/intellecta

# 3. Create a new knowledge base
mkdir my-project-kb && cd my-project-kb

# 4. Ask Claude Code to set it up
# In your Claude Code session: /intellecta
# The skill detects no .kb.yml, asks a few questions, and scaffolds the base.

# 5. Generate the wiki (when ready)
python <skill>/assets/build-wiki.py .
# Open wiki/index.html in your browser
```

---

## Using it day to day

**New project (base from scratch).** Run `/intellecta`. With no `.kb.yml` present, the skill asks a couple of questions (name, language, role, theme) and scaffolds `.kb.yml` + a `README.md` index.

**Adopt an existing project (`.md` already there, or none yet).** One command bootstraps the whole base — picks where it lives, scaffolds `.kb.yml` + index, normalizes frontmatter, builds the wiki:

```
python <skill>/assets/init-kb.py <project> --type dev|pessoal|docs   # dry-run
python <skill>/assets/init-kb.py <project> --type dev --write          # apply
```

- `dev` → base in a `knowledge/` **subfolder**, so it never touches the repo's own `README.md`/`CLAUDE.md`.
- `pessoal` → the folder itself is the base. `docs` → in place, concept/source oriented.

Dry-run by default; never overwrites; idempotent. The scaffold is deterministic — then the agent (via `/intellecta`) does the *guided adoption*: summaries, hot/cold, backlinks, index. (Just need frontmatter filled, no scaffold? `frontmatter-kb.py <base> --write` does only that — fill-only.)

**Capture (the daily move).** Drop a note in the right folder (`decisoes/`, `conceitos/`, …) with an `# H1` title and the body — that is all that is required. `type` (from the folder), `id`, `collection`, and `updated` are inferred.

**Update the wiki (`wiki/`) — not automatic.** Regenerate when you want:

```
python <skill>/assets/build-wiki.py <base>
```

For auto-rebuild on save, leave the watcher running in a terminal:

```
python <skill>/assets/watch-wiki.py <base>
```

**Open / search.** Double-click `wiki/index.html` (`file://`, no server). Search, dark mode, tree, graph, and Mermaid all work offline.

**Health check (optional).** `python <skill>/assets/lint-kb.py <base>` flags broken links, orphans, hot overflow, low confidence, and gaps.

The flow: capture → `frontmatter-kb --write` → `build-wiki` (or the watcher) → open `wiki/index.html`.

---

## Curador — semantic curation & the persistence contract

**Curador** is Intellecta's active curation, with two halves: it keeps what's already in the base clean (tidy-up), and it makes the project *feed* the base (persistence contract). A librarian both organizes the shelves and makes sure papers get filed.

**Tidy-up.** Linting catches *mechanical* defects (broken links, hot overflow, stale status). Curador catches *semantic* ones — duplication, drift, missed connections — and resolves them **with you in the loop**, never silently.

```
python <skill>/assets/intellecta-kb.py <base>          # Markdown dossier (--json for machine output)
```

The script is the deterministic skeleton: it computes TF-IDF cosine similarity across entries (no embeddings, no network, stdlib only) and emits a **shortlist of candidates** in eight buckets — near-duplicates (merge?), mislocated entries (move?), suggested links (close but unlinked), temperature shifts (by function — `guia: true`, never by citation count), undeclared hubs (out-degree above in-degree — the HITS signature of an index entry nobody marked), lifecycle drift (stale status), **contradictions**, and index drift (missing from the README) — plus a compact **semantic map** (title + summary per entry).

**Contradictions get quoted, not scored.** Two entries can each be well-formed and jointly wrong — the most dangerous defect a base can carry, because both read as true. The dossier flags topically-close pairs on three lexical signals — the same term with disjoint numbers (`TTL de 300s` vs `TTL de 900s`), one side negating what the other asserts, or two live decisions on one topic with neither marked `superseded` — and always prints **both conflicting excerpts**, so the judgment comes from the text.

**No second embedding model — the agent is the engine.** Why not bolt on Ollama or sentence-transformers? Because the skill already runs inside a strong semantic model. TF-IDF is only the cheap lexical shortlist; the real semantic judgment is the agent's. The one thing embeddings buy in RAG — finding what's similar without reading everything — is already solved by index-first: the semantic map is small enough for the agent to scan whole, so it catches the cases lexical misses (same idea, different words) at the cost of titles+summaries, zero dependency. The agent reads only the flagged entries, discards false positives, proposes a plan grouped by action, and **confirms each batch with you** before merging, moving, or relinking. Merges keep history (`superseded`/`_archive/`), moves fix inbound links, and the pass closes with a `log.md` line, a wiki rebuild, and a lint to prove nothing broke.

**Persistence contract.** A base only helps if knowledge actually lands in it — and native memory can't guarantee that (it's point-in-time and personal). So Curador plants the rule where the agent loads it every session:

```
python <skill>/assets/curador-kb.py <project> --write     # contract + hooks (dry-run without --write)
```

It appends an idempotent block to the project's `CLAUDE.md` **and** `AGENTS.md` ("record durable knowledge in the base, consult the index first, keep native memory for ephemeral hints") and merges session hooks into `.claude/settings.json`: `SessionStart` injects a one-line reminder at every session start — the deterministic reinforcement — and, for a base bridged to Drive, `SessionEnd` syncs on the way out. Installed as a plugin, the hooks ship with the plugin and nothing is written to `settings.json`. Additive and safe: never overwrites, never duplicates, never clobbers an invalid `settings.json`. Run it right after adoption, so the gesture that creates the base also installs the discipline that keeps it fed.

**More than one base in a project?** Curador finds every `.kb.yml` on its own, reads each base's `role` (personal/official) and the `routing` rule, and writes a single contract listing them with which-to-use guidance — no extra config. (E.g. a personal strategy base outside the repo + the team's official base inside it.)

## Token economy (measured)

The retrieval order that replaces RAG:

```
README.md index          (lightweight map of the whole base)
    ↓
All quente entries       (permanent session context — architecture, live decisions)
    ↓
One cold entry           (the specific thing you need)
    ↓
Attachments / code       (only if the entry points there)
```

Answering one question never needs the whole base — only the index, the hot entries, and the one cold entry that matters. `tokens-kb.py` measures the difference on **your** base:

```
python <skill>/assets/tokens-kb.py <base>
```

It reports two strategies for the same question — *dump* (index + every entry) vs *index-first* (index + hot + one cold entry):

```
small lab base   (18 entries):   6,933 → 2,909 tokens   ·  58% fewer  (worst case)
larger real base ( 9 long docs): 24,264 → 5,904 tokens  ·  76% fewer
```

The savings **grow with the base**: *dump* scales with the whole vault, while *index-first* stays roughly flat (index + hot + one entry). Token counts use `tiktoken` when installed, else a ~4-chars/token estimate — the ratio is tokenizer-independent.

Recommended limit: **5 hot entries per base** — and since hot means `guia: true`, that ceiling is mostly a consequence: a base has few genuine front doors. The synthesis, the branch map, the entry point of each live component.

**But cheap is only half the claim.** `tokens-kb.py` assumes the right entry was found — the "one cold entry" in its arithmetic is the target you handed it. Whether the index carries enough signal to *reach* that entry is a separate question, and `eval-kb.py` is what answers it:

```
python <skill>/assets/eval-kb.py <base> --scaffold   # write the questions
python <skill>/assets/eval-kb.py <base>              # build the run
python <skill>/assets/eval-kb.py <base> --score      # accuracy x cost
```

The agent sees only the index and the hot entries, names the one cold entry it would open, and the script scores that against each question's gold entry — so the headline is **routing accuracy at a measured token cost**, not one without the other. It is a regression detector and an index-quality probe, not an adversarial benchmark: it tells you reliably whether today's index routes better than last month's. Every miss names an entry that exists and was not reached — an index defect, and the input to the next Curador pass.

---

## Repo layout

```
intellecta/
├── SKILL.md                # skill instructions (name + description frontmatter)
├── README.md               # this file (English)
├── README.pt-BR.md         # Portuguese (BR) translation
├── README.es.md            # Spanish translation
├── VERSION                 # single source of the version (plugin.json follows it)
├── CHANGELOG.md            # changelog, pt-BR (+ CHANGELOG.en.md, CHANGELOG.es.md)
├── media/hero.svg          # project hero image (README banner)
├── media/icon.svg          # square icon (OpenAI plugin package)
├── .claude-plugin/         # Claude Code plugin + marketplace manifests (version = VERSION)
├── packaging/openai/       # OpenAI plugin manifest, portable format (version = VERSION)
├── hooks/hooks.json        # plugin's Curador hooks — silent unless the project has the contract
├── skills/intellecta/      # plugin entry point: gives the skill a stable name, points to the root SKILL.md
├── references/             # read on demand — progressive disclosure
│   ├── adoption.md         # creating/adopting a base; full .kb.yml format
│   ├── collections.md      # lexico/, entidades/, analises/, overview.md
│   ├── curador.md          # tidy-up protocol + persistence contract
│   ├── ingest.md           # ingesting outside material into the base
│   ├── graphify.md         # reading a foreign graph without importing its words
│   ├── eval.md             # routing harness: accuracy x token cost
│   ├── artifacts.md        # HTML wiki, llms.txt, RAG export, MCP server
│   ├── maintenance.md      # linting, frontmatter normalization, Git
│   ├── mundo.md            # where the base lives: local, Google Drive, or bridged
│   ├── python.md           # Python check: detect, offer install, never silently
│   ├── models.md           # templates: .kb.yml, index, entry, decision, source, log
│   ├── kb.gitignore        # ready-made .gitignore for a knowledge base
│   └── mcp.json            # example mcpServers config
├── assets/
│   ├── build-wiki.py       # static wiki generator (pure Python stdlib)
│   ├── watch-wiki.py       # regenerates the wiki on save (1s polling, no deps)
│   ├── lint-kb.py          # knowledge-base linter (broken links, orphans, …)
│   ├── init-kb.py          # adopt an existing project (presets dev/pessoal/docs)
│   ├── frontmatter-kb.py   # bulk frontmatter normalizer (dry-run / --write)
│   ├── tokens-kb.py        # measures index-first vs whole-base token cost
│   ├── eval-kb.py          # routing harness — does the index reach the right entry?
│   ├── mcp-kb.py           # MCP server (pure stdlib) — exposes the base to any client
│   ├── intellecta-kb.py    # Curador dossier: TF-IDF candidates (dups, drift, contradictions)
│   ├── curador-kb.py       # persistence contract: CLAUDE.md/AGENTS.md + session hooks
│   ├── mundo-kb.py         # local / Drive / bridge: status, 3-way sync, migration both ways
│   └── wiki/               # wiki template (index.html, app.js, styles.css, vendor/mermaid.min.js)
├── scripts/
│   ├── build-openai-package.py  # builds the OpenAI plugin ZIP (skills only, no hooks)
│   ├── check-changelog-sync.py  # checks the three CHANGELOGs keep the same versions and sections
│   ├── check-plugin-manifest.py # checks plugin.json, marketplace.json and hooks against VERSION and SKILL.md
│   ├── check-readme-sync.py # checks every README translation stays in sync
│   └── check-skill-size.py  # fails if SKILL.md body exceeds the 5k-token budget
├── tests/                  # wiki build, inline Markdown renderer and mundo sync tests (run in CI)
├── .github/workflows/ci.yml # CI: checks + tests on every push
├── agents/
│   └── openai.yaml         # Codex CLI interface metadata
├── NOTICE                  # attributions (vendored Mermaid)
└── LICENSE                 # MIT
```

---

## Comparison

Against the tools that actually occupy this space today — not general-purpose note apps. `prompt` means the behavior exists as an instruction the model may or may not follow, not as code.

|                                            | Intellecta | LLM Wiki (gist) | Basic Memory | ReMe | Obsidian + Skills | claude-mem |
|--------------------------------------------|:---:|:---:|:---:|:---:|:---:|:---:|
| Plain Markdown as source of truth           | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| No index/DB beyond the `.md` files          | ✓ | ✓ | — | — | — | — |
| Zero pip / npm dependencies                 | ✓ | ✓ | — | — | — | — |
| Deterministic automation (code, not prompt) | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Hot/cold layers with a hard cap             | ✓ | — | — | — | — | — |
| Session hooks (in code, not prompt) | ✓ | — | — | — | — | ✓ |
| Persistence contract (`CLAUDE.md`/`AGENTS.md`) | ✓ | — | — | — | — | — |
| Base linter (links, orphans, stale status)  | ✓ | prompt | — | — | — | — |
| Conversational curation, confirmed per batch| ✓ | prompt | — | — | — | — |
| Léxico — term/acronym decoding layer        | ✓ | — | — | — | — | — |
| Own static wiki (`file://`, no app)         | ✓ | — | — | — | — | — |
| `llms.txt` + JSONL embedding export         | ✓ | — | — | — | — | — |
| MCP server for any client                   | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Unprompted consolidation of notes           | — | — | — | ✓ | — | — |
| Bi-temporal history + provenance            | — | — | — | — | — | — |
| Public benchmark score                      | — | — | — | — | — | — |

The last three rows are honest gaps. Unprompted consolidation is ReMe's `auto_dream`; bi-temporal history and provenance ship in tools such as [mnemonic](https://github.com/modeled-information-format/mnemonic); and no Markdown-first tool, this one included, has yet been measured on the [Agent Memory Leaderboard](https://github.com/AML-memory/agent-memory-leaderboard). They are on the roadmap, in that order.

[claude-mem](https://github.com/thedotmack/claude-mem) is a different layer: it records every session automatically into a local SQLite database, with search. It sits in this table because it uses the same session hooks; the two can run side by side.

---
## License

MIT
