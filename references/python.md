> Read **before the first script of a session** (any `python <skill>/assets/...`), or when a script or the Curador hook fails because Python is missing. Referenced from `SKILL.md`.

# Python — check, offer, never install silently

Every script in `assets/` needs **Python 3.10+**, stdlib only (no `pip install`). The
skill itself does not: reading the index, opening entries and writing notes is the agent's
work. Without Python you lose the wiki, the linter, the frontmatter normalizer, the
Curador dossier and hook, `mundo` sync and the MCP server — not the base.

## 1. Detect

Run, in order, until one prints `Python 3.x` with x ≥ 10:

| OS | Commands |
| --- | --- |
| Windows | `python --version`, then `py -3 --version` |
| macOS / Linux | `python3 --version`, then `python --version` |

**Windows trap:** `python` may resolve to the Microsoft Store stub
(`...\WindowsApps\python.exe`). It exists on the PATH but prints *"Python was not found"*
and exits 9009. That counts as **absent** — judge by the printed version, not by the
command existing.

If only `py -3` (or only `python3`) works, use it in place of `python` for every command
in this session. No install needed.

## 2. Offer — the user decides

Installing software on the user's machine is theirs to approve. Say, in one short message:
Python is missing, what stops working without it, and the exact command. Run it **only after
an explicit yes**; never as a side effect of another task.

| OS | Command |
| --- | --- |
| Windows | `winget install --id Python.Python.3.12 -e --source winget --scope user` |
| macOS | `brew install python@3.12` |
| Linux | `sudo apt install python3` (or `dnf`/`pacman`) — needs `sudo`: give the command, the user runs it |

`--scope user` installs for the current user only: no admin prompt. If `winget` is missing
(old Windows), point to the python.org installer with *"Add python.exe to PATH"* ticked.

## 3. After installing

The PATH only refreshes in **new** processes. For the rest of this session call the
interpreter by its full path — on Windows, per-user:
`%LOCALAPPDATA%\Programs\Python\Python312\python.exe` (macOS Homebrew:
`$(brew --prefix)/bin/python3`). Tell the user to restart Claude Code (or the terminal) so
plain `python` works and the Curador hook starts running. Confirm with step 1.

## If the user declines

Carry on agent-only: index-first query, capture with frontmatter written by hand, index
kept by hand. Do not run or install anything that calls a script. Mention once, not every
session, what is being skipped.
