---
name: intellecta
description: Creates, adopts, queries, and maintains local Markdown-first knowledge bases, configurable per project via .kb.yml. Replaces RAG locally by reading the index and opening only the relevant entry, minimizing tokens. Use when the user asks for a knowledge base, KB, wiki, living documentation, to record/query project knowledge, consolidate sources, decisions, learnings, open questions, procedures, or organize acquired knowledge into searchable Markdown files. Also runs Curador — Intellecta's curation: conversational semantic tidy-up (finds duplicates, mislocated entries, missing links, and index drift, reorganizing the base with you in the loop) and the persistence contract that wires a project's CLAUDE.md/AGENTS.md and a SessionStart hook so durable knowledge always lands in the base instead of only in native memory.
---

# Intellecta — Local Knowledge-Base Curator

> **Intellecta** is the product/brand and the skill `name` (invoked as `/intellecta`); **LLM-Wiki** is the method; the *knowledge base* / `.kb.yml` / wiki is the substrate Intellecta curates. Auto-discovery is driven by the skill's **description** (knowledge base, KB, wiki, …), so the brand-named command `/intellecta` keeps intent-based triggering while making Intellecta the identity.

## Purpose

Turn acquired knowledge into structured, traceable, locally searchable Markdown files — without a RAG service. The base is the source of truth; the agent reads a lightweight index and opens only the relevant entry, minimizing reads and token spend.

This skill is **generic and configurable**: it does not impose a single structure. Each base defines its own conventions once in `.kb.yml`, and the skill respects them from that point on.

## Core principle: the base is in charge

Before applying any convention from this document, **find and read the `.kb.yml` at the root of the base**. Whatever is there overrides the defaults here. The defaults below only apply when a new base is being created and the user has not specified anything.

## Detection and configuration (always first)

0. **Always ask the language first — `pt-BR` or `en-US`** — whenever creating or adopting a base, before writing anything. Ask it as the opening question (e.g. *"Idioma da base: pt-BR ou en-US?"*). Skip only when a `.kb.yml` already defines `language`/`idioma` (then honor it silently) or the user already stated the language in this request. The chosen value flows into `.kb.yml` and into every script via `--lang`.
1. Identify the target base folder. Look in order for: `.kb.yml` at the root of a knowledge folder in the project; folders named `BaseDeConhecimento/`, `knowledge/`, `kb/`, `docs-md/`; or whatever the user points to.
2. **If `.kb.yml` exists**: read it and follow its conventions (name, language, structure, index, role, routing). Do not reorganize the base to a different pattern unless explicitly asked.
3. **If it does NOT exist** but a base is already in place (e.g. a `knowledge/` folder with a README): treat it as an existing base, infer conventions from what is already there, and offer to write a `.kb.yml` to lock them in.
4. **If creating a new base**: ask (or confirm defaults) and write the `.kb.yml`. Decisions to make at creation time:
   - **name** of the root folder (e.g. `knowledge`, `kb`, `docs`)
   - **language** — already asked in step 0 (`pt-BR` or `en-US`)
   - **index**: entry-point file (default `README.md`)
   - **structure**: `numbered-thematic` | `thematic` | `flat`
   - **role**: `single` | `official` | `personal` (for projects with more than one base)
   - **routing** (optional): where mature content should be promoted to

### `.kb.yml` — format

```yaml
# Configuration for this knowledge base
name: knowledge             # root folder name
language: en-US             # documentation language
index: README.md            # index / entry-point file
structure: numbered-thematic  # numbered-thematic | thematic | flat
role: official              # single | official | personal
description: ...            # optional one-liner; becomes the llms.txt summary
legacy_archive: _archive/   # folder for archived / outdated items
html_artifacts: false       # if true, generates a static HTML wiki
# Optional: routing rule between parallel bases
routing:
  promotes_to: ../docs-official
  rule: "drafts and strategy stay here; consolidated reference goes to the official base"
```

