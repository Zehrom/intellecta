"""Monta o pacote do Intellecta para o diretorio de plugins da OpenAI (ChatGPT + Codex).

Uso:
    python scripts/build-openai-package.py            # grava dist/intellecta-openai-<versao>.zip
    python scripts/build-openai-package.py --check    # so valida (CI): monta em memoria, nao grava

Por que um pacote separado do plugin do Claude Code:
  - o diretorio publico da OpenAI recusa plugin com hooks de ciclo de vida, entao o ZIP vai
    sem hooks/ (o Curador continua valendo pelo contrato no AGENTS.md);
  - la a skill nao tem ${CLAUDE_PLUGIN_ROOT}: em vez da entrada que aponta para a raiz, a
    skill inteira (SKILL.md, references/, assets/, agents/) vai dentro de skills/intellecta/,
    e os caminhos relativos do SKILL.md continuam valendo;
  - o manifesto e o formato portavel (plugin.json na raiz do ZIP, com
    extensions.com.openai.interface), mantido em packaging/openai/plugin.json.

Checa: manifesto x VERSION e x .claude-plugin/plugin.json, limites de tamanho dos campos de
interface, icone presente, skill com name igual a pasta, todo references/ e assets/ citado
no SKILL.md presente no pacote, e nada de hooks nem manifesto do Claude no ZIP.
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "packaging" / "openai" / "plugin.json"
SKILL_DIRS = ("references", "assets", "agents")
TOP_FILES = ("README.md", "LICENSE", "NOTICE")
SKIP = {"__pycache__", ".DS_Store", "Thumbs.db"}
LIMITS = {"displayName": 30, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
FORBIDDEN = ("hooks/", ".claude-plugin/", ".codex-plugin/")
MAX_ZIP = 50 * 1024 * 1024


def files_under(base: Path):
    for p in sorted(base.rglob("*")):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP) and p.suffix != ".pyc":
            yield p


def plan(manifest: dict) -> dict[str, Path]:
    """arcname -> arquivo de origem."""
    out: dict[str, Path] = {}
    name = manifest["name"]
    out[f"skills/{name}/SKILL.md"] = ROOT / "SKILL.md"
    for d in SKILL_DIRS:
        for p in files_under(ROOT / d):
            out[f"skills/{name}/{p.relative_to(ROOT).as_posix()}"] = p
    for f in TOP_FILES:
        out[f] = ROOT / f
    iface = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    for key in ("composerIcon", "composerIconDark", "logo", "logoDark"):
        rel = iface.get(key)
        if rel:
            out[rel.removeprefix("./")] = ROOT / rel.removeprefix("./")
    return out


def check(manifest: dict, files: dict[str, Path]) -> list[str]:
    errs: list[str] = []
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    claude = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    name = manifest.get("name", "")
    if manifest.get("version") != version:
        errs.append(f"packaging/openai/plugin.json version {manifest.get('version')!r} != VERSION {version!r}")
    if name != claude.get("name"):
        errs.append(f"name {name!r} != plugin do Claude {claude.get('name')!r}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errs.append(f"name {name!r} precisa ser kebab-case, ate 64")
    if len(manifest.get("keywords", [])) > 25:
        errs.append("mais de 25 keywords")
    iface = manifest.get("extensions", {}).get("com.openai", {}).get("interface")
    if not iface:
        errs.append("falta extensions.com.openai.interface")
        iface = {}
    for key in ("displayName", "shortDescription", "longDescription", "developerName", "category"):
        if not iface.get(key):
            errs.append(f"interface.{key} vazio")
    for key, lim in LIMITS.items():
        if len(iface.get(key, "")) > lim:
            errs.append(f"interface.{key} com {len(iface[key])} chars (max {lim})")
    caps = iface.get("capabilities", [])
    if len(caps) > 20 or any(len(c) > 120 for c in caps):
        errs.append("capabilities: ate 20 itens de ate 120 chars")
    for key in ("composerIcon", "logo"):
        rel = iface.get(key, "")
        if not rel.startswith("./"):
            errs.append(f"interface.{key} deve ser caminho relativo comecando com ./")
    for arc, src in files.items():
        if not src.is_file():
            errs.append(f"falta {src.relative_to(ROOT).as_posix()} (vai como {arc})")
        if arc.startswith(FORBIDDEN):
            errs.append(f"{arc} nao pode ir no pacote da OpenAI")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"^name:\s*(\S+)", skill, re.M)
    if not m or m.group(1) != name:
        errs.append(f"SKILL.md name {m.group(1) if m else None!r} != pasta skills/{name}")
    for rel in sorted(set(re.findall(r"\b((?:references|assets)/[\w./-]+\.\w+)", skill))):
        if f"skills/{name}/{rel}" not in files:
            errs.append(f"SKILL.md cita {rel}, que nao vai no pacote")
    return errs


def build(files: dict[str, Path], manifest: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("plugin.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for arc, src in sorted(files.items()):
            z.write(src, arc)
    return buf.getvalue()


def main(argv: list[str]) -> int:
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERRO: {MANIFEST.relative_to(ROOT).as_posix()} ilegivel: {e}")
        return 1
    files = plan(manifest)
    errs = check(manifest, files)
    for e in errs:
        print(f"ERRO: {e}")
    if errs:
        return 1
    data = build(files, manifest)
    if len(data) > MAX_ZIP:
        print(f"ERRO: ZIP com {len(data)} bytes (max {MAX_ZIP})")
        return 1
    size = f"{len(data) / 1024:.0f} KiB, {len(files) + 1} arquivos"
    if "--check" in argv:
        print(f"OK: pacote OpenAI {manifest['name']} {manifest['version']} valido ({size}); nada gravado.")
        return 0
    out = ROOT / "dist" / f"{manifest['name']}-openai-{manifest['version']}.zip"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    print(f"OK: {out.relative_to(ROOT).as_posix()} ({size}).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
