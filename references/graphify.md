> Read before wiring a graph produced by **graphify** into a base — or whenever any
> upstream vocabulary has to cross into this format. Referenced from `curador.md`.

# graphify — reading a foreign graph without importing its words

**graphify** is a third-party skill. Point it at a folder and it emits a knowledge graph
(`graph.json`, `GRAPH_REPORT.md`) with typed nodes, typed edges, per-node provenance
(`source_file`, `source_location`, `captured_at`) and a `built_at_commit` stamp.

It sees what a base cannot declare about itself: communities nobody named, entries citing
code that no longer exists, corners of a corpus no entry mentions. That is worth having.

Two limits, both hard:

- **It is an instrument, not a source of truth.** The graph is evidence for the Curador.
  Entries are still written by a human who looked.
- **It is not a retrieval path.** The base is entered through its index. Traversal-based
  retrieval drifts into high-degree hubs before reaching the evidence — the same reason
  `guia` is declared and not measured.

## The rule that matters

graphify owns its vocabulary and may change it without warning. **Its values never land
in this format's fields.** They are translated at the border, every time.

One collision makes this concrete:

| | `AMBIGUOUS` (graphify) | `ambiguo` (this format) |
| --- | --- | --- |
| Describes | the extractor's certainty — "I was not sure when I read this" (score 0.1–0.3) | a property of the term — it misleads anyone reading it literally |
| Declared by | a model, per edge | a human, once |
| Axis | doubt | knowledge |

Copying one into the other imports machine doubt as a human decision. `lint-kb.py` rejects
it with a message naming this cause, rather than a generic "invalid vigência".

## The border table

| Edge | What it means | Destination |
| --- | --- | --- |
| `EXTRACTED` (1.0) **with** `source_location` | read verbatim in the source | candidate fact — `entidades/` `## Facts`, dated, citing the graph |
| `EXTRACTED` **without** `source_location` | asserted but not locatable | candidate only after it is located |
| `INFERRED` (0.4–0.95) | the model concluded it | `questoes-abertas/` — a question, never an assertion |
| `AMBIGUOUS` (0.1–0.3) | the extractor was unsure | dropped, or a question if it looks load-bearing |

The join key is the entity id: give `entidades/<slug>.md` the `id:` the graph already uses
(`org_wba`, `pessoa_<name>`, `sistema_<name>`). The node carries `source_file` back, so the
round trip closes without a second mapping.

The cheapest first pass is the census: graph nodes of kind person / org / service with no
`entidades/` page are exactly the things the base cites constantly and never declared.

## What the graph says that Markdown does not — and why that needs no new syntax

- **Typed relations** (`rationale_for`, `implements`, `shares_data_with`). Express these as
  a frontmatter field, the way `analises/` already uses `derives_from`. Do **not** invent
  inline link syntax: `[[link]]` works in every Markdown reader, a typed arrow works in none.
- **Hyperedges** (one relation over N nodes). In a base, a named grouping is an *entry* —
  a note with a title and N links. The graph needs hyperedges because it has no notion that
  a grouping is itself a thing; the base has had that from the start.

## Pinning

The border table is written against a specific upstream spec. Record which one:

```yaml
graphify:
  out: graphify-out/        # where the artifact lives, relative to the base
  spec: <version or commit of the graphify extraction spec this table was written against>
```

Without the pin, an upstream change to the enum turns the table into silent data loss:
edges stop matching any row and are dropped with no error.

## Seed

A base that declares the block gets one lexicon entry, because this collision is precisely
what a lexicon is for — a term whose literal reading misleads:

```markdown
---
type: termo
vigencia: ambiguo
---
# AMBIGUOUS (graphify)

Extractor confidence in a graphify edge ("I was not sure when I read this", score 0.1–0.3).

**Not** the `ambiguo` vigência of this lexicon, which is a declared property of a term.
Upstream vocabulary: translate at the border, never copy into `vigencia`.
See `references/graphify.md`.
```