`.kb.yml` keys may be written in **English or Portuguese** — both are accepted and normalized (`name`/`nome`, `language`/`idioma`, `index`/`indice`, `structure`/`estrutura`, `role`/`papel`, `description`/`descricao`, `legacy_archive`/`arquivo_legado`, `html_artifacts`/`artefatos_html`, `default_temperature`/`temperatura_padrao`, `max_hot`/`max_quentes`).

## Adopting an existing project

When the user points the skill at a project that already has Markdown (or none yet), bootstrap in two layers — deterministic scaffold first, then *you* (the agent) enrich.

**1. Scaffold (deterministic, `init-kb.py`).** Run a dry-run, show the plan, then apply:

```
python <skill>/assets/init-kb.py <project> --type dev|pessoal|docs [--lang pt-BR|en-US]   # dry-run
python <skill>/assets/init-kb.py <project> --type dev --write                              # apply
```

Presets decide **where the base lives** and its defaults:
- `dev` → base in a `knowledge/` **subfolder** so it never touches the repo's own `README.md`/`CLAUDE.md`; pre-creates decision/concept/procedure folders.
- `pessoal` → the folder itself is the base (the notes already are the knowledge); free thematic structure.
- `docs` → in place, concept/source oriented.

It writes `.kb.yml` + an index `README.md` (never overwrites), normalizes frontmatter on every `.md` (via `frontmatter-kb.py`), and builds the wiki. Safe and idempotent.

**2. Guided adoption (intelligent — this is your job).** A script can't summarize; you do. After the scaffold, for the adopted entries:
- read each one and write a one-line `summary` (and a sharper `title` if the H1 is weak);
- set `temperatura: quente` on the few entries that are always-relevant (per the preset hint: for `dev`, architecture decisions / conventions / live blockers), respecting `max_hot`;
- add `[[wikilinks]]`/relative `.md` links between related entries so backlinks form;
- fill the index `README.md` (theme map + recent items) and append a line to `log.md`;
- flag thin or unsourced entries with `confianca: baixa` / `lacuna: true`.

Then regenerate the wiki. The split is the rule: **`init-kb.py` builds the skeleton; the agent writes the meaning.**

## Structure (defaults, overridden by .kb.yml)

For `structure: numbered-thematic` (recommended default, mirrors a mature project):

- `README.md` — index: overview, theme map, recent items, open questions.
- `01-...md`, `02-...md` — numbered fundamentals, read in order.
- Thematic subfolders (`flows/`, `architecture/`, `<domain>/`, ...) — each with its own `README.md` index when it grows.
- `lexico/` (optional) — controlled vocabulary: one entry per term that needs **decoding** (acronyms, nicknames, ambiguous or wrong terms). `type: termo`; extra fields `aliases`, `vigencia` (`canonical | deprecated | errado | ambiguo`), `significado`, `correto_ref`. The build emits `data/lexico.json` and a **Léxico** section at the top of `llms.txt`, so the agent decodes terms before answering. The linter validates `vigencia` and that `correto_ref` resolves for `errado`/`deprecated`.
- `entidades/` (optional) — one page per **entity** the base keeps referring to: a person, team, organization, service, or tool. `type: entidade`; extra fields `aliases`, `kind`. An entity page is not an explanation (that is a concept) and not a decoding (that is a `lexico/` term) — it is a node that **accumulates dated, sourced facts** over time, so the graph has something to hang off. Fill `## Facts` with `<date> — <fact> — Source: …` lines; when a fact stops holding, strike it and put the replacement under it.
- `analises/` (optional) — **second-order** entries. An analysis records no new knowledge: it derives a conclusion (a comparison, a synthesis, a trade-off, an answer worth keeping) from entries that already exist, and every step names the first-order entry it came from via `derives_from` + links. If it cannot be reconstructed from those entries, it is not an analysis — the missing piece belongs in a first-order entry first. This is where the base *composes* instead of merely accumulating.
- `overview.md` (optional, at the base root) — the base's **synthesis**, as distinct from the index. `README.md` is the *map* (what exists, where); `overview.md` is the *picture* (what the base currently believes, in prose, in one pass). `type: overview` and `temperatura: quente` are set automatically by `frontmatter-kb.py`, so it counts against `max_quentes` — which is the point: it is the single most valuable thing to carry into every session. **Rewrite it, never append**; an overview that only grows has stopped being a synthesis.
- `_archive/` — archived documents (outdated or redundant), kept for history only.

