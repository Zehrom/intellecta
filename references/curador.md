> Read when the user asks for **curadoria / Curador**, to tidy or reorganize the base, to hunt duplicates, drift, contradictions or missing links — or to install the persistence contract in a project. Referenced from `SKILL.md`.

# Curador — semantic curation & the persistence contract

**Curador** is Intellecta's active curation function. It has two halves:
- **Tidy-up** (below): keep what's *already* in the base clean — find duplicates, drift, missed links, and reorganize them conversationally.
- **Persistence contract** (`curador-kb.py`, at the end of this section): make the project *feed* the base — so durable knowledge always lands in Intellecta instead of only in the agent's native memory.

A librarian both organizes the shelves and makes sure papers get filed. Curador does both.

## Tidy-up (conversational)

Instead of a script silently shuffling files, the agent reads a cheap semantic dossier, judges it, and **talks to the user** before touching anything. Trigger it when the user says *"curador"*, *"arrume/organize a base"*, *"semantic tidy-up"*, or asks to clean up structure, duplicates, or links. It is the same script-skeleton / agent-meaning split as adoption: the script proposes lexical candidates; **you** supply the semantic judgment and the conversation.

**1. Build the dossier (deterministic, read-only).**

```
python <skill>/assets/intellecta-kb.py <base>            # Markdown dossier
python <skill>/assets/intellecta-kb.py <base> --json     # same, machine-readable
# tune: --dup 0.5 (merge threshold) --link 0.2 (link threshold) --margin 0.08 --top 3 --contra 0.28
```

It computes TF-IDF cosine similarity across entries (no embeddings, no network, stdlib only) and emits a **shortlist of candidates** in seven buckets: near-duplicates (merge?), mislocated entries (move to a closer collection?), suggested links (semantically close but unlinked), temperature shifts (by **function** — an entry that points the way, `guia: true` — never by inbound-link centrality, respecting `max_quentes`), undeclared guides (hubs found by out-degree, to mark `guia`), **lifecycle/status drift** (promote a cited, robust `rascunho` to `consolidado`? resolve a stale `a validar`?), **contradictions** (see below), and index drift (entries missing from the README) — plus a compact **semantic map** (one line per entry: path · title · status · summary, grouped by collection). These are *candidates, not orders* — a lexical pre-filter so you only read what matters instead of scanning the whole base.

**The graph bucket — only when the base declares one.** If `.kb.yml` carries a `graphify:` block, the dossier gains an eighth bucket fed by an **outside** observer: a graph built over the corpus. It is the one input that can show structure the base never declared about itself — entities it cites constantly and never wrote a page for, files the graph saw that no longer exist, relations nobody linked. Everything in that bucket is translated at the border and arrives as a *candidate*: upstream confidence values never touch this format's fields, `INFERRED` edges become questions rather than assertions, and nothing is written without you. Read `graphify.md` before wiring one in — it carries the border table and the reason the graph is an instrument, never a source of truth and never a retrieval path.

**Triaging the census — most candidates are not entities.** The graph bucket lists nodes the base cites but never declared, ranked by **how many distinct files mention them**. That number is the whole signal: the entity template exists for what the base *keeps talking about*, so a node seen in one file is a mention, and its home is the entry that already cites it. Degree alone lies — cited five times inside one file is not a subject of the base. Before writing any page, ask three things in order:

1. **Does it accumulate dated facts?** If all that exists is one unchanging line, it is a `lexico/` term or a concept, not an entity.
2. **Entity, or a concept the extractor mis-prefixed?** Upstream prefixes (`sistema_`, `org_`) are a guess about shape, not your classification — an idea nobody shipped is not a service.
3. **Is the source of truth here?** A tool with its own repo, version and changelog gets a *pointer* page, never a second dossier. Duplicating it creates exactly the competing source of truth the border rule exists to prevent.

Then the page is **harvested, not written**: open the files the graph named, pull the facts that carry a date and a source, and give the page the node's `id` in frontmatter — that `id` is the join, and without it the census proposes the same entity forever. Only `EXTRACTED` edges become `## Relations`; `INFERRED` ones are questions.

Work in small batches and re-run the graph between them: every page you write creates links, which change the graph, which change the census. And never mass-generate stubs — an entity page with no dated `## Facts` is worse than no page at all, because it disappears from the census while resolving nothing.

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

## Persistence contract (make the project feed the base)

A base only helps if knowledge actually lands in it. Native memory can't guarantee that — it's point-in-time, personal, and may not be recalled. A rule like *"always record in the base"* needs to live where the agent loads it **every session**. Curador plants it at two levels:

```
python <skill>/assets/curador-kb.py <project>            # dry-run (shows the plan)
python <skill>/assets/curador-kb.py <project> --write    # apply
# options: --base <rel> (base path) · --lang pt-BR|en-US · --no-hook (skip the hook)
```

1. **Contract** — an idempotent block (between `<!-- intellecta:curador:start/end -->` markers) appended to the project's `CLAUDE.md` **and** `AGENTS.md` (Codex/Cursor): record durable knowledge in the base (not only native memory), consult the index before answering (index-first), and route personal/ephemeral hints to native memory. Additive — never overwrites existing content; re-running doesn't duplicate.
2. **Hook** — a `SessionStart` entry merged into the project's `.claude/settings.json` that runs `curador-kb.py <base> --remind`, injecting a one-line reminder at the start of every session. This is the *deterministic* reinforcement: it fires whether or not the model decides `CLAUDE.md` is relevant. Safe-merges into existing settings; skips (never clobbers) an invalid `settings.json`. The command ends in `; exit 0` (valid in Git Bash and PowerShell 5.1, the two shells Claude Code runs hooks in on Windows): on a machine without Python the hook stays silent instead of failing every session — see `references/python.md`. Re-running Curador updates an older hook to this form. **Installed as a Claude Code plugin**, the hooks come with the plugin (`hooks/hooks.json`, `${CLAUDE_PLUGIN_ROOT}`) and run `--remind --if-contract` in every project, exiting at once where `CLAUDE.md`/`AGENTS.md` lacks the contract; Curador then writes nothing to `.claude/settings.json`, because the plugin cache path changes with every version.

**Multiple bases in one project?** Curador discovers *every* `.kb.yml` under the project on its own, reads each one's `role` (personal/official) and the `routing` rule, and writes a single contract that lists the bases and says which to use — no extra config, it just reads the labels already there. (See **Multiple bases and routing** above for the roles/routing model.) The reminder and hook cover all of them.

Run it right after **adoption** (`init-kb.py`), so the same gesture that creates the base also installs the discipline that keeps it fed. The split of roles — **native memory** for personal/ephemeral pointers, **Intellecta base** for the project's structured, versioned, shareable knowledge — is the routing rule the contract encodes.
