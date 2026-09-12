"""Confere se todas as traducoes do README tem a MESMA estrutura de secoes.

Uso:
    python scripts/check-readme-sync.py

Como sao traducoes, nao da para casar headings por texto. Em vez disso compara a
SEQUENCIA de niveis de heading (##, ###, ...) contra o README ingles, que e a
referencia. Drift = numero/ordem de secoes diferente em qualquer idioma. Exit 1.

Pega o caso comum: alguem adiciona/remove uma secao numa README e esquece as outras.
Idioma novo entra em LANGS e passa a ser cobrado como os demais.

O que este check NAO cobre: deriva de CONTEUDO. Duas traducoes podem ter a mesma
espinha de secoes e dizer coisas diferentes dentro delas — isso continua sendo de
quem edita.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
HEAD = re.compile(r"^(#{2,6})\s+(.+?)\s*$")
# Referencia primeiro; o resto e comparado contra ela.
LANGS = [("EN", "README.md"), ("PT", "README.pt-BR.md"), ("ES", "README.es.md")]


def headings(path: Path) -> list:
    out = []
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEAD.match(line)
        if m:
            out.append((len(m.group(1)), m.group(2)))
    return out


def main() -> int:
    docs = []
    for tag, name in LANGS:
        path = ROOT / name
        if not path.exists():
            print(f"[readme-sync] {name} nao existe — declarado em LANGS")
            return 1
        docs.append((tag, headings(path)))

    ref_tag, ref = docs[0]
    n = max(len(h) for _, h in docs)
    drift = any(len(h) != len(ref) for _, h in docs)

    print("[readme-sync] " + " | ".join(f"{t} {len(h)} secoes" for t, h in docs))
    for i in range(n):
        cells, mark = [], ""
        for tag, h in docs:
            item = h[i] if i < len(h) else None
            cells.append((tag, item))
            if item is None:
                drift = True
                mark = "  <- DESALINHADO"
        base = cells[0][1]
        if not (base and all(it and it[0] == base[0] for _, it in cells)) and not mark:
            drift = True
            mark = "  <- nivel difere"
        line = " | ".join(
            f"{tag}: " + (("  " * (it[0] - 2) + it[1]).ljust(30) if it else "(falta)".ljust(30))
            for tag, it in cells)
        print(f"  {i + 1:>2}. {line}{mark}")

    if drift:
        print("")
        print(f"DRIFT: a espinha de secoes diverge de {ref_tag}. Alinhe antes de commitar.")
        return 1
    print("OK: estrutura de secoes alinhada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
