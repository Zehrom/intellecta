---
name: intellecta
description: Creates, adopts, queries, and maintains local Markdown-first knowledge bases, configurable per project via .kb.yml. Replaces RAG locally by reading the index and opening only the relevant entry, minimizing tokens. Use when the user asks for a knowledge base, KB, wiki, living documentation, to record/query project knowledge, consolidate sources, decisions, learnings, open questions, procedures, or organize acquired knowledge into searchable Markdown files. Also runs Curador — Intellecta's curation — for conversational semantic tidy-up (finds duplicates, mislocated entries, missing links, and index drift, reorganizing the base with you in the loop) and the persistence contract that wires a project's CLAUDE.md/AGENTS.md and a SessionStart hook so durable knowledge always lands in the base instead of only in native memory.
---

# Intellecta — Local Knowledge-Base Curator

> **Intellecta** is the product/brand and the skill `name` (invoked as `/intellecta`); **LLM-wiki** is the method — a category (a Markdown wiki an agent builds and maintains over immutable sources), not a borrowed proper noun; see *Prior art* in the README; the *knowledge base* / `.kb.yml` / wiki is the substrate Intellecta curates. Auto-discovery is driven by the skill's **description** (knowledge base, KB, wiki, …), so the brand-named command `/intellecta` keeps intent-based triggering while making Intellecta the identity.

## Purpose

Turn acquired knowledge into structured, traceable, locally searchable Markdown files — without a RAG service. The base is the source of truth; the agent reads a lightweight index and opens only the relevant entry, minimizing reads and token spend.

This skill is **generic and configurable**: it does not impose a single structure. Each base defines its own conventions once in `.kb.yml`, and the skill respects them from that point on.

## Core principle: the base is in charge

Before applying any convention from this document, **find and read the `.kb.yml` at the root of the base**. Whatever is there overrides the defaults here. The defaults below only apply when a new base is being created and the user has not specified anything.

## Reference map — read on demand

This file carries the trigger, the conventions, and the two flows you run constantly:
**capture** and **query**. Everything else lives beside it and is read *only when the task
calls for it* — open the file, then act. Paths are relative to the skill folder.

| Read this | When |
| --- | --- |
| `references/adoption.md` | Creating a new base or adopting an existing project; full `.kb.yml` format and key aliases |
| `references/python.md` | Before the first script of a session, or a script/hook fails for lack of Python — detect, offer install, never silently |
| `references/collections.md` | Working with `lexico/`, `entidades/`, `analises/` or `overview.md` |
| `references/ingest.md` | Material arriving from outside: a document, transcript, paper, exported page |
| `references/eval.md` | Measuring whether the index actually routes — accuracy x token cost |
| `references/curador.md` | The user says *curador* / asks to tidy, reorganize or de-duplicate the base; contradictions; installing the persistence contract |
| `references/artifacts.md` | Generating the HTML wiki, `llms.txt` or the embedding export; serving the base over MCP |
| `references/mundo.md` | The base should live in Google Drive, be mirrored with it, or move between project and Drive; `.kb.yml` says `mundo: drive`/`ponte` |
| `references/maintenance.md` | Linting, bulk frontmatter normalization, archiving, putting the base under Git |
| `references/models.md` | Templates for every entry type |

**Read the file before running its commands.** These procedures have order, flags and
safety rules that do not survive being recalled from memory — a half-remembered `--write`
is how a base gets damaged.

## Detection and configuration (always first)

0. **Always ask the language first — `pt-BR` or `en-US`** — whenever creating or adopting a base, before writing anything. Ask it as the opening question (e.g. *"Idioma da base: pt-BR ou en-US?"*). Skip only when a `.kb.yml` already defines `language`/`idioma` (then honor it silently) or the user already stated the language in this request. The chosen value flows into `.kb.yml` and into every script via `--lang`.
1. Identify the target base folder. Look in order for: `.kb.yml` at the root of a knowledge folder in the project; folders named `BaseDeConhecimento/`, `knowledge/`, `kb/`, `docs-md/`; or whatever the user points to.
2. **If `.kb.yml` exists**: read it and follow its conventions (name, language, structure, index, role, routing). If it says `mundo: drive`, the folder is only a pointer — the entries live at `mundo-kb.py <folder> --where`; read and write there (see *Where the base lives*). Do not reorganize the base to a different pattern unless explicitly asked.
3. **If it does NOT exist** but a base is already in place (e.g. a `knowledge/` folder with a README): treat it as an existing base, infer conventions from what is already there, and offer to write a `.kb.yml` to lock them in.
4. **If creating a new base or adopting a project**: decide **name**, **language** (step 0), **index** (default `README.md`), **structure** (`numbered-thematic` | `thematic` | `flat`), **role** (`single` | `official` | `personal`) and optional **routing** — then go to **`references/adoption.md`** for the presets, the scaffold/enrich split, and the full `.kb.yml` format (keys are accepted in English *or* Portuguese).

