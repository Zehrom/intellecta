> Read when a base should **live in Google Drive**, be **mirrored** between the project and Drive, or **move** between the two — or when `.kb.yml` declares `mundo: drive` / `mundo: ponte`. Referenced from `SKILL.md`.

# Where the base lives — `mundo`

A base has a **world** (`mundo`): where its source of truth lives. It is declared in
`.kb.yml` and every Intellecta script honors it.

| `mundo` | Source of truth | What sits in the project folder |
| --- | --- | --- |
| `local` (default) | the project folder | the whole base, as always |
| `drive` | a Google Drive folder | only `.kb.yml` — a **pointer** |
| `ponte` (`bridge`) | both, reconciled | a full copy, synced with the Drive copy |

```yaml
mundo: ponte                           # local | drive | ponte   (alias: world, bridge)
drive: Drives compartilhados/Time/kb   # where in Google Drive
```

**Drive is a folder, not an API.** Google Drive for desktop already syncs; Intellecta only
needs to find the folder. No OAuth, no SDK, still stdlib only. Any synced folder works the
same way with an absolute path (OneDrive, Dropbox, a NAS).

## `drive:` is portable

Write the path as you see it, starting at the Drive's top level — `Meu Drive/Projetos/kb`,
`Shared drives/Team/kb`. It resolves on every machine: whichever drive letter Drive for
desktop mounted, mirror mode (`~/My Drive`), macOS (`~/Library/CloudStorage/GoogleDrive-*`),
and the Drive's UI language — `My Drive` / `Meu Drive` / `Mi unidad` and `Shared drives` /
`Drives compartilhados` / `Unidades compartidas` are interchangeable. Pass an absolute path
to `--drive` and it is stored in this portable form when it is inside a detected Drive.
Drive somewhere unusual (Linux, rclone) → set `INTELLECTA_DRIVE=<drive root>`.

## Commands — `assets/mundo-kb.py`

Dry-run by default; `--write` applies. Always show the dry-run to the user first.

```bash
python <skill>/assets/mundo-kb.py <base>                          # status (in ponte: what a sync would do)
python <skill>/assets/mundo-kb.py <base> --where                  # the real path of the entries
python <skill>/assets/mundo-kb.py <base> --to ponte --drive "Meu Drive/Projetos/kb"
python <skill>/assets/mundo-kb.py <base> --sync [--prefer local|drive] [--force]
```

`--to` moves between any two worlds, both ways:

| From → to | What happens |
| --- | --- |
| local → ponte | copies the base to Drive; both `.kb.yml` get `mundo: ponte` |
| local → drive | same copy, then the local folder becomes the pointer — each file leaves only after its copy in Drive is checked byte-for-byte |
| ponte → drive | syncs (must come out clean), then cuts the local copy as above |
| ponte → local | syncs, then stops syncing; the Drive copy stays where it is |
| drive → ponte | pulls the base into the project; sync from then on |
| drive → local | pulls the base into the project; the Drive copy is left **untouched** |
| *(no base)* → drive | **connects** a project to a base already in Drive: writes the pointer, copies nothing |

Refusals, by design: a destination in Drive that has files but is not an Intellecta base; a
base folder that is the root of a code project (`package.json`, `pyproject.toml`, …) — the
bridge would carry the code along, so move the base to a subfolder first; a destination
inside the base (or the reverse).

## How the bridge syncs

Three-way, against the state of the last run (kept per machine in `<base>/.kb-ponte/`,
which ignores itself in git):

- **Changed on one side** → copied to the other.
- **Changed on both** → **conflict**: neither side is overwritten; the report prints both
  paths. Make them equal (that is the agent's job: read both, merge the meaning, ask when
  it is a real disagreement) and sync again — or decide wholesale with `--prefer local|drive`.
- **`log.md`** is append-only, so both sides' lines are merged instead of conflicting.
- **Deleted on one side** → the other side's copy moves to `.kb-ponte/lixeira/<stamp>/`.
  Nothing is ever removed outright.
- **Guards**: a side that is empty but used to have files (Drive not mounted, no access)
  aborts the whole run; deleting more than 25% of the tracked files in one go aborts unless
  `--force`. An unreadable file (online-only while offline) is skipped, never treated as deleted.
- **Never travels**: the generated wiki folder, `.git`, `.kb-ponte/`, OS/Drive litter
  (`desktop.ini`, `.DS_Store`, `~$*`), and Google-native shortcuts (`.gdoc`, `.gsheet`, …).
- A file whose size and mtime match the last run is not re-read — on Drive's streaming mode
  that is the difference between a sync and downloading the whole base.

**When it runs:** the Curador's `SessionStart` hook syncs before the reminder, and, when any
base is in `ponte`, the Curador also installs a `SessionEnd` hook that syncs on exit — so what
the agent wrote reaches Drive without depending on anyone remembering. Re-run the Curador
(`curador-kb.py <project> --write`) after entering `ponte` to get the second hook. Mid-session,
after writing to a bridged base, `--sync --write` publishes right away.

## Working in each world

- **`drive`** — the project folder holds only `.kb.yml`. **Read and write entries at the
  real path** (`--where`, also printed by the session-start hook), never in the pointer
  folder. Every script accepts the pointer and follows it: lint, build, tokens, eval,
  frontmatter, Curador dossier, MCP. The **wiki is built into the pointer folder**, not into
  Drive — a build rewrites hundreds of files and each would become an upload (and a
  conflict, with two people building); `llms.txt` stays next to the entries. Drive does not
  merge simultaneous edits — it keeps both and numbers one (`entry (1).md`); `lint-kb.py`
  warns about such copies, and the fix is to merge them by hand.
- **`ponte`** — work on the local copy, which is the one in git. The Drive copy is for the
  people who are not in the repo; they edit there, and the next sync brings it back.
- **`local`** — nothing changes. `drive:` may stay in `.kb.yml`; it is ignored.

## Git and Drive

- **Never put a `.git` folder inside Drive** — Drive syncs it file by file and corrupts it.
  `ponte` is the way to have both: git history on the local copy, Drive for the team.
- In `drive`, the pointer `.kb.yml` goes into the project's git like any config, so the
  whole team resolves the same base; `mundo` is a project decision, not a per-person one.
- The wiki folder in the pointer is a build artifact — keep it ignored, as usual.
