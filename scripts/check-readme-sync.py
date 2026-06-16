"""Confere se README.md (EN) e README.pt-BR.md tem a MESMA estrutura de secoes.

Uso:
    python scripts/check-readme-sync.py

Como sao traducoes, nao da para casar headings por texto. Em vez disso compara
a SEQUENCIA de niveis de heading (##, ###, ...) e mostra os pares lado a lado.
Drift = numero/ordem de secoes diferente entre as duas. Exit 1 em drift.

Pega o caso comum: alguem adiciona/remove uma secao numa README e esquece a outra.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
HEAD = re.compile(r"^(#{2,6})\s+(.+?)\s*$")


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
    en = headings(ROOT / "README.md")
    pt = headings(ROOT / "README.pt-BR.md")
    n = max(len(en), len(pt))
    drift = len(en) != len(pt)

    print(f"[readme-sync] EN {len(en)} secoes | PT {len(pt)} secoes")
    for i in range(n):
        e = en[i] if i < len(en) else None
        p = pt[i] if i < len(pt) else None
        el = ("  " * (e[0] - 2) + e[1]) if e else "(falta)"
        pl = ("  " * (p[0] - 2) + p[1]) if p else "(falta)"
        if not e or not p:
            drift = True
            mark = "  <- DESALINHADO"
        elif e[0] != p[0]:
            drift = True
            mark = "  <- nivel difere"
        else:
            mark = ""
        print(f"  {i + 1:>2}. EN: {el:<32} | PT: {pl}{mark}")

    if drift:
        print("DRIFT: as duas READMEs nao tem a mesma estrutura de secoes.")
        return 1
    print("OK: estrutura de secoes alinhada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
