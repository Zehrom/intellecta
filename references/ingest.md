> Read when material arrives from **outside** — a pasted document, a transcript, an
> exported page, a paper, a long code excerpt. For a thought you already have, the fast
> path in `SKILL.md` is enough. Referenced from `SKILL.md`.

# Ingest — when the input is a source, not a note

The fast path above is for a thought you already have. **Ingest** is for material arriving from outside: a pasted document, a transcript, an exported page, a paper, a long code excerpt. It is deliberately *not* frictionless, because a source is the one moment where a base either compounds or just gets bigger.

**Received or produced?** `raw/` is for material that *arrived* — a transcript, an export,
a pasted document. It never ages: it always was that. Material you *generated* by looking at
the world — an inventory enumerated from an API, a benchmark, a dataset snapshot, a graph
built over a corpus — is a **measurement**, and it needs two things `raw/` does not: the
recipe that reproduces it and the state it observed. Undated it reads as current; without a
recipe nobody can check whether it still holds. See the `medicao` template in `models.md`.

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