For `structure: flat`: a few `.md` files per topic + one `README.md` index. Use in small bases.

Markdown is the source of truth. HTML, SVG, PDF, SQL, and JSON may coexist as attachments, but they do not replace the Markdown entry that explains them.

## Multiple bases and routing

A project may intentionally have more than one base (e.g. a personal/strategic one and an official/shared one). In that case:

- Each base has its own `.kb.yml` with a distinct `role`.
- Do not force a merge. Keeping them separate may be intentional.
- Use `routing` to promote mature content from one base to another, recording the consolidated version at the destination.
- When writing new knowledge, choose the base by role: reasoning / strategy / ideas in progress go in the personal base; consolidated, shareable reference goes in the official base.

## Sources (`raw/`) and operations log (`log.md`)

Optional but recommended for traceability (part of the LLM-Wiki method):

- **`raw/`** holds immutable source material — pasted documents, transcripts, exported pages, code excerpts. The agent reads `raw/` but never edits it, so every claim stays verifiable against its origin. Files under `raw/` are NOT ingested as wiki entries.
- Knowledge entries cite their origin by linking to the `raw/` path (e.g. `Source: raw/2026-06-15-call.md`), giving source-level traceability instead of lossy chunks.
- **`log.md`** (at the base root) is an append-only operations log written by the agent — one dated line per capture / ingest / decision / lint operation, noting which entries were created or updated. It is the base's memory of how it evolved. The build never touches it and does not treat it as an entry.

## Capture flow (recording knowledge)

Capture should be almost frictionless. The only things that genuinely need a human are **a title, the body, and the right folder** — everything else is inferred.

**Fast path:**
1. Drop a note in the right thematic subfolder, named in kebab-case by subject, with an `# H1` title and the body. One topic per file (atomic); extract what's reusable, don't transcribe the whole conversation.
2. Run `python <skill>/assets/frontmatter-kb.py <base> --write` — it fills missing frontmatter for every `.md` at once (fill-only, never overwrites): `id` (from path), `type` (from the folder — `decisoes/`→`decisao`, `ideias/`→`ideia`, …), `collection` (from the folder), `updated` (date found in the body, else file mtime), `status: rascunho`.
3. Add a line to the base's `README.md` index (recent items / theme map) and, if the base uses `log.md`, a one-line operation record (date · what · which entries).

**Minimal-frontmatter philosophy:** a valid entry needs only an `# H1` + the right folder. `type` is a free label, inferred from the folder. Add other fields only when they earn their place:
- `temperatura: quente` — the agent should always load it (cap ~5/base).
- `confidence: low` / `lacuna: true` — quality signals that drive the linter and show in the wiki + `llms.txt`.
- `favorite`, `tags`, `owner` — when useful for the wiki.

Mark uncertainties as `to validate` and point to the origin. Write a **decision** entry when a real choice is made, and an **open question** entry when a doubt is worth tracking.

### Ingest — when the input is a source, not a note

The fast path above is for a thought you already have. **Ingest** is for material arriving from outside: a pasted document, a transcript, an exported page, a paper, a long code excerpt. It is deliberately *not* frictionless, because a source is the one moment where a base either compounds or just gets bigger.

1. **Park the source, unaltered.** Write it to `raw/<YYYY-MM-DD>-<slug>.md` and never edit it again. Everything downstream cites this path.
2. **Read it, then talk before writing.** Tell the user what you take from it — the two or three claims worth keeping, what contradicts the base, what it leaves open — and let them correct you. Do not skip to writing files. The user knows which parts matter; you know what the base already holds. The takeaway is better than either of you alone, and this is the only step where that conversation is cheap.
3. **Write the entry**, at the agreed altitude, citing `Source: raw/…`. One topic per file, as always.
4. **Propagate to the neighbours — this is the part that is usually skipped.** A source almost never touches exactly one entry. Before closing, open the entries the new one relates to and update them in the same pass:
   - the concepts/decisions the source **confirms** (raise `confidence`, add the citation), **contradicts** (fix, or mark `superseded` and point to the survivor), or **dates** (refresh `updated`);
   - the `entidades/` pages of every person, team, service, or tool it names — add the dated, sourced fact;
   - links **on both ends**, so backlinks actually form;
   - a `lacuna: true` stub for anything the source revealed as missing.