## Structure (defaults, overridden by .kb.yml)

For `structure: numbered-thematic` (recommended default, mirrors a mature project):

- `README.md` — index: the **map** (overview, theme map, recent items, open questions). It **routes, it does not explain** — one row per collection, one clause, no link lists. It is the only file paid in every session, so it has a budget: `lint-kb.py` warns above 6 KB and fails above 12 KB.
- `overview.md` (optional) — the **synthesis**, hot by default. The index says what exists; the overview says what the base currently believes.
- `01-...md`, `02-...md` — numbered fundamentals, read in order.
- Thematic subfolders (`flows/`, `architecture/`, `<domain>/`, ...) — each with its own `README.md` index when it grows (**4+ entries**, linted). A missing one is what makes the root index grow to compensate.
- `lexico/` (optional) — controlled vocabulary: one entry per term that needs **decoding** (acronyms, nicknames, ambiguous or wrong terms). `type: termo`. The build emits a **Léxico** section at the top of `llms.txt`, so terms are decoded before answering.
- `entidades/` (optional) — one page per person / team / organization / service / tool, accumulating **dated, sourced facts**. `type: entidade`.
- `analises/` (optional) — **second-order** entries: conclusions derived from entries that already exist. `type: analise`.
- `_archive/` — archived documents (outdated or redundant), kept for history only.

Field conventions and the rules that keep those four honest: **`references/collections.md`**.

For `structure: flat`: a few `.md` files per topic + one `README.md` index. Use in small bases.

Markdown is the source of truth. HTML, SVG, PDF, SQL, and JSON may coexist as attachments, but they do not replace the Markdown entry that explains them.

## Multiple bases and routing

A project may intentionally have more than one base (e.g. a personal/strategic one and an official/shared one). In that case:

- Each base has its own `.kb.yml` with a distinct `role`.
- Do not force a merge. Keeping them separate may be intentional.
- Use `routing` to promote mature content from one base to another, recording the consolidated version at the destination.
- When writing new knowledge, choose the base by role: reasoning / strategy / ideas in progress go in the personal base; consolidated, shareable reference goes in the official base.

## Where the base lives — `mundo`

`mundo` in `.kb.yml` says where the source of truth is: `local` (default), `drive` (a
Google Drive folder; the project keeps only `.kb.yml` as a pointer that every script
follows) or `ponte` (a copy on each side, three-way synced, conflicts never overwritten).
`assets/mundo-kb.py --to` moves a base between any two, both ways. Drive is a synced
folder, not an API. **Read `references/mundo.md`** before moving a base or syncing.

## Sources (`raw/`) and operations log (`log.md`)

Optional but recommended for traceability (part of the LLM-wiki method):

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
- `guia: true` + `temperatura: quente` — an **index entry**: exists to say where things live, so it is worth loading every session (cap ~5/base). Hot is a *function*, not popularity.
- `confidence: low` / `lacuna: true` — quality signals that drive the linter and show in the wiki + `llms.txt`.
- `favorite`, `tags`, `owner` — when useful for the wiki.

Mark uncertainties as `to validate` and point to the origin. Write a **decision** entry when a real choice is made, and an **open question** entry when a doubt is worth tracking.

### Ingest — when the input is a source, not a note

The fast path above is for a thought you already have. When the input arrives from
**outside** — a pasted document, a transcript, an exported page, a paper, a long code
excerpt — it is deliberately *not* frictionless: park the source unaltered in `raw/`,
agree the takeaways with the user **before** writing, write the entry citing its source,
and then **propagate to every neighbour the source touches** (concepts it confirms or
contradicts, the `entidades/` pages it names, links on both ends, a `lacuna: true` stub
for what it revealed as missing). A source that lands without disturbing anything around
it almost certainly was not read properly.

