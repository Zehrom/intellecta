"""Smoke test do build-wiki.py sobre uma base-fixture gerada em tempo real.

Valida o contrato dos artefatos derivados — sem depender de uma base real:
  - o indice (README.md) NAO entra como entrada (nao infla total/grafo);
  - KB_STATS.total casa com o numero de .md de conteudo;
  - rag-index.jsonl tem uma linha por entrada;
  - backlinks resolvem (links_to/cited_by) e a contagem de orfas bate;
  - llms.txt e search-index.js sao gerados.

Uso:  python tests/test-build-wiki.py   (exit 0 = passou, 1 = falhou)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BUILD = Path(__file__).resolve().parent.parent / "assets" / "build-wiki.py"

FIXTURE = {
    ".kb.yml": "nome: fixture\nidioma: pt-BR\n",
    "README.md": "# Indice\n\nBase de teste.\n\n- [[a-decision]]\n- [[b-decision]]\n",
    # quente, linka b (markdown .md) -> b deixa de ser orfa
    "decisoes/a-decision.md": (
        "---\ntemperatura: quente\nupdated: 2026-06-01\n---\n"
        "# A decision\n\nCorpo com **negrito**, `code` e veja [B](b-decision.md).\n"
    ),
    # fria, sem links de/para (alvo de pior caso para a economia index-first)
    "decisoes/b-decision.md": (
        "---\nupdated: 2026-06-02\n---\n# B decision\n\nCorpo isolado.\n"
    ),
    # linka b por WIKILINK de slug ([[b-decision]], nao [[decisoes/b-decision]]):
    # e a forma dominante numa base real, e era justamente a que o build ignorava.
    # O [[fantasma]] nao resolve e deve ser simplesmente descartado, sem quebrar.
    "conceitos/c-concept.md": (
        "---\nupdated: 2026-06-04\n---\n# C concept\n\nVeja [[b-decision]] e [[fantasma]].\n"
    ),
    # orfa de verdade: ninguem linka e ela nao linka ninguem
    "conceitos/lonely.md": (
        "---\nupdated: 2026-06-03\n---\n# Lonely\n\nSem vinculos.\n"
    ),
}
CONTENT_ENTRIES = 4  # a-decision, b-decision, c-concept, lonely (README e indice, nao conta)

failures = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global failures
    if not cond:
        failures += 1
    print(f"  {'ok  ' if cond else 'FAIL'} {label}" + (f" — {detail}" if detail and not cond else ""))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, body in FIXTURE.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")

        proc = subprocess.run(
            [sys.executable, str(BUILD), str(root)],
            capture_output=True, text=True, encoding="utf-8",
        )
        print("[test] build-wiki.py")
        check("build sai com 0", proc.returncode == 0, proc.stderr.strip())
        if proc.returncode != 0:
            print(proc.stderr)
            return 1

        index_js = root / "wiki" / "data" / "search-index.js"
        check("search-index.js existe", index_js.exists())
        check("llms.txt existe", (root / "llms.txt").exists())
        rag = root / "wiki" / "data" / "rag-index.jsonl"
        check("rag-index.jsonl existe", rag.exists())
        if not (index_js.exists() and rag.exists()):
            return 1

        txt = index_js.read_text(encoding="utf-8")
        idx = json.loads(re.search(r"window\.KNOWLEDGE_INDEX = (\[.*?\]);\nwindow\.KB_STATS", txt, re.S).group(1))
        stats = json.loads(re.search(r"window\.KB_STATS = (\{.*\});", txt).group(1))

        sources = [e["source"] for e in idx]
        check("README fora das entradas",
              all("readme" not in s.lower() for s in sources), str(sources))
        check(f"total == {CONTENT_ENTRIES} entradas de conteudo",
              stats["total"] == CONTENT_ENTRIES, f"total={stats['total']}")
        check("KB_STATS carimba skill_version", bool(stats.get("skill_version")))
        check("economia index-first calculada", stats.get("saving_pct", 0) > 0,
              f"saving_pct={stats.get('saving_pct')}")

        rag_lines = [l for l in rag.read_text(encoding="utf-8").splitlines() if l.strip()]
        check("rag-index: 1 linha por entrada", len(rag_lines) == CONTENT_ENTRIES,
              f"linhas={len(rag_lines)}")

        by_id = {e["id"]: e for e in idx}
        a = by_id.get("decisoes/a-decision")
        b = by_id.get("decisoes/b-decision")
        check("backlink: a-decision linka b-decision",
              a is not None and "decisoes/b-decision" in a.get("links_to", []))
        check("backlink reverso: b-decision citada por a-decision",
              b is not None and "decisoes/a-decision" in b.get("cited_by", []))

        c = by_id.get("conceitos/c-concept")
        check("wikilink de slug resolve: c-concept linka b-decision",
              c is not None and "decisoes/b-decision" in c.get("links_to", []),
              str(c.get("links_to") if c else None))
        check("wikilink sem destino e descartado, nao quebra",
              c is not None and len(c.get("links_to", [])) == 1,
              str(c.get("links_to") if c else None))
        check("backlink reverso por wikilink: b-decision citada por c-concept",
              b is not None and "conceitos/c-concept" in b.get("cited_by", []),
              str(b.get("cited_by") if b else None))

        # Orfa = sem links de/para. Apenas 'lonely' deve qualificar.
        orphans = [e["id"] for e in idx
                   if not e.get("links_to") and not e.get("cited_by")]
        check("exatamente 1 orfa (lonely)",
              orphans == ["conceitos/lonely"], str(orphans))

    print(f"\n[test] {failures} falha(s)" if failures else "\n[test] tudo verde ✓")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
