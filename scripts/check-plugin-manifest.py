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
  - skills/<nome>/SKILL.md existe, aponta para a raiz e repete name e description dela;
  - todo script citado nos hooks existe;
  - os escalares sem aspas do frontmatter dos SKILL.md sao YAML valido (": " ou " #"
    no meio derrubam o parser do Claude Code, que descarta o frontmatter inteiro).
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


def plain_scalar_errors(path: Path) -> list[str]:
    """Escalar YAML sem aspas nao pode ter ': ' nem ' #' no meio (vira mapa/comentario)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return [f"{path.relative_to(ROOT).as_posix()}: sem frontmatter"]
    head = lines[1:lines.index("---", 1)]
    out = []
    for n, line in enumerate(head, start=2):
        m = re.match(r"^\s*[\w.-]+:\s+(.+)$", line)
        if not m:
            continue
        value = m.group(1)
        if value[0] in "\"'|>[{":
            continue
        if ": " in value or " #" in value or value.endswith(":"):
            out.append(f"{path.relative_to(ROOT).as_posix()}:{n}: escalar sem aspas com ': ' ou ' #' "
                       "e YAML invalido (o Claude Code ignora o frontmatter)")
    return out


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

    # O plugin nomeia a skill pela pasta: a entrada fica em skills/<nome>/ e aponta para a raiz.
    entry_md = ROOT / "skills" / str(plugin.get("name")) / "SKILL.md"
    if not entry_md.is_file():
        errs.append(f"falta {entry_md.relative_to(ROOT).as_posix()} (sem ele a skill do plugin leva o nome da pasta do cache)")
    else:
        def fm(path: Path, key: str) -> str | None:
            mm = re.search(rf"^{key}:\s*(.+)$", path.read_text(encoding="utf-8"), re.M)
            return mm.group(1).strip() if mm else None
        for key in ("name", "description"):
            if fm(entry_md, key) != fm(ROOT / "SKILL.md", key):
                errs.append(f"{key} de skills/{plugin.get('name')}/SKILL.md difere do SKILL.md da raiz")
        if "${CLAUDE_PLUGIN_ROOT}/SKILL.md" not in entry_md.read_text(encoding="utf-8"):
            errs.append("a entrada do plugin nao aponta para ${CLAUDE_PLUGIN_ROOT}/SKILL.md")

    for md in (ROOT / "SKILL.md", entry_md):
        if md.is_file():
            errs += plain_scalar_errors(md)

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
