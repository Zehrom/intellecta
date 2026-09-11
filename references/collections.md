> Read when working with a base's **special collections** — `lexico/`, `entidades/`,
> `analises/` — or with `overview.md`. The one-line summaries live in `SKILL.md`; the
> field conventions and the rules that keep them honest live here. Templates for each
> are in `models.md`.

# Special collections

All four are optional. A base is valid with nothing but an index and thematic folders —
add these when the base is big enough that the problem they solve is real.

## `lexico/` — decoding layer

`lexico/` (optional) — controlled vocabulary: one entry per term that needs **decoding** (acronyms, nicknames, ambiguous or wrong terms). `type: termo`; extra fields `aliases`, `vigencia` (`canonical | deprecated | errado | ambiguo`), `significado`, `correto_ref`. The build emits `data/lexico.json` and a **Léxico** section at the top of `llms.txt`, so the agent decodes terms before answering. The linter validates `vigencia` and that `correto_ref` resolves for `errado`/`deprecated`.

Decode *before* answering: `errado` → use the correct `significado`, never the literal
alias (and flag the misconception); `deprecated` → prefer the current term; `ambiguo` →
disambiguate by context; `canonical` → use directly.

## `entidades/` — the nodes facts hang off

`entidades/` (optional) — one page per **entity** the base keeps referring to: a person, team, organization, service, or tool. `type: entidade`; extra fields `aliases`, `kind`. An entity page is not an explanation (that is a concept) and not a decoding (that is a `lexico/` term) — it is a node that **accumulates dated, sourced facts** over time, so the graph has something to hang off. Fill `## Facts` with `<date> — <fact> — Source: …` lines; when a fact stops holding, strike it and put the replacement under it.

An entity page is the answer to "what do we know about X?" accumulated over time, not a
one-shot explanation. Three rules keep it from rotting: every fact carries a **date**,
every fact carries a **source**, and a fact that stops holding is **struck, not deleted**,
with its replacement directly under it. Use `aliases` for the other names it goes by — the
same field `lexico/` uses, so the two layers resolve the same vocabulary.

## `analises/` — second-order entries

`analises/` (optional) — **second-order** entries. An analysis records no new knowledge: it derives a conclusion (a comparison, a synthesis, a trade-off, an answer worth keeping) from entries that already exist, and every step names the first-order entry it came from via `derives_from` + links. If it cannot be reconstructed from those entries, it is not an analysis — the missing piece belongs in a first-order entry first. This is where the base *composes* instead of merely accumulating.

The test is reconstruction: if someone deleted the analysis, could you rebuild it from the
entries in `derives_from`? If yes, it is a real analysis and it is safe to keep — it saves
the next reader the reasoning. If no, it is smuggling undocumented knowledge into a derived
entry; write the missing first-order entry first, then derive from it.

This is also where **query results land** (see the query flow in `SKILL.md`): an answer that
required combining two or more entries is new knowledge, and `analises/` is its home.

## `overview.md` — the synthesis

`overview.md` (optional, at the base root) — the base's **synthesis**, as distinct from the index. `README.md` is the *map* (what exists, where); `overview.md` is the *picture* (what the base currently believes, in prose, in one pass). `type: overview` and `temperatura: quente` are set automatically by `frontmatter-kb.py`, so it counts against `max_quentes` — which is the point: it is the single most valuable thing to carry into every session. **Rewrite it, never append**; an overview that only grows has stopped being a synthesis.

Keep it short enough to read in one pass — if it no longer fits that, the base has themes
that deserve their own entries. Rewriting it is the cheapest health check a base has: what
you can no longer summarize is what you no longer understand.
