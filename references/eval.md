> Read when measuring whether a base's index actually **routes** — the user asks how
> good the base is, whether index-first is working, or after a Curador pass that
> reorganized the index. Referenced from `SKILL.md`.

# Evaluation — does index-first find the right entry?

`tokens-kb.py` measures what index-first **costs**, and assumes the right entry was
found: the "one cold entry" in its arithmetic is the target you handed it. The claim
that holds the whole method up — *the index carried enough signal to reach that entry* —
was never tested. A base can be 85% cheaper and route wrong half the time.

`eval-kb.py` tests it. What it measures is **routing**, not answer quality: the agent
sees only the index plus the hot entries, names the one cold entry it would open, and the
script checks that against the question's gold entry. That is exactly what index-first
promises, and it is auditable because the gold is fixed in advance. Answer quality graded
by the same model that answered would be bias wearing a number, and is deliberately out
of scope.

Same split as everywhere else: the script builds the experiment and does the arithmetic;
**you** write the questions and do the routing.

## 1. Scaffold the question set

```
python <skill>/assets/eval-kb.py <base> --scaffold     # writes eval/questions.md
```

Then write the questions yourself — 15 to 30 is enough signal for a project-scale base.
Each block is a question plus the entry it was written from:

```markdown
- q: Quanto tempo a sessão fica guardada antes de expirar?
  entry: conceitos/cache-redis.md
```

What makes a question set worth running:

- **One gold entry per question.** If answering honestly needs two entries, it is not a
  routing question — it is a synthesis question, which this harness does not measure.
- **Do not echo the entry's title.** *"Qual o TTL do cache?"* tests the index. *"Fale
  sobre cache-redis.md"* tests whether you can read a filename.
- **Use the asker's words, not the entry's.** The blind spot worth catching is precisely
  different vocabulary for the same thing — the same one TF-IDF has in Curador.
- **Cover the collections**, including the entries you suspect the index describes badly.
  That is where the test earns its keep; a set built only from easy entries scores high
  and tells you nothing.
- **Write the set in a separate pass** from the routing — ideally a different session.

Version `eval/questions.md`. It is the gold: if it drifts with the base, the score stops
comparing to anything.

## 2. Build the run

```
python <skill>/assets/eval-kb.py <base>
```

Writes two files. `eval/run.json` holds the gold and the token accounting.
`eval/picks.json` is the **answer sheet — no gold in it**, and it is the only one you open
in the next step.

## 3. Route — the part that must stay honest

For each question in `picks.json`, read **only** the index and the entries marked
`temperatura: quente`, then write into `pick` the relative path of the single cold entry
you would open. Write `"none"` when the index does not lead anywhere — a base that cannot
route is a real result, and hiding it behind a guess corrupts the number.

Hard rules, because the harness cannot enforce them:

- Do not open `eval/run.json` or `eval/questions.md` until after scoring. The gold is in
  both.
- Do not open cold entries while deciding. Opening them *is* the thing being measured.
- Do not re-answer a question after seeing it was wrong. Score first, fix the index
  second, re-run third.

This is a good-faith protocol, so be explicit about what it is: a **regression detector
and an index-quality probe**, not an adversarial benchmark. It tells you reliably whether
today's index routes better or worse than last month's. It does not certify the base
against an outside claim.

## 4. Score

```
python <skill>/assets/eval-kb.py <base> --score          # add --json for machine output
```

The headline is the number the project was missing: **N% routing accuracy at X% fewer
tokens than loading the whole base**. Report both or neither — accuracy without cost hides
that dumping everything also "works", and cost without accuracy is the claim
`tokens-kb.py` was already making on faith.

## 5. Failures are index defects — feed them to Curador

Every miss names an entry that **exists and was not reached**. That is a defect in the
*index*, not in the base, and the fix is one of:

- the index line describing that entry is vague, or uses the entry's vocabulary instead of
  the reader's;
- the entry's `summary` is weak, so the index row built from it is weak;
- the entry sits in a collection the question would never make you look in — which is a
  *mislocated entry*, the dossier's second bucket;
- two entries are close enough that the index cannot separate them — which is a
  *near-duplicate*, the first bucket.

Take the failure list into the next Curador pass, fix the index or the summaries, and
re-run. The delta between the two scores is the only evidence that the tidy-up helped.

Close the loop like any other operation: one `log.md` line with the date, the score, and
what changed since the previous run.