**Read `references/ingest.md`** for the five steps and what each one must not skip.

## Query flow (replacing RAG, saving tokens)

Entries have two temperature levels:
- **Hot** (`guia: true` + `temperatura: quente`): loaded into context every session. Reserved for **index entries** — the synthesis (`overview.md`, hot by contract), branch maps, a component's front door. What makes an entry hot is its *function* as a starting point, never how often it is cited: a hub is what everyone departs from, so almost nobody links *to* it, while the dense content it indexes collects the links. Recommended limit: 5 per base — a consequence of how few hubs a base really has, not an arbitrary cap.
- **Cold** (default): loaded on demand, when the index points to them. All content is cold, however central.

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

**Is it actually working?** `tokens-kb.py` proves the saving but assumes the right entry was found. To test the assumption — does the index carry enough signal to reach the right entry? — run the routing harness: **`references/eval.md`**. Every miss it reports is an index defect, and goes straight into the next Curador pass.

This order — index → hot entries → one cold entry → attachment → code — is what replaces RAG with minimal token spend. To quantify it on a given base, run `python <skill>/assets/tokens-kb.py <path-to-base>`: it compares *dump* (index + every entry) against *index-first* (index + hot + one cold entry) and reports the token savings (typically 60–85%, growing with base size).

## Curador — semantic curation & the persistence contract

**Curador** is Intellecta's active curation, and it has two halves. **Tidy-up** keeps what
is already in the base clean: a cheap TF-IDF dossier (`assets/intellecta-kb.py`) proposes
merges, moves, links, temperature and status changes, and **contradictions with both
conflicting excerpts quoted** — you supply the semantic judgment, the user confirms per
batch, nothing moves silently. **The persistence contract** (`assets/curador-kb.py`) makes
the project *feed* the base: an idempotent block in `CLAUDE.md`/`AGENTS.md` plus a
`SessionStart` hook, so durable knowledge lands in the base instead of only in native
memory. A librarian both organizes the shelves and makes sure papers get filed.

Trigger it when the user says *curador*, *arrume/organize a base*, *semantic tidy-up*, or
asks to clean up structure, duplicates, contradictions or links — and run it right after
adoption, so the gesture that creates the base installs the discipline that keeps it fed.

**Read `references/curador.md` before running either script.** It carries the dossier
flags, the seven candidate buckets, the semantic-sweep step, the confirm-then-apply
protocol, and the multi-base rules.

## Artifacts and MCP

A base optionally generates a static HTML wiki (`html_artifacts: true` in `.kb.yml`),
`llms.txt` at the base root (the machine index, read today by coding agents), and
`rag-index.jsonl` (one flat-text line per entry, for any embedding pipeline). The same base
can also be served to any MCP client — Cursor, Windsurf, Claude Desktop — by
`assets/mcp-kb.py`, a stdio server in pure stdlib. The generated folder is a **derived
artifact**: never edit it by hand; edit the `.md` and regenerate. Regenerate whenever any
`.md` in the base changes.

**Read `references/artifacts.md`** for the build commands, the watch mode, what the wiki
ships, and the MCP tool list and registration.

## Maintenance

Keep the index current when entries are created, renamed or removed; never overwrite an old
decision without keeping minimal history (mark it `superseded`, point to the successor);
merge duplicates; move the obsolete to `_archive/` rather than deleting; promote open
questions once resolved. Start any maintenance pass with the automated linter
(`assets/lint-kb.py`) — broken internal links and hot overflow are errors, everything else
is a warning to judge. When done, check `git status` of the base and suggest a commit.

**Read `references/maintenance.md`** for the linting checklist, the bulk frontmatter
normalizer, and running the base as its own Git repository (what to version, what to
ignore, commit conventions, GitHub Pages).

## Entry quality checklist

- **Atomic**: one specific topic.
- **Reusable**: helps future questions, not just the current session.
- **Traceable**: points to origin/context.
- **Updatable**: makes clear what changed and when.
- **Actionable**: shows implications, decisions, or next steps when they exist.

## Templates

`references/models.md` — formats for `.kb.yml`, the index (README), a knowledge entry, a
decision, a source, an entity, an analysis, an overview, an open question, a next action,
and the operations log.
