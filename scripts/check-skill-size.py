"""Confere se o corpo do SKILL.md cabe no orcamento da divulgacao progressiva.

Uso:
    python scripts/check-skill-size.py

O padrao Agent Skills carrega `name` + `description` no system prompt de TODA
sessao, e o corpo do SKILL.md inteiro assim que a skill dispara. A recomendacao
e manter o corpo abaixo de ~5k tokens e empurrar o resto para `references/`,
lidos sob demanda. Este check existe porque o corpo passou de 5k sem ninguem
perceber: cada secao nova parecia barata sozinha.

Se falhar, a correcao NAO e cortar conteudo — e mover a secao para
`references/<tema>.md` e deixar no corpo um resumo curto mais o ponteiro.
Estimativa de tokens: caracteres / 4 (aproximacao boa o suficiente p/ um teto).
"""
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
BUDGET = 5000           # tokens — recomendacao do padrao Agent Skills
WARN_AT = 0.85          # avisa a partir de 85% do teto
CHARS_PER_TOKEN = 4
DESC_BUDGET = 1024      # a description vai no system prompt de toda sessao


def main() -> int:
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    tokens = len(text) // CHARS_PER_TOKEN

    refs = sorted((ROOT / "references").glob("*.md"))
    print(f"[skill-size] SKILL.md ~{tokens} tokens (teto {BUDGET})")
    for f in refs:
        n = len(f.read_text(encoding="utf-8")) // CHARS_PER_TOKEN
        print(f"             references/{f.name:<20} ~{n} tokens (sob demanda)")

    # a description e o gatilho: fica no contexto sempre, custe o que custar
    desc = ""
    if text.startswith("---"):
        fm = text.split("---", 2)[1]
        for line in fm.splitlines():
            if line.startswith("description:"):
                desc = line.split(":", 1)[1].strip()
    if desc and len(desc) > DESC_BUDGET:
        print(f"FALHOU: description com {len(desc)} chars (max {DESC_BUDGET}).")
        return 1

    if tokens > BUDGET:
        excess = round((tokens / BUDGET - 1) * 100)
        print(f"FALHOU: corpo {excess}% acima do teto. Mova uma secao para "
              f"references/ e deixe um ponteiro no lugar.")
        return 1
    if tokens > BUDGET * WARN_AT:
        print(f"AVISO: {round(tokens / BUDGET * 100)}% do teto — proxima secao ja nao cabe.")
    print("OK: corpo dentro do orcamento.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