5. **Close.** Update the index, append one `log.md` line naming *every* entry created or touched, and regenerate the wiki if `html_artifacts: true`.

Step 4 is what separates a knowledge base from a folder of summaries. A source that lands without disturbing anything around it almost certainly was not read properly — if nothing needed updating, say so explicitly rather than leaving it implied.

## Query flow (replacing RAG, saving tokens)

Entries have two temperature levels:
- **Hot** (`temperatura: quente`): loaded into context every session. Use for architecture, active conventions, live decisions. Recommended limit: 5 per base.
- **Cold** (default): loaded on demand, when the index points to them.

**Decode terms first.** If the base has a `lexico/`, `llms.txt` opens with a **Léxico** section (and `data/lexico.json` is available). Resolve the user's shorthand / acronyms / nicknames against it *before* answering: `errado` → use the correct `significado`, never the literal alias (flag the misconception); `deprecated` → prefer the current term; `ambiguo` → disambiguate by context; `canonical` → use directly.

Then go from light to heavy:

1. Read the base's `README.md` index (map + recent items).
2. Load **all** entries with `temperatura: quente` — they are the permanent session context.
3. Use the index map to locate candidate cold entries.
4. Open **only** the relevant cold entries — do not scan the whole base.
5. Only then, if necessary, descend into attachments (HTML / SQL / JSON) or into code.
6. Distinguish confirmed answers, inferences, and gaps. On conflict, prefer the more recent or authoritative entry and flag the conflict.
7. **Close the loop — answering is a write operation.** A query that produced something is knowledge the base does not have yet; if it dies in the transcript, the base learned nothing from being used. Before moving on, decide which of these applies (in this order — the first that fits wins):
   - **The answer was already in one entry.** Nothing to write. Most queries land here, and that is fine.
   - **The answer was wrong or stale in the base.** Fix the entry now — that is a correction, not an addition, and it is the highest-value write there is.
   - **The answer came from combining two or more entries.** That synthesis is new. File it in `analises/` with `derives_from` and links back to each source entry. Next time the question costs one read instead of three plus reasoning.
   - **The base could not answer.** That is a gap, and a gap you just proved matters. Create a stub with `lacuna: true` (and an `open question` entry if it is genuinely undecided) so the next pass knows where to dig.
   - **A named person / team / service / tool carried the answer.** Add the dated, sourced fact to its `entidades/` page, creating the page if it does not exist.

   Keep it cheap: one entry per query at most, `log.md` gets one line, and nothing is written without telling the user what you filed and where. If you are unsure whether an answer is worth keeping, ask — do not inflate the base to look productive. A base that grows on every question is as broken as one that never grows.

This order — index → hot entries → one cold entry → attachment → code — is what replaces RAG with minimal token spend. To quantify it on a given base, run `python <skill>/assets/tokens-kb.py <path-to-base>`: it compares *dump* (index + every entry) against *index-first* (index + hot + one cold entry) and reports the token savings (typically 60–85%, growing with base size).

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

## Maintenance

- Update the `README.md` index when creating, renaming, or removing entries.
- Do not overwrite old decisions without keeping minimal history; mark them as `superseded` and point to the successor.
- Merge duplicates that cover the same topic and reach the same conclusion.
- Move to `_archive/` what has become obsolete rather than deleting it, when there is historical value.
- Promote open questions to decisions or procedures when resolved.
- When done, check `git status` of the base and suggest a commit with a clear message.

## Versioning (own Git repo)

A base can be its own Git repository — recommended for anything worth keeping, sharing, or rolling back. When the user asks to set one up:

