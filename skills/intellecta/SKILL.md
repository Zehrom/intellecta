---
name: intellecta
description: Creates, adopts, queries, and maintains local Markdown-first knowledge bases, configurable per project via .kb.yml. Replaces RAG locally by reading the index and opening only the relevant entry, minimizing tokens. Use when the user asks for a knowledge base, KB, wiki, living documentation, to record/query project knowledge, consolidate sources, decisions, learnings, open questions, procedures, or organize acquired knowledge into searchable Markdown files. Also runs Curador — Intellecta's curation — for conversational semantic tidy-up (finds duplicates, mislocated entries, missing links, and index drift, reorganizing the base with you in the loop) and the persistence contract that wires a project's CLAUDE.md/AGENTS.md and a SessionStart hook so durable knowledge always lands in the base instead of only in native memory.
metadata:
  internal: true
---

# Intellecta (plugin entry point)

The full skill lives at the plugin root. Before doing anything else, read
`${CLAUDE_PLUGIN_ROOT}/SKILL.md` and follow it. Every path it gives (`references/...`,
`assets/...`, `<skill>/...`) is relative to `${CLAUDE_PLUGIN_ROOT}`. If that variable is
not expanded (an agent other than Claude Code), the plugin root is two folders above this
file: `../../SKILL.md`.

<!-- Why this file exists: a Claude Code plugin names a skill after its folder. Loaded from
the root, the skill was called after the cache folder (`intellecta:0-11-0`). This entry point
gives it a stable name, `intellecta:intellecta`. Keep `name` and `description` identical to
the root SKILL.md — scripts/check-plugin-manifest.py enforces it. `metadata.internal` hides it
from `npx skills`, which installs the root SKILL.md instead. -->
