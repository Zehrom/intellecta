# Templates for the knowledge skill

Starting points. Adapt field names to what the base's `.kb.yml` defines. Everything defaults to `en-US` (or the language set in `.kb.yml`).

`.kb.yml` keys are accepted in English or Portuguese and normalized internally (`name`/`nome`, `language`/`idioma`, `index`/`indice`, `structure`/`estrutura`, `role`/`papel`, `description`/`descricao`, `legacy_archive`/`arquivo_legado`, `html_artifacts`/`artefatos_html`, `default_temperature`/`temperatura_padrao`, `max_hot`/`max_quentes`).

## .kb.yml

```yaml
# Configuration for this knowledge base
name: knowledge             # root folder name
language: en-US
index: README.md
structure: numbered-thematic  # numbered-thematic | thematic | flat
role: official              # single | official | personal
description: ...            # optional one-liner — becomes the llms.txt summary
legacy_archive: _archive/
html_artifacts: false
temperatura_padrao: fria    # default temperature for new entries
max_quentes: 5              # recommended hot-entry limit per base
# Optional — only when parallel bases exist
routing:
  promotes_to: ../docs-official
  rule: "drafts and strategy stay here; consolidated reference goes to the official base"
# Optional — only when a graphify graph is read into this base (see references/graphify.md)
graphify:
  out: graphify-out/        # where the artifact lives, relative to the base
  spec: <version or commit of the graphify extraction spec the border table targets>
```

## Index (README.md of the base)

```markdown
# Knowledge Base: <name>

Updated: <YYYY-MM-DD> · Scope: <project/study/product/topic> · Role: <official/personal/single>

## Fundamentals (read in order)

1. [Title](01-file.md)
2. [Title](02-file.md)

## Theme map

| Folder | Description | Entry points |
| --- | --- | --- |
| `flows/` | <summary> | [item](flows/item.md) |

## Recent items

| Date | Type | Item | Source |
| --- | --- | --- | --- |
| <YYYY-MM-DD> | decision/source/insight | [title](path.md) | <reference> |

## Open questions

| Question | Status | Next step |
| --- | --- | --- |
| <question> | To validate | <action> |
```

**Budget.** The index is the only file paid in *every* session, so it routes, it does
not explain: one row per collection, one clause of scope, **no link list**. The links
of a collection belong to that collection's own `README.md`; repeating them in the
index creates a second list that drifts from the first — and the index's copy is the
one that rots. Whatever the index would "helpfully" summarize is either a row in the
theme map or a paragraph in `overview.md`.

`lint-kb.py` enforces this: **warning above 6 KB, error above 12 KB** (tune with
`indice_aviso_kb` / `indice_max_kb` in `.kb.yml`), plus a warning when a folder reaches
`readme_por_pasta_min` entries (default 4) with no `README.md` of its own, and another
when the index relinks what a collection README already lists. A fat index is almost
always the symptom, not the disease: it grew to compensate for collections that never
got their entry point.

## Knowledge entry

```markdown
---
id: stable-kebab-case-id            # unique in the base; key in the wiki and rag-index
title: Entry title
type: <concept/decision/procedure/insight/source/question>
collection: <Concepts/Decisions/...> # inferred from parent folder if omitted
status: <rascunho | consolidado | a validar | obsoleto | superseded>  # also: draft, to validate, obsolete
updated: <YYYY-MM-DD>
owner: <name or team>               # optional
tags: [<tag>, <tag>]
favorite: false                     # true = selected by default when the wiki opens
temperatura: fria                   # quente = loaded every session | fria = on demand
confidence: high                    # optional — high | medium | low (how well-sourced)
lacuna: false                       # optional — true marks a known stub / unexplored topic
---

# <title>

## Summary
<main idea in a few lines>

## Details
- <fact, rule, pattern, or explanation>

## Implications
- <how this changes decisions, work, or next steps>

## Related
- [<related entry>](path.md)
```

## Decision

```markdown
# Decision: <title>

Date: <YYYY-MM-DD> · Status: <proposed | approved | reverted | superseded> · Source: <reference>

## Context
<situation that led to the decision>

## Decision
<what was decided>

## Alternatives considered
- <alternative>: <why accepted/rejected>

## Consequences
- <effect, risk, tradeoff, or dependency>
```

## Source

```markdown
# Source: <title>

Type: <document/link/conversation/meeting/code> · Location: <path/URL> · Accessed: <YYYY-MM-DD> · Reliability: <high/medium/low>

## Relevance
<why it matters to the base>

## Extracted points
- <point>

## Limitations
- <gap, uncertainty, or bias>
```

## Entity (`entidades/`)

A person, team, organization, service, or tool the base keeps talking about. Unlike a concept (which explains an idea) or a `lexico/` term (which decodes a word), an entity **accumulates facts over time** — it is the node other entries hang off.