- `git init` at the base root and add a `.gitignore` (template: `references/kb.gitignore`).
- **Version the source, not the build.** Commit `*.md`, `.kb.yml`, `README.md`, `raw/`, `log.md`, and `llms.txt` (small, and useful as the committed LLM index). Ignore the generated wiki folder (`wiki/` by default; `docs/` if you set `wiki_dir: docs`) — it is fully regenerated by `build-wiki.py`, and its `search-index.js` churns on every build.
- **Publishing the wiki to GitHub Pages?** The build writes to `wiki/` by default; Pages serves a branch's root or `/docs` natively. So to publish via Pages, set `wiki_dir: docs` in `.kb.yml`, commit the folder (remove it from `.gitignore`), and point Settings → Pages → *Deploy from a branch* → folder `/docs`. Alternatively keep `wiki/` and deploy it via GitHub Actions. Pick one path, not both.
- **Already committed `docs/` before adding `.gitignore`?** `.gitignore` only affects *untracked* files — untrack it once with `git rm -r --cached wiki/` (or `docs/`; keeps the files on disk), then commit.
- **Commit conventions** (Conventional Commits, scope `kb`):
  - `docs(kb): add <entry title>` — new entry
  - `docs(kb): update <entry title>` — edit
  - `docs(kb): ingest <source>` — captured from `raw/`
  - `chore(kb): lint pass YYYY-MM-DD` — maintenance / linting
  - `chore(kb): rebuild wiki` — only when the wiki folder is committed
- `log.md` records *what/why* (operations); Git records the *diff*. They complement each other.
- **Secrets & binaries:** `raw/` may hold pasted material — never commit credentials; keep large binaries out (or use Git LFS).

## Normalizing frontmatter (bulk)

When a base accumulates free-form docs without frontmatter (the wiki is frontmatter-driven), normalize them in one pass instead of relying on build-time fallbacks:

`python <skill>/assets/frontmatter-kb.py <path-to-base>` runs a **dry-run** (lists what it would change); add `--write` to apply.

- **Fill-only**: never overwrites an existing value — only adds the missing keys (`id`, `title`, `type`, `collection`, `status`, `updated`, `tags`, `temperatura`). Safe to re-run; idempotent.
- No frontmatter at all → creates the block at the top, leaving the H1/body untouched. Partial frontmatter → inserts the missing keys before the closing `---`.
- `updated` is taken from a date in the body (`atualizado em DD/MM/YYYY` or an ISO date) when present, else the file's mtime. `title` from the first H1, else the filename.
- Skips `README.md` (the index) and the excluded files/dirs. Review the diff and commit (`chore(kb): normalize frontmatter`); since it edits source `.md`, keep it under Git.

## Periodic linting

Start with the automated linter: `python <skill>/assets/lint-kb.py <path-to-base>` — it flags broken internal `.md` links and hot overflow (`> max_quentes`) as **errors** (exit 1), plus orphans, stale `to validate`, low confidence, gaps, duplicate titles, and missing frontmatter as **warnings**. The index (`README.md`) is exempt. Then review by hand:

1. **Stale status**: `to validate` entries that can now be approved or discarded; `superseded` decisions still marked as `approved`.
2. **Resolved questions**: open questions implicitly answered by more recent entries — promote to decision or procedure.
3. **Wrong temperature**: frequently consulted entries that should be `hot`; `hot` entries rarely accessed that can go `cold`.
4. **Gaps & confidence**: topics referenced across entries but with no dedicated entry — create a stub marked `lacuna: true`; revisit existing `lacuna` stubs that can now be filled in. Entries with `confidence: low` — gather sources to raise confidence, or flag for review.
5. **Duplicates**: entries covering the same topic with the same conclusion — merge them.
6. Update the `README.md` index after linting.
7. Check `git status` and commit: `chore(kb): linting pass YYYY-MM-DD`.

## Curador — semantic curation & the persistence contract

**Curador** is Intellecta's active curation function. It has two halves:
- **Tidy-up** (below): keep what's *already* in the base clean — find duplicates, drift, missed links, and reorganize them conversationally.
- **Persistence contract** (`curador-kb.py`, at the end of this section): make the project *feed* the base — so durable knowledge always lands in Intellecta instead of only in the agent's native memory.

