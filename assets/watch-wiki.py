"""Observa uma base de conhecimento e regenera a wiki a cada alteracao em .md / .kb.yml.

Uso:
    python watch-wiki.py <caminho-da-base>   # default: diretorio atual

Polling leve (1s), sem dependencias externas. Chama build-wiki.py a cada mudanca.
Ctrl+C para parar. Ideal deixar rodando num terminal enquanto edita a base.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
BUILD = SKILL_DIR / "build-wiki.py"
EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval"}
EXCLUDE_FILES = {"log.md"}
INTERVAL = 1.0


def snapshot(root: Path) -> dict:
    sig = {}
    for path in root.rglob("*.md"):
        if set(path.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if path.name.lower() in EXCLUDE_FILES:
            continue
        try:
            sig[str(path)] = path.stat().st_mtime
        except OSError:
            pass
    kb = root / ".kb.yml"
    if kb.exists():
        sig[str(kb)] = kb.stat().st_mtime
    return sig


def build(root: Path) -> None:
    subprocess.run([sys.executable, str(BUILD), str(root)], check=False)


def main() -> None:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    print(f"[knowledge] observando {root} (Ctrl+C para parar)")
    build(root)
    last = snapshot(root)
    try:
        while True:
            time.sleep(INTERVAL)
            now = snapshot(root)
            if now != last:
                changed = len(set(now) ^ set(last)) or sum(
                    1 for k in now if now[k] != last.get(k)
                )
                print(f"[knowledge] {changed} mudanca(s) -> regenerando a wiki")
                build(root)
                last = now
    except KeyboardInterrupt:
        print("\n[knowledge] watcher parado.")


if __name__ == "__main__":
    main()