```markdown
---
type: entidade
aliases: [<other names it goes by>]
kind: <person | team | org | service | tool>
---
# <canonical name>

One line saying what it is and why the base cares.

## Facts
- <YYYY-MM-DD> — <fact> — Source: raw/<file>.md
- <YYYY-MM-DD> — <fact> — Source: <entry>.md

## Relations
- <relation> → [[<other entity>]]

## Mentioned in
- [[<entry>]] — <what it says about this entity>
```

Keep `## Facts` dated and sourced — that is what makes an entity page age well instead of becoming a rumour. When a fact stops being true, strike it and add the replacement below it rather than deleting.

## Measurement (`type: medicao`)

A claim about the world **outside this repository** — an inventory enumerated from an API,
a benchmark, a dataset snapshot, a graph built over a corpus. It is not a collection: a
measurement lives wherever its subject lives (`infraestrutura/`, `analises/`, anywhere) and
declares itself in frontmatter.

It sits between `raw/` and an entry. Like `raw/`, it is immutable once taken and only true
as of a date. Unlike `raw/`, **you produced it** — so it carries a recipe, and it ages,
because the world moved without telling anyone.

```markdown
---
type: medicao
medido_em: <YYYY-MM-DD>        # required — undated, it reads as current
receita: <the exact command or procedure that reproduces it>   # required
estado_observado: <commit / cutoff date / region / account>    # recommended
---
# <what was measured>

## Result
<the numbers, stated plainly>

## How to read it
<what the numbers do and do not support>
```

Do **not** use this for claims about code in this repository. Git already records when
behaviour changed and which files moved with it; a hand-written stamp there is a field
that is cheap to bump and expensive to earn, which makes it a lie waiting to happen. Ask
git instead. Metadata belongs only where no automatic source exists.

## Analysis (`analises/`)

A **second-order** entry: it does not record new knowledge, it derives a conclusion from entries that already exist (a comparison, a synthesis, a trade-off, an answer worth keeping). Every claim points back at the first-order entry it came from.

```markdown
---
type: analise
derives_from: [<entry>.md, <entry>.md]
---
# <the question this answers>

## Question
<the question, as it was actually asked>

## Answer
<the conclusion, stated plainly>

## Reasoning
- <step> — from [[<entry>]]
- <step> — from [[<entry>]]

## Confidence & gaps
- <what is solid, what is inferred, what is missing>
```

If an analysis can no longer be reconstructed from its `derives_from` entries, it is not an analysis — it is undocumented knowledge, and the missing part belongs in a first-order entry first.

## Overview (`overview.md`, base root)

Optional, one per base, and **hot by default** (it counts against `max_quentes`). The index (`README.md`) is a *map* — what exists and where. The overview is a *synthesis* — what the base currently believes, in prose an agent or a newcomer can read in one pass.

```markdown
---
type: overview
temperatura: quente
---
# <base name> — overview

## What this base is about
<two or three sentences>

## Current picture
<the state of play: what is settled, per theme, with links>

## Live tensions
<what is contested or undecided right now> → [[<open question>]]

## What changed recently
<the last few shifts that matter, dated>
```

Rewrite it, don't append to it. An overview that grows monotonically has stopped being a synthesis.

## Open question

```markdown
# Open question: <question>

Created: <YYYY-MM-DD> · Status: <open | to validate | resolved> · Source: <reference>

## Why it matters
<impact>

## What we already know
- <known fact>

## Next step
<how to resolve/validate>
```

## Next action

```markdown
# Action: <verb + object>

Status: <pending | in progress | done | blocked> · Owner: <name> · Due: <date or none> · Source: <reference>

## Expected result
<completion criterion>

## Dependencies
- <dependency>
```

## Operations log (`log.md`, base root)

Append-only. The agent adds one line per operation; never rewrite history. Newest day on top.

```markdown
# Operations log

## YYYY-MM-DD
- ingest: `raw/<source>` → created [[entry-id]]; updated [[other-id]]
- decision: recorded [[decision-id]]
- lint: merged [[a]] into [[b]]; flagged [[c]] as `lacuna: true`
```

## Git (base como repositório próprio)

`.gitignore` pronto em `kb.gitignore` (copie para a raiz da base como `.gitignore`). Regra: versiona a fonte, ignora o build (`docs/`).

Convenção de commits (Conventional Commits, escopo `kb`):

```text
docs(kb): add <título da entrada>      # entrada nova
docs(kb): update <título da entrada>   # edição
docs(kb): ingest <fonte>               # capturado de raw/
chore(kb): lint pass YYYY-MM-DD        # manutenção / linting
chore(kb): rebuild wiki                # só quando docs/ é versionado
```
