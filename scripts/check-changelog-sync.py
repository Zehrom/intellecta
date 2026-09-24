"""Confere se todas as traducoes do CHANGELOG tem a MESMA estrutura de secoes.

Uso:
    python scripts/check-changelog-sync.py

Mesma logica do check-readme-sync.py, adaptada ao changelog: como sao traducoes,
nao da para casar headings por texto (Adicionado/Added/Anadido). Em vez disso
compara a SEQUENCIA de niveis de heading (##, ###, ...) contra o CHANGELOG.md em
pt-BR, que e a referencia aqui (e o idioma original do arquivo, ao contrario das
READMEs onde o ingles e a referencia). Drift = numero/ordem de secoes diferente em
qualquer idioma, ou heading de versao (## [x.y.z]) que nao bate entre os arquivos.
Idioma novo entra em LANGS e passa a ser cobrado como os demais.

O que este check NAO cobre: deriva de CONTEUDO dentro de cada entrada. Duas
traducoes podem ter a mesma espinha de secoes e dizer coisas diferentes dentro
delas — isso continua sendo de quem edita.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
HEAD = re.compile(r"^(#{2,6})\s+(.+?)\s*$")
VERSION_HEAD = re.compile(r"^\[([^\]]+)\]")
# Referencia primeiro (pt-BR: idioma original deste arquivo); o resto e comparado
# contra ela.
LANGS = [("PT", "CHANGELOG.md"), ("EN", "CHANGELOG.en.md"), ("ES", "CHANGELOG.es.md")]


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


def version_key(level: int, text: str) -> str | None:
    """Para heading de nivel 2 tipo '[0.9.0] - 2026-09-24', a chave e '[0.9.0]'.

    Traducoes tem prosa diferente em ### (Adicionado/Added/Anadido), mas o numero
    de versao e a data do ## devem ser identicos em todo idioma — sao fatos, nao
    prosa. Comparar por essa chave pega o caso de alguem lancar uma versao numa
    traducao e esquecer as outras, que a comparacao por nivel sozinha nao pega.
    """
    if level != 2:
        return None
    m = VERSION_HEAD.match(text)
    if not m:
        return None
    key = m.group(1)
    # So compara quando parece numero de versao (semver). O sentinel de topo
    # ("Nao lancado"/"Unreleased"/"Sin publicar") e prosa traduzida de proposito
    # e nao entra nessa checagem — so a versao/data lancada e fato, nao prosa.
    return key if re.match(r"^\d", key) else None


def main() -> int:
    docs = []
    for tag, name in LANGS:
        path = ROOT / name
        if not path.exists():
            print(f"[changelog-sync] {name} nao existe — declarado em LANGS")
            return 1
        docs.append((tag, headings(path)))

    ref_tag, ref = docs[0]
    n = max(len(h) for _, h in docs)
    drift = any(len(h) != len(ref) for _, h in docs)

    print("[changelog-sync] " + " | ".join(f"{t} {len(h)} secoes" for t, h in docs))
    for i in range(n):
        cells, mark = [], ""
        for tag, h in docs:
            item = h[i] if i < len(h) else None
            cells.append((tag, item))
            if item is None:
                drift = True
                mark = "  <- DESALINHADO"
        base = cells[0][1]
        if not mark:
            if not (base and all(it and it[0] == base[0] for _, it in cells)):
                drift = True
                mark = "  <- nivel difere"
            else:
                base_key = version_key(*base)
                if base_key is not None:
                    keys = [version_key(*it) for _, it in cells]
                    if any(k != base_key for k in keys):
                        drift = True
                        mark = "  <- versao/data diverge"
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
