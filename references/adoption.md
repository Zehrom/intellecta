> Read when **creating a new base or adopting an existing project** — presets, the scaffold/enrich split, and the full `.kb.yml` format. Referenced from `SKILL.md`.

# Adopting an existing project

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

## `.kb.yml` — format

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
world: local                # local | drive | ponte — where the base lives (references/mundo.md)
# drive: Shared drives/Team/kb   # the Google Drive folder, when world is drive or ponte
# Optional: routing rule between parallel bases
routing:
  promotes_to: ../docs-official
  rule: "drafts and strategy stay here; consolidated reference goes to the official base"
```

`.kb.yml` keys may be written in **English or Portuguese** — both are accepted and normalized (`name`/`nome`, `language`/`idioma`, `index`/`indice`, `structure`/`estrutura`, `role`/`papel`, `description`/`descricao`, `legacy_archive`/`arquivo_legado`, `html_artifacts`/`artefatos_html`, `default_temperature`/`temperatura_padrao`, `max_hot`/`max_quentes`, `world`/`mundo`; `drive` is the same in both).
