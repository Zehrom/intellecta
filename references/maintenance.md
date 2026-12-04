> Read when **maintaining** an existing base: linting, bulk frontmatter normalization, archiving, or putting the base under **Git**. Referenced from `SKILL.md`.

# Maintaining a base

## Maintenance

- Update the `README.md` index when creating, renaming, or removing entries — by editing the **row** of the affected collection, not by appending a paragraph about the new entry. The entry goes in the collection's own `README.md`; the root index only needs to still answer "is it in here?".
- When a collection crosses 4 entries, give it its own `README.md` and **remove its link list from the root index**. Skipping this is what turns an index into a synthesis: the root grows to cover collections that have no entry point.
- Do not overwrite old decisions without keeping minimal history; mark them as `superseded` and point to the successor.
- Merge duplicates that cover the same topic and reach the same conclusion.
- Move to `_archive/` what has become obsolete rather than deleting it, when there is historical value.
- Promote open questions to decisions or procedures when resolved.
- When done, check `git status` of the base and suggest a commit with a clear message.


## Linting on every commit (git hook)

`python <skill>/assets/lint-kb.py <base> --install-hook` writes a `pre-commit` hook in the
repository that holds the base. It runs the linter only when staged files include `.md`
under the base or the base's own `.kb.yml`, and **aborts the commit on errors** (`git commit
--no-verify` is the deliberate escape).

Install it early. A rule nobody calls is not a rule: one real base carried `max_quentes: 5`
in its `.kb.yml` for three months while drifting to **34 hot entries and a 30 KB index** —
the config was right the whole time, the linter simply was never run. The hook is the
deterministic half, the same role the `SessionStart` hook plays for Curador.

It lands in `.git/hooks` by default — unversioned, so it protects *this* clone only. If the
repo declares `core.hooksPath`, the hook is written there instead, which is how a versioned
hook is shared; each clone still needs `git config core.hooksPath <dir>` once. An existing
`pre-commit` is never clobbered: it is copied to `pre-commit.pre-intellecta` and the two are
**not** chained — merge them by hand if both are wanted.

The generated hook hard-codes the absolute paths of the Python interpreter and of
`lint-kb.py`, so a base whose repo is shared needs the linter available at that path on every
machine. Re-run with `--install-hook` after moving the skill.

## Periodic linting

Start with the automated linter: `python <skill>/assets/lint-kb.py <path-to-base>` — it flags broken internal `.md` links and hot overflow (`> max_quentes`) as **errors** (exit 1), plus hot-without-`guia: true`, orphans, stale `to validate`, low confidence, gaps, duplicate titles, and missing frontmatter as **warnings**. The index (`README.md`) and every `guia: true` entry are exempt from the orphan check — a starting point nobody links to is behaving correctly. Then review by hand:

1. **Stale status**: `to validate` entries that can now be approved or discarded; `superseded` decisions still marked as `approved`.
2. **Resolved questions**: open questions implicitly answered by more recent entries — promote to decision or procedure.
3. **Wrong temperature**: hot is for **index entries** (`guia: true`) — entries that exist to say where things live. An entry that is hot without being a guide is content paid for in every session: cool it. A guide left cold is a front door nobody opens: heat it — unless its `status` is `obsolete` / `archived` / `superseded`, which says the branch itself is dormant, and then it is left alone (a guide that stays hot with an inactive status is the reverse defect, and the linter warns about it). Do not read the citation count as evidence either way — a hub is departed *from*, so its inbound links stay near zero while the content it indexes accumulates them. Many inbound links on one entry is worth a look only as a hint that an undeclared hub is hiding there.
4. **Gaps & confidence**: topics referenced across entries but with no dedicated entry — create a stub marked `lacuna: true`; revisit existing `lacuna` stubs that can now be filled in. Entries with `confidence: low` — gather sources to raise confidence, or flag for review.
5. **Duplicates**: entries covering the same topic with the same conclusion — merge them.
6. Update the `README.md` index after linting.
7. Check `git status` and commit: `chore(kb): linting pass YYYY-MM-DD`.


## Normalizing frontmatter (bulk)

When a base accumulates free-form docs without frontmatter (the wiki is frontmatter-driven), normalize them in one pass instead of relying on build-time fallbacks:

`python <skill>/assets/frontmatter-kb.py <path-to-base>` runs a **dry-run** (lists what it would change); add `--write` to apply.

- **Fill-only**: never overwrites an existing value — only adds the missing keys (`id`, `title`, `type`, `collection`, `status`, `updated`, `tags`, `temperatura`). Safe to re-run; idempotent.
- No frontmatter at all → creates the block at the top, leaving the H1/body untouched. Partial frontmatter → inserts the missing keys before the closing `---`.
- `updated` is taken from a date in the body (`atualizado em DD/MM/YYYY` or an ISO date) when present, else the file's mtime. `title` from the first H1, else the filename.
- Skips `README.md` (the index) and the excluded files/dirs. Review the diff and commit (`chore(kb): normalize frontmatter`); since it edits source `.md`, keep it under Git.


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
- **Git and Google Drive don't mix in one folder:** never put the base's `.git` inside Drive — it syncs file by file and corrupts. To have both, keep the git copy local and bridge it (`mundo: ponte`, `references/mundo.md`).
