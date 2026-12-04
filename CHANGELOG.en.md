# Changelog

All notable changes to this skill are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versioning follows [SemVer](https://semver.org/). The current version
lives in [`VERSION`](VERSION) (single source of truth); the build stamps it in the
wiki footer, in the `llms.txt` header, and in every `rag-index.jsonl` record. When
bumping `VERSION`, move whatever is in _Unreleased_ into the new dated section and set
`version` in `.claude-plugin/plugin.json` to match (CI checks both are equal).

## [Unreleased]

## [0.12.0] — 2026-12-04

### Added

- **Package for the OpenAI plugin directory (ChatGPT + Codex).**
  `scripts/build-openai-package.py` builds `dist/intellecta-openai-<version>.zip` from
  `packaging/openai/plugin.json` (portable format, with `extensions.com.openai.interface`). The
  ZIP carries the whole skill under `skills/intellecta/`, since `${CLAUDE_PLUGIN_ROOT}` does not
  exist there, and ships without hooks, which the public directory rejects: Curador keeps
  working through the contract in `AGENTS.md`. With `--check` it only validates (version, field
  limits, icon, files cited in `SKILL.md`, no hooks) and runs in CI. New square icon at
  `media/icon.svg`.

### Fixed

- `agents/openai.yaml` still called the skill "Knowledge"; it is now Intellecta, in English.
- The `skills/intellecta/SKILL.md` entry point says where the root is when the agent does not
  expand `${CLAUDE_PLUGIN_ROOT}` (`../../SKILL.md`).

## [0.11.3] — 2026-12-04

### Fixed

- **README checked against the code, in all 3 languages.** The example `status` values
  (`aprovado`, which no script knows) are now the ones the code uses: `rascunho`,
  `consolidado`, `a validar`, `obsoleto`, `superseded` (in `models.md` too). Commands use
  `<skill>/assets/...`, with a note on where that folder is for each install (clone, plugin,
  `npx skills`). The Curador section covers the bridge's session-end hook and plugin mode. The
  linter list gained the missing errors and warnings. The repo layout gained `VERSION`, the
  changelogs, `NOTICE`, `tests/`, CI and the checks. The comparison no longer claims only
  Intellecta uses hooks: claude-mem is in, and the Talamus link, which led to a list, gave way
  to mnemonic. The manual Codex install points to `~/.agents/skills`. In pt-BR, the `eval.md`
  line and the comparison link are back. `curador.md` said seven buckets and listed eight.

## [0.11.2] — 2026-12-04

### Fixed

- **The `SKILL.md` frontmatter was not valid YAML.** The `description` carried an unquoted
  `Intellecta's curation: conversational`; `: ` inside a plain scalar is a YAML error, and
  Claude Code dropped the whole frontmatter (*Failed to parse YAML frontmatter*). Installed
  as a plugin, that hid the skill from the agent's list. The text is now
  `Intellecta's curation — for conversational`, and `check-plugin-manifest.py` rejects `: `
  or ` #` in an unquoted scalar in both `SKILL.md` frontmatters.

## [0.11.1] — 2026-12-04

### Fixed

- **The plugin's skill was named after the cache folder.** Installed from the marketplace,
  it showed up as `intellecta:0-11-0`: a Claude Code plugin names a skill after its folder,
  not after the frontmatter `name`. New entry point `skills/intellecta/SKILL.md`, pointing to
  the root `SKILL.md` through `${CLAUDE_PLUGIN_ROOT}`; it is now `intellecta:intellecta`.
  `check-plugin-manifest.py` requires the entry to exist and to repeat the root's `name` and
  `description`.

## [0.11.0] — 2026-12-04

### Added

- **Claude Code plugin with its own marketplace.** Install with `/plugin marketplace add
  Zehrom/intellecta` and `/plugin install intellecta@zehrom`, no clone or junction. The repo
  is still the skill (the root `SKILL.md` loads as the plugin's skill) and is also found by
  `npx skills add Zehrom/intellecta`. The plugin ships Curador's hooks in
  `hooks/hooks.json`, with `--remind --if-contract`: they run in every project and exit at
  once where `CLAUDE.md`/`AGENTS.md` lacks the contract. New
  `scripts/check-plugin-manifest.py`, in CI, requires the plugin version to match `VERSION`,
  the marketplace, the name in `SKILL.md` and the scripts the hooks cite.

### Changed

- **Curador knows when it runs from a plugin.** `--remind`/`--sync` run without the
  project path (they use `CLAUDE_PROJECT_DIR` or the current folder), `--if-contract` exits
  without walking the tree when the project has no contract and, running from the plugin
  cache, Curador writes no hook to `.claude/settings.json` (the cache path changes with
  every version).

## [0.10.0] — 2026-12-04

### Added

- **Python: check, offer, never install silently.** New `references/python.md`, read
  before the first script of a session: detects Python 3.10+ (including the fake Microsoft
  Store `python`, which exits 9009), uses `py -3`/`python3` when only those exist, offers the
  install command per OS (`winget ... --scope user`, no admin) and runs it only on the
  user's yes; without Python, carries on agent-only.

- **Where the base lives: local, Google Drive, or bridge.** New `mundo` key in
  `.kb.yml` (`local` | `drive` | `ponte`, aliases `world`/`bridge`) and new
  `assets/mundo-kb.py`. In `drive`, the base lives in a Google Drive folder and the
  project keeps only `.kb.yml` as a pointer — lint, build, tokens, eval, frontmatter, the
  Curador dossier and the MCP server follow it; the wiki is built into the pointer, never
  into Drive. In `ponte`, one copy on each side, reconciled by a three-way sync against
  the last run's state: a conflict never overwrites, `log.md` is merged by line, a
  deletion goes to `.kb-ponte/lixeira/`, an empty side (Drive not mounted) or a mass
  deletion aborts. `--to` moves between any two worlds, both ways, and connects a fresh
  project to a base already in Drive. Drive is treated as a folder, not an API (no OAuth,
  still stdlib only); `drive:` is portable across machines, drive letters, macOS and the
  Drive's language (`My Drive` = `Meu Drive` = `Mi unidad`). The Curador now knows where
  the base lives: the contract says so, the session-start reminder hands over the real
  path and, in a bridge, syncs first — and a new `SessionEnd` hook syncs on exit. The
  linter warns about sync-conflict copies (`x (1).md`). Reference:
  `references/mundo.md`; test: `tests/test-mundo-kb.py`, in CI.

- **`CHANGELOG.en.md` and `CHANGELOG.es.md`**, translations of this file (which stays
  the reference, in pt-BR — unlike the READMEs, where English is the reference). New
  `scripts/check-changelog-sync.py`, the same logic as `check-readme-sync.py` adapted
  to the changelog: compares the heading skeleton across the three files and,
  additionally, requires every version heading (`## [x.y.z] — date`) to be
  **identical** across all three — the number and date are fact, not prose to
  translate. Running in CI.

### Fixed

- **Curador hook no longer fails every session without Python.** The command ends in
  `; exit 0`, valid in Git Bash and PowerShell 5.1; re-running Curador updates the hook.

- **Installation in the README.** The Windows junction created `skills\knowledge`,
  but the skill is named `intellecta`; the pt-BR clone pointed at `seu-usuario`. The
  Python 3.10+ on PATH requirement is now stated, with what the skill loses without it.

- **Curador with a base outside the project** (`--base <absolute path>`) crashed with
  `ValueError` while building the relative path; it now uses the absolute path.

## [0.9.0] — 2026-09-24

### Added

- **Index budget, enforced by the linter.** The base's `README.md` was the only
  file paid on *every* session, and the only one `lint-kb.py` never looked at — it was
  even exempt from the orphan check. Three new checks: **index above the ceiling**
  (warning > 6 KB, error > 12 KB, tunable via `indice_aviso_kb`/`indice_max_kb`),
  **thematic folder with 4+ entries and no `README.md` of its own**
  (`readme_por_pasta_min`), and **index re-listing a link the collection's own README
  already lists**. The three describe the same defect from different angles: the index
  bloats to compensate for collections that never got a front door, and the duplicated
  list at the root is the one that rots. Real case that motivated this: a 30 KB index
  (~8.8k tokens per session) re-listing 13 of the 29 documents in a collection whose own
  README already listed 28 — reduced to 4 KB without losing anything.

- **Spanish README** (`README.es.md`), third translation. `check-readme-sync.py`
  stops being EN↔PT-paired and starts checking N languages against English as the
  reference: a new language enters `LANGS` and is checked the same way; if the
  declared file doesn't exist, the check fails instead of passing silently. It still
  only checks the **section skeleton**, not content — two translations can have the
  same 19 sections and say different things inside them, and that stays the editor's
  responsibility.

- **Pre-commit hook** (`lint-kb.py <base> --install-hook`). Writes a `pre-commit` into
  the base's repository that runs the linter **only** when a base `.md` (or its `.kb.yml`)
  is staged, and **blocks the commit** on error; `--no-verify` remains the escape hatch.
  Exists because a rule nobody calls isn't a rule: a real base carried
  `max_quentes: 5` in its `.kb.yml` for three months while drifting to **34 hot entries
  and a 30 KB index** — the configuration was correct the whole time, what was missing
  was someone running it. It's the deterministic half, the same role the `SessionStart`
  hook plays in Curador. Respects `core.hooksPath` (versioned hook) and never overwrites
  an existing `pre-commit` without first copying it to `pre-commit.pre-intellecta`.

### Fixed

- **A link into a git submodule turns into a warning, not an error.** The linter checked
  whether the target existed on disk; when the target lives inside a submodule, that
  depends on which branch the submodule happens to be checked out at, so the same link
  passes or fails without anything in the base having changed. Real case: three docs in
  a project's knowledge base point to `frontend/e2e/README.md`, which exists on
  `feat/e2e-tests`; with the frontend on `fix/login`, the hook
  blocked a commit that had nothing to do with it. Submodule paths now come from
  `.gitmodules` (versioned, independent of the checkout), and a link that falls inside
  one turns into a **WARNING** naming the submodule; a genuinely broken link is still an
  **ERROR**.

- **Duplicate title stops inflating the index.** Every `README.md` without a `title` in
  its frontmatter is called "readme"; in a base with many collections this turned into a
  single warning listing dozens of files, and the noise grew right alongside the good
  practice of giving every folder its own `README.md`.

## [0.8.0] — 2026-09-12

### Added

- **`medicao` (measurement) kind** (`type: medicao`, enforced by `lint-kb.py`). A claim
  about the world **outside the repo** — an enumerated inventory of an API, a benchmark,
  a dataset slice, a graph built over a corpus. Sits between `raw/` and an entry:
  immutable once taken, like `raw/`, but **produced by you**, so it carries a recipe and
  ages. Requires `medido_em` (measured-at) and `receita` (recipe) (ERROR) and recommends
  `estado_observado` (observed state) (WARNING). Not a collection — it lives wherever the
  subject lives and declares itself in the frontmatter.

  Deliberately does **not** apply to a claim about this repo's own code: there, git
  already knows when behavior changed, and a hand-written timestamp is a field that's
  cheap to get stale and expensive to earn. Metadata only where no automatic source
  exists.

- **Edge contract for third-party vocabulary** (`references/graphify.md`). A graph from
  **graphify** is input to Curador — an instrument, never the source of truth nor a
  retrieval path. The document fixes the translation table by `confidence`
  (`EXTRACTED` becomes a fact candidate, `INFERRED` becomes a question in
  `questoes-abertas/`, `AMBIGUOUS` is dropped), joins by the entity's `id`, and the hard
  rule: **an upstream value never writes to one of our fields**. It also records why a
  typed relation and a hyperedge do **not** need new syntax — the former is a frontmatter
  field (like `derives_from`), the latter is an entry.
- **Graph ingestion as the dossier's eighth dimension** (`intellecta-kb.py`). When the
  base declares the `graphify` block, the dossier reads `graph.json` as **input** and
  translates at the edge: a census of entities the base cites all the time and never
  declared (joined by `id`), sources the graph saw that no longer exist, `INFERRED`
  edges turned into questions, `AMBIGUOUS` ones counted and discarded. No list truncates
  silently — the total always appears next to what was shown. A base without the block
  gains no new lines.
- **Census triage: the number and the procedure.** The census now sorts by **distinct
  files** citing the node — degree alone is misleading, since being cited 5x within the
  same file never became a subject of the base — and explicitly separates whoever
  appears in a single file (a mention, not an entity). The corresponding judgment call
  becomes a procedure in `references/curador.md`: the three questions to ask before
  declaring, the page as harvest rather than composition, small batches with
  re-measurement, and the ban on mass-generating stubs.

- **`graphify` block in `.kb.yml`** (`references/models.md`): `out` and `spec`. `spec`
  pins which version of the extractor the edge table was written against — without it, an
  upstream enum change becomes silent data loss, with no error.

### Fixed

- **`lint-kb.py` stops hiding the vocabulary collision.** `AMBIGUOUS` from graphify
  (confidence from whoever extracted it) fell into the same generic message as
  `ambiguo` from the lexicon (a declared property of the term). The extractor's
  confidence values now have their own error, saying what they are and pointing to
  translating at the edge.

## [0.7.0] — 2026-09-11

### Changed

- **Hot becomes a function, not popularity.** `intellecta-kb.py`'s temperature dimension
  proposed "hot" by inbound link count, which assumes importance = being cited. In a base
  with **index entries** — the page that exists to say where everything lives — the
  metric inverts: the index is a starting point, so almost nobody points to it, and it's
  exactly the thing most worth loading every session. Measured on a 68-entry base:
  `mesa-varias-vozes` (19 inbound links), `discord-primeiro-livekit-depois` (16) and
  `spike-tts-cascata` (13) were proposed for promotion — all three are content;
  `adaptador-discord` (3), `mapa-de-ramos` (5) and `overview.md` (0) were proposed for
  cooling — all three are guides. The opposite of correct, with the number apparently on
  its side.
- **New field `guia: true`** (alias `hub`): declares an index entry. Orthogonal to
  `type` — `adaptador-discord` is both `type: componente` and a guide, and cramming both
  into the same field would force picking one. Optional like `lacuna` and `confidence`;
  `frontmatter-kb.py` does **not** write it on every entry. `overview.md` is an implicit
  guide, by the skill's contract.
- **Declaration, never inference.** The heuristic of a high outbound÷inbound ratio was
  dropped: it's circular (it uses the same count that produced the defect) and a new,
  well-linked entry has exactly the same shape as a hub.
- **No configuration key.** A `criterio_quente: funcao | centralidade` key in `.kb.yml`
  was considered and dropped: it would duplicate the skill's semantics across the
  documentation and the linter for a gain the declaration already gives — a pure
  reference base declares no guide at all, and the dimension simply stops proposing
  promotions.
- **Centrality demoted to an observation, on the right axis.** New *Undeclared guides*
  group in the dossier, which looks at **outbound** links instead. [Kleinberg
  (HITS, 1999)](https://en.wikipedia.org/wiki/HITS_algorithm) separates the two roles:
  *authority* is the page many point to — content; *hub* is the one that points to
  many — the list of resources that guides toward the authorities. Looking for a hub by
  in-degree is asking the authorities whether they're hubs. The signal is pointing to
  more people than point back at you. An observation, not a recommendation: it could be
  a map nobody has marked yet, or just a well-connected entry.
- **`max_quentes` changes target.** The overflow error stays as a guardrail, but the
  limit of 5 stops being arbitrary: a base naturally has few front doors. The dossier now
  warns when there are more declared guides than the limit — either the base has too many
  branches, or `guia: true` turned into an importance label.

### Added

- **Exemption for the deliberately cold guide.** A dormant branch's guide is a
  legitimate front door nobody walks through today. Without an exemption, the dossier
  proposed heating it up *every single pass, forever* — a recommendation that can't be
  closed out becomes noise, and noise trains people to ignore the whole dossier (the same
  pathology as the original bug, in different clothes). The exemption is an inactive
  `status` (`obsoleto`, `arquivado`, `superseded`), not a hand-written
  `temperatura: fria`: `frontmatter-kb.py` has `temperatura` in `FIELD_ORDER` and fills
  in `fria` on every entry, so that value doesn't distinguish a human decision from
  automatic fill-in.
- **Linter warning: inactive guide still hot.** The symmetric defect — the branch went
  dormant and the per-session cost stayed.
- **Linter warning: hot without `guia: true`.** The real defect isn't the count of hot
  entries, it's content loaded on every session without being a front door to anything —
  and until now nothing warned about it.
- Guides become **exempt from the orphan check**, as the index already was: a starting
  point nobody cites is behaving correctly.

### Fixed

- **The special case `is_fixed_place` becomes a general criterion.** It merged two
  distinct things: *living at the root by contract* (only `overview.md`) and *being a
  hub* (guides in general). Now they're `is_root_by_contract` (exempt from
  misplacement) and `is_guia` (governs temperature) — a component's guide lives inside
  the component's folder and stays subject to the misplacement check, as it should.

## [0.6.2] — 2026-09-11

### Fixed

- **A syntax example in backticks was becoming a link.** With wikilinks starting to
  count (0.6.1), an entry that *documents* the syntax — writing `` `[[target]]` `` or
  `` `[text](x.md)` `` as an example, or showing a fenced block — created a phantom edge
  in the graph and a "wikilink without target" warning. Caught by the new linter itself,
  on the very first real entry that explained the convention. Now `build-wiki.py`,
  `lint-kb.py`, and `intellecta-kb.py` strip fenced blocks (``` and ~~~) and backtick
  spans **before** extracting links. Applies only to link extraction: the body rendered
  in the wiki and the text used for TF-IDF stay intact.
- New test in the build fixture: an entry containing only backtick and fenced examples
  produces no edge, generates no fake backlink on the cited target, and still counts as
  an orphan.

## [0.6.1] — 2026-09-11

### Fixed

- **Wikilinks weren't counting as links — anywhere.** The four scripts and the wiki
  only saw `[text](path.md)`; `[[target]]` was invisible to the code, even though
  `references/adoption.md` and `references/curador.md` already instructed using it
  *"so backlinks form"*. The documentation was right and the implementation wasn't.
  Worse: the existing resolution required an **exact id**, and in a real base one
  writes `[[fim-de-turno]]`, not `[[questoes-abertas/fim-de-turno]]` — measured on a
  67-entry base, **51 wikilink targets, 0 resolved**. Consequences that showed up as if
  they were defects in the base itself:
  - **wiki**: every `[[link]]` rendered as dead text, and `cited_by` stayed almost
    empty (on the same base, backlinks jumped from ~0 to 348);
  - **linter**: well-linked entries got flagged as `orfa` (orphan);
  - **Curador**: centrality zeroed out — *every* hot entry became a cooling
    candidate for "0 inbound links" — and already-linked pairs got suggested again
    (of the same base's 86 "suggested links", 69 already existed).

  There's now a single resolution index shared by all four spots, which accepts
  **full id, path (with or without `.md`), and final slug**, is case-insensitive, and
  ignores `|label` and `#anchor`. A slug contested by two entries **does not resolve** —
  a wrong link is worse than no link.
- **Wikilink without target became a linter WARNING** (`wikilink sem destino [[x]]`),
  and ambiguity too (`wikilink ambiguo [[x]]`). A warning and not an error on purpose:
  `[[something-i-still-need-to-write]]` is a legitimate marker, not a typo.
- **Curador stopped proposing nonsense about `overview.md`**: it lives at the root and
  is hot by the skill's contract, and nobody links to the synthesis — so it kept showing
  up as "misplaced" and "cool down (0 inbound links)" forever. It's now ignored on both
  dimensions.
- **`ci.yml` had been invalid YAML since 0.6.0.** The eval smoke test used `printf` with
  real line breaks, and the continuation lines dedented outside the `run: |` block,
  invalidating the whole file. Replaced with escaped `\n`.
- `mcp-kb.py` carried a `LINK_RE` no line used — removed, so it wouldn't look like there
  was link logic there.

### Added

- Tests for what broke: `tests/test-inline-md.js` covers wikilink by slug, by full id,
  by path with `.md`, and the ambiguous slug that shouldn't resolve;
  `tests/test-build-wiki.py` gets an entry that links via `[[slug]]` and a
  `[[ghost]]` that must be dropped without breaking anything; a new CI step proves the
  linter counts a wikilink as a link and warns (without failing) on a dead target.

## [0.6.0] — 2026-09-11

### Added

- **`eval-kb.py` — routing harness.** `tokens-kb.py` measures the *cost* of index-first
  **assuming** the right entry was found (the "one cold entry" in the math is the
  informed target). The claim the method rests on — does the index carry enough signal
  to actually *reach* it? — was never tested. Now it is: `--scaffold` creates
  `eval/questions.md` (questions + answer-key entry, written by the AI and versioned),
  assembly generates `eval/run.json` (answer key + accounting) and `eval/picks.json`
  (**answer sheet without the key** — the only file the AI opens while routing), and
  `--score` reports **routing accuracy × token cost**. It measures routing, not answer
  quality: self-grading an answer would be bias wearing a number's clothes. Every miss
  names an entry that exists and wasn't reached — an *index* defect, which feeds the next
  Curador pass. Protocol and anti-leak rules in `references/eval.md`; smoke test in CI.
- `eval/` was added to every script's exclusion lists, so the answer key doesn't become a
  wiki entry or an orphan warning in the linter.
- **`scripts/check-skill-size.py` + a CI step.** Fails if `SKILL.md`'s body exceeds 5k
  tokens (or its `description` exceeds 1024 chars) and warns from 85% up. Exists because
  the body crossed the ceiling without anyone noticing: each new section looked cheap on
  its own. The fix it suggests is moving content to `references/`, not cutting it.
- **`entidades/` and `analises/` collections, and `overview.md`.** `entidades/`
  (`type: entidade`, fields `aliases`/`kind`) gives one node per person/team/service/
  tool that accumulates **dated, sourced** facts — distinct from a concept (explains an
  idea) and from `lexico/` (decodes a word). `analises/` (`type: analise`, field
  `derives_from`) are **second-order** entries: they don't record new knowledge, they
  derive a conclusion from existing entries — it's where the base composes instead of
  just accumulating. `overview.md` at the root is the **synthesis** (`README.md` is the
  *map*): `frontmatter-kb.py` stamps `type: overview` + `temperatura: quente`
  automatically. The `dev` and `docs` presets of `init-kb.py` now pre-create both
  folders; new templates in `references/models.md`.
- **Querying became a write operation.** Step 7 of the query flow stopped being
  "suggest the update" and became a protocol: an answer already contained in an entry
  writes nothing; a wrong/stale answer **corrects** the entry; a synthesis across
  entries becomes `analises/`; a dead end becomes a `lacuna: true` stub (+ an open
  question); a fact about someone/something named goes onto the `entidades/` page. Cap
  of one entry per query, and nothing gets written without telling the user what was
  filed and where.
- **Dialogic ingest with propagation.** New sub-flow for material coming from outside
  (a document, a transcript, a paper), separate from fast capture: it parks unaltered in
  `raw/`, **agrees on the takeaways with the user before writing**, and closes by
  updating **every neighbor the source touches** — concepts it confirms/contradicts,
  `entidades/` pages it names, links on both ends, a gap stub. A source that lands
  without disturbing anything around it probably wasn't read properly.
- **Curador — contradictions (7th dimension).** The dossier (`intellecta-kb.py`) now
  flags topically close pairs that contradict each other, via three lexical signals:
  *divergent value* (same salient term with disjoint numbers/versions — dates ignored),
  *opposite polarity* (one side denies what the other asserts about the same term), and
  *competing live decisions* (two decisions on the same topic with neither marked
  `superseded`). Each item prints **both conflicting excerpts**, so the judgment comes
  from the text, not the score. Threshold in `--contra` (default 0.28). Documented in
  `SKILL.md` (with the resolution protocol) and in the READMEs.
- **Lexicon** — the `lexico/` collection (`type: termo`) for decoding terms/acronyms/
  nicknames. Fields: `aliases`, `vigencia` (`canonical | deprecated | errado | ambiguo`),
  `significado`, `correto_ref`. The build emits `data/lexico.json` (a decode index) and a
  **Lexicon** section at the top of `llms.txt` (the agent decodes before answering);
  `vigencia`/`aliases` also enter `rag-index.jsonl`. The linter validates `vigencia` and
  the resolution of `correto_ref` for `errado`/`deprecated`. `SKILL.md` documents the
  collection and the decode rule in the query flow.
- **Curador — lifecycle.** The dossier (`intellecta-kb.py`) gains a `ciclo_de_vida`
  (lifecycle) dimension: proposes promoting a cited, robust `rascunho` (draft) to
  `consolidado`, and resolving a stale `a validar` (to validate) — proposed, with the
  user in the loop, since status is a judgment call, not a regex. The semantic map now
  shows each entry's `status`. `SKILL.md` documents the 6th dimension and the step of
  applying status in Curador.

### Changed

- **"LLM-wiki" becomes a category, not a borrowed name.** The tagline read "Intellecta
  is the LLM-Wiki curator," which read as if the product were tending someone else's
  standard. Now the subject is Intellecta itself ("builds and curates an LLM-wiki of
  your project"), the method section opens with the five principles, and the credit to
  Karpathy's gist moved down to **Prior work**, at the end of the section — alongside
  the form's other ancestors (Zettelkasten, docs-as-code, A-MEM/NeurIPS 2025, predating
  the gist). The credit stays visible; what changes is the framing: related work, not
  authorship.
- **`SKILL.md` split by progressive disclosure.** The body went from ~8.8k to
  **~4.1k tokens** (the Agent Skills standard's recommendation: < 5k), keeping in place
  the trigger, the conventions, and the two constant-use flows — capture and query. The
  rest became `references/` read on demand: `adoption.md` (create/adopt + `.kb.yml`
  format), `collections.md` (`lexico/`, `entidades/`, `analises/`, `overview.md`),
  `ingest.md` (material from outside), `curador.md` (tidy-up + contract),
  `artifacts.md` (wiki/llms.txt/MCP), and `maintenance.md` (linting, frontmatter, Git).
  No content was cut — only moved, with a short summary and a pointer left in the body.
  A new **reference map** at the top of `SKILL.md` says which file to open in which
  situation.
- **Skill renamed `knowledge` → `intellecta`** (command `/intellecta`). Aligns
  command/repo/product to the **Intellecta** brand (Zehrom). Auto-trigger still runs
  through the `description` (knowledge base, KB, wiki…); MCP's `SERVER_NAME` →
  `"intellecta"`; the Claude/Codex junctions recreated as `intellecta`. `.kb.yml`
  examples (the user's base folder name) remain free-form. Old changelog entries keep
  `/knowledge`.

### Fixed

- `ci.yml` tested `docs/index.html`, but the build had been writing to `wiki/` since the
  default folder change — CI was broken. Paths fixed.
- The `llms.txt` footer and docstrings still said "skill knowledge"; now "skill
  intellecta", aligned with the rename.

## [0.5.1] — 2026-06-19

### Fixed
- **Strikethrough** `~~text~~` now renders as `<del>` in the wiki's `inlineMd` (it used
  to appear literal). Test added.
- **Footer date** is now the **generation** date of the HTML, not the date of the most
  recent entry: `compute_stats` emits `generated` (today), and the footer signature uses
  `KB_STATS.generated` (falling back to `updated` on older indexes). The hero's "Updated"
  stat still reflects the latest entry.

## [0.5.0] — 2026-06-18

### Added
- **Curador** — Intellecta's active curation, in two halves. (1) Conversational
  *tidy-up* (the former "Intellecta — semantic tidy-up" section, now renamed): the
  `intellecta-kb.py` dossier + the merge/move/relink protocol with confirmation. (2)
  *Persistence contract* — new `assets/curador-kb.py`: makes sure durable knowledge
  lands in the base instead of only in native memory.
- `curador-kb.py` (stdlib, dry-run by default, `--write`): appends an idempotent block
  (between `intellecta:curador` markers) to the project's `CLAUDE.md` **and**
  `AGENTS.md`, and merges a `SessionStart` hook into `.claude/settings.json` that runs
  `--remind` at the start of every session (deterministic reinforcement). Additive and
  safe: doesn't overwrite, doesn't duplicate, doesn't corrupt an invalid `settings.json`.
  Options: `--base`, `--lang`, `--no-hook`. `init-kb.py` suggests the command at the end
  of adoption.
- **Multi-base Curador.** `curador-kb.py` discovers every `.kb.yml` in the project on
  its own, reads each base's `role`/`papel` (personal/official) and `routing` rule, and
  writes ONE contract listing them along with the routing (which base to use by role;
  promote personal → official as it matures). The hook/`--remind` covers all of them. No
  new config — it reads labels that already exist in the `.kb.yml` files.

### Changed
- The `SKILL.md`/READMEs tidy-up section renamed from "Intellecta — semantic tidy-up" to
  **"Curador"** (the Intellecta brand is the product; Curador is the curation function).
  Skill `description` updated.
- **Language is the first question.** When creating/adopting a base, the protocol now
  requires asking for the language (`pt-BR` or `en-US`) before writing anything (step 0
  of setup) — except when `.kb.yml` already defines `language`/`idioma` or the user
  already said so. The value flows into `.kb.yml` and into the scripts via `--lang`.

## [0.4.0] — 2026-06-18

### Changed
- **Rebrand to Intellecta.** The product is now called **Intellecta** — the LLM-Wiki
  curator — retiring the previous placeholder name. A *cover* rebrand, not plumbing:
  titles of both READMEs and of `SKILL.md`, the hero (`media/hero.svg`: wordmark, badge
  initial and alt text), the CI badge, and the repo/clone folder name
  (`knowledge-skill` → `intellecta`), plus `references/mcp.json`.
- **Naming layers made explicit** (note at the top of `SKILL.md`): **Intellecta** =
  product/brand; **LLM-Wiki** = method; `knowledge` = functional trigger (the skill is
  still invoked via `/knowledge`); *knowledge base*/`.kb.yml`/wiki = the substrate. The
  skill's `name:` stays `knowledge` to preserve intent-based discovery — Intellecta is
  the identity, not a new command.
- "Intellecta" stops designating only the semantic tidy-up mode and becomes the name of
  the whole thing; tidy-up becomes Intellecta's *signature move*. `description`, scripts
  (`intellecta-kb.py`), command, and `.kb.yml` unchanged.

## [0.3.0] — 2026-06-18

### Added
- **Intellecta** — conversational semantic tidy-up mode. New
  `assets/intellecta-kb.py` (read-only, pure stdlib): computes TF-IDF cosine similarity
  between entries and emits a candidate dossier in five groups — near-duplicates,
  misplaced entries, suggested links, temperature swaps (by inbound link centrality),
  and index drift. Output in Markdown or `--json`; tunable thresholds
  (`--dup/--link/--margin/--top`). Follows the skill's split: the script is the lexical
  skeleton; the AI reads only the flagged entries, discards false positives, and
  confirms each batch with the user before merging/moving/relinking.
- "Intellecta" section in `SKILL.md` (conversational protocol: dossier → judge →
  discuss → apply safely → close the loop) and in both READMEs; trigger added to the
  skill's `description`.
- **Map for semantic sweeps** in the dossier (1 line/entry: path · title · summary, by
  collection) and step "2b" of the protocol: the AI *is* the embedding engine. Instead
  of plugging in Ollama/sentence-transformers, index-first hands over the compact map
  and the AI itself catches duplicates/vocabulary groupings that TF-IDF, with different
  wording, can't see — zero new dependency.

## [0.2.0] — 2026-06-18

### Added
- Tests for the scripts (`tests/`): a Node harness for `inlineMd`
  (bold+code, wikilink, placeholder restoration next to digits) and a smoke test for
  `build-wiki.py` (index excluded from entries, `total`, backlinks, orphan count). Both
  run in CI.
- Version provenance in `llms.txt` (a detail line) and in every `rag-index.jsonl` record
  (`skill_version` field), plus the wiki footer.
- This `CHANGELOG.md`.
- Wiki: a "Token savings" card in the hero (index-first vs. dump, with a per-question
  cost caption) and a ZEHROM signature in the pages' footer.

### Fixed
- `build-wiki.py` stopped counting the index (`README.md` or whatever `.kb.yml`
  configures) as an entry — it inflated `total` and showed up as "Readme" in the
  sidebar/graph. Now aligned with `tokens-kb.py`, which already excluded it.
- `inlineMd` rewritten with code placeholders: bold/italic containing `code` render
  again, asterisks inside code no longer turn into emphasis, and it now supports
  wikilinks `[[id]]`/`[[id|label]]`.

## [0.1.0]

### Added
- `knowledge` skill: a Markdown-first knowledge base configurable via `.kb.yml`.
- `build-wiki.py`: a static, searchable HTML wiki (search, graph, themes, dark mode),
  `llms.txt` and `rag-index.jsonl` derived from the `.md` files.
- `init-kb.py`: adoption of an existing project with presets (dev/personal/docs).
- `lint-kb.py`, `frontmatter-kb.py`, `tokens-kb.py`: linter, frontmatter normalization,
  and proof of the index-first token savings.
- `mcp-kb.py`: a pure-stdlib MCP server exposing the base to any client.
- Mermaid vendored so the wiki runs 100% offline (`file://`).
- CI (GitHub Actions): syntax, EN↔PT README sync, and build/MCP smoke tests.