A librarian both organizes the shelves and makes sure papers get filed. Curador does both.

### Tidy-up (conversational)

Instead of a script silently shuffling files, the agent reads a cheap semantic dossier, judges it, and **talks to the user** before touching anything. Trigger it when the user says *"curador"*, *"arrume/organize a base"*, *"semantic tidy-up"*, or asks to clean up structure, duplicates, or links. It is the same script-skeleton / agent-meaning split as adoption: the script proposes lexical candidates; **you** supply the semantic judgment and the conversation.

**1. Build the dossier (deterministic, read-only).**

```
python <skill>/assets/intellecta-kb.py <base>            # Markdown dossier
python <skill>/assets/intellecta-kb.py <base> --json     # same, machine-readable
# tune: --dup 0.5 (merge threshold) --link 0.2 (link threshold) --margin 0.08 --top 3 --contra 0.28
```

It computes TF-IDF cosine similarity across entries (no embeddings, no network, stdlib only) and emits a **shortlist of candidates** in seven buckets: near-duplicates (merge?), mislocated entries (move to a closer collection?), suggested links (semantically close but unlinked), temperature shifts (by inbound-link centrality, respecting `max_quentes`), **lifecycle/status drift** (promote a cited, robust `rascunho` to `consolidado`? resolve a stale `a validar`?), **contradictions** (see below), and index drift (entries missing from the README) — plus a compact **semantic map** (one line per entry: path · title · status · summary, grouped by collection). These are *candidates, not orders* — a lexical pre-filter so you only read what matters instead of scanning the whole base.

**Contradictions — the bucket that quotes both sides.** Two entries can be individually well-formed and jointly wrong; that is the most dangerous defect a base can carry, because both read as true. The dossier flags topically-close pairs on three cheap lexical signals and **always prints the two conflicting excerpts** so you judge from the text, never from the score:

- *valor divergente* — the same salient term appears with disjoint numbers/versions on each side (`TTL de 300 segundos` vs `TTL de 900 segundos`). Dates are ignored, since every entry has one.
- *polaridade oposta* — one side negates what the other asserts about the same term (`nao faz retry` vs `faz retry automatico`).
- *decisoes vivas concorrentes* — two live decision entries on the same topic with neither marked `superseded`; usually one silently revoked the other.

Read both excerpts before acting. A flagged pair may be a real contradiction (fix or supersede one side), the same claim in **different contexts** (make the scope explicit in both, and link them), or a decision that genuinely replaced the other (mark it `superseded` pointing to the survivor). Resolve it like any other candidate: propose, confirm, apply.

**No second model — you are the embedding engine.** Do **not** reach for Ollama, sentence-transformers, or any external embedding service. The skill already runs inside a strong semantic model: *you*. TF-IDF is just the cheap lexical shortlist; the real semantic judgment is yours. The only thing embeddings buy in a RAG pipeline — finding what's similar without reading everything — is already solved here by index-first: the semantic map is small enough to scan whole, so you get full semantic coverage at the cost of titles+summaries, with zero dependency.

**2. Judge — read only the flagged entries.** This is index-first applied to maintenance: open the entries each candidate names and confirm with real semantic judgment. A 0.9 cosine pair may be a genuine duplicate to merge, or two deliberately distinct entries that share vocabulary — only reading them tells you. Discard false positives silently; keep the ones that hold up.

**2b. Semantic sweep — catch what lexical missed.** TF-IDF has one blind spot: a true duplicate (or sibling) written with *different vocabulary* never makes the shortlist, so it never surfaces. Close it with your own semantics: read the **semantic map** (cheap — titles + summaries of the whole base) and flag groupings the lexical pass couldn't — e.g. "registro de CCB" and "averbação do título" are the same topic with no shared tokens. Add those to the plan as if they were dossier candidates, then open only their bodies to confirm. This is the step where the agent *is* the embedding model.

