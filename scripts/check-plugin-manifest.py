"""Confere o empacotamento de plugin do Claude Code contra o resto do repo.

Uso:
    python scripts/check-plugin-manifest.py

O repo e ao mesmo tempo a skill (SKILL.md na raiz) e um plugin com marketplace
proprio (.claude-plugin/). A versao do plugin decide a pasta do cache de quem
instala, entao ela tem que andar junto com o VERSION (fonte unica). Checa:
  - plugin.json, marketplace.json e hooks/hooks.json sao JSON validos;
  - plugin.json.version == VERSION;
  - o marketplace lista o plugin pelo mesmo nome, com source "./";
  - o name do frontmatter do SKILL.md e o do plugin batem;
  - todo script citado nos hooks existe.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def main() -> int:
    errs: list[str] = []
    try:
        plugin = load(".claude-plugin/plugin.json")
        market = load(".claude-plugin/marketplace.json")
        hooks = load("hooks/hooks.json")
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERRO: manifesto ilegivel: {e}")
        return 1

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if plugin.get("version") != version:
        errs.append(f"plugin.json version {plugin.get('version')!r} != VERSION {version!r}")

    entry = next((p for p in market.get("plugins", []) if p.get("name") == plugin.get("name")), None)
    if entry is None:
        errs.append(f"marketplace.json nao lista o plugin {plugin.get('name')!r}")
    elif entry.get("source") not in ("./", "."):
        errs.append(f"marketplace.json: source do plugin e {entry.get('source')!r}, esperado './'")

    m = re.search(r"^name:\s*(\S+)", (ROOT / "SKILL.md").read_text(encoding="utf-8"), re.M)
    if not m or m.group(1) != plugin.get("name"):
        errs.append(f"SKILL.md name {m.group(1) if m else None!r} != plugin {plugin.get('name')!r}")

    for groups in hooks.get("hooks", {}).values():
        for g in groups:
            for h in g.get("hooks", []):
                for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", h.get("command", "")):
                    if not (ROOT / rel).is_file():
                        errs.append(f"hooks.json cita {rel}, que nao existe")

    for e in errs:
        print(f"ERRO: {e}")
    if errs:
        return 1
    print(f"OK: plugin {plugin['name']} {version} coerente com VERSION, marketplace, SKILL.md e hooks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