**3. Converse — propose, don't impose.** Present the surviving plan grouped by action (merges, moves, links, temperature, index), ordered by impact, each item one line with its two paths. Get the user's go-ahead per batch before editing. Never merge or move without confirmation; when in doubt, ask rather than guess. The base is the user's — Curador advises, the user decides.

**4. Apply safely (only the approved batches).**
- **Merge**: fold the weaker entry into the stronger, keep minimal history (mark the absorbed one `superseded` pointing to the survivor, or move it to `_archive/` if it has historical value — never silently delete).
- **Move**: relocate the file to the closer collection and **fix every inbound `.md` link** so nothing breaks (`lint-kb.py` is the safety net — it flags broken links as errors).
- **Link**: add the `[[wikilink]]`/relative link on both ends so backlinks form.
- **Temperature**: change `temperatura` in frontmatter; never exceed `max_quentes`.
- **Status (lifecycle)**: on confirmation, bump `status` in frontmatter (e.g. `rascunho`→`consolidado`) or resolve a stale `a validar`. Status is judgment — never auto-promote without the user; the dossier only *proposes*.
- **Contradiction**: fix the wrong side, or scope both sides explicitly and link them, or mark the superseded decision and point it at the survivor. Never silently drop one of the two.
- **Index**: add the drifted entries to the README map.

**5. Close the loop.** Append one line to `log.md` (date · `curador` · what changed · which entries), regenerate the wiki if `html_artifacts: true`, run `lint-kb.py` to prove nothing broke, then `git status` and suggest a commit (`chore(kb): curador pass YYYY-MM-DD`).

Tidy-up complements **Periodic linting**: the linter finds mechanical defects (broken links, hot overflow, stale status); Curador finds *semantic* ones (duplication, drift, missed connections, contradictions) and resolves them with you in the loop.

### Persistence contract (make the project feed the base)

A base only helps if knowledge actually lands in it. Native memory can't guarantee that — it's point-in-time, personal, and may not be recalled. A rule like *"always record in the base"* needs to live where the agent loads it **every session**. Curador plants it at two levels:

```
python <skill>/assets/curador-kb.py <project>            # dry-run (shows the plan)
python <skill>/assets/curador-kb.py <project> --write    # apply
# options: --base <rel> (base path) · --lang pt-BR|en-US · --no-hook (skip the hook)
```

1. **Contract** — an idempotent block (between `<!-- intellecta:curador:start/end -->` markers) appended to the project's `CLAUDE.md` **and** `AGENTS.md` (Codex/Cursor): record durable knowledge in the base (not only native memory), consult the index before answering (index-first), and route personal/ephemeral hints to native memory. Additive — never overwrites existing content; re-running doesn't duplicate.
2. **Hook** — a `SessionStart` entry merged into the project's `.claude/settings.json` that runs `curador-kb.py <base> --remind`, injecting a one-line reminder at the start of every session. This is the *deterministic* reinforcement: it fires whether or not the model decides `CLAUDE.md` is relevant. Safe-merges into existing settings; skips (never clobbers) an invalid `settings.json`.

**Multiple bases in one project?** Curador discovers *every* `.kb.yml` under the project on its own, reads each one's `role` (personal/official) and the `routing` rule, and writes a single contract that lists the bases and says which to use — no extra config, it just reads the labels already there. (See **Multiple bases and routing** above for the roles/routing model.) The reminder and hook cover all of them.

Run it right after **adoption** (`init-kb.py`), so the same gesture that creates the base also installs the discipline that keeps it fed. The split of roles — **native memory** for personal/ephemeral pointers, **Intellecta base** for the project's structured, versioned, shareable knowledge — is the routing rule the contract encodes.

## Entry quality checklist

- **Atomic**: one specific topic.
- **Reusable**: helps future questions, not just the current session.
- **Traceable**: points to origin/context.
- **Updatable**: makes clear what changed and when.
- **Actionable**: shows implications, decisions, or next steps when they exist.

## Templates

Read `references/models.md` for the formats of `.kb.yml`, index (README), knowledge entry, decision, source, open question, and next action.
