"""Mede se o index-first ACHA a entrada certa — nao so se ele e barato.

Uso:
    python eval-kb.py <base> --scaffold      # cria eval/questions.md p/ a IA preencher
    python eval-kb.py <base>                 # monta a rodada -> eval/picks.json
    python eval-kb.py <base> --score         # pontua os picks e reporta acerto x custo
    python eval-kb.py <base> --score --json  # mesmo relatorio, legivel por maquina

Por que existe: `tokens-kb.py` mede o CUSTO do index-first assumindo que a entrada
certa foi encontrada — a "1 fria" do calculo e a entrada-alvo informada. A pergunta
que sustenta a tese ("o indice tinha sinal suficiente para levar ate la?") nunca era
testada. Uma base pode ser 85% mais barata e rotear errado metade das vezes.

O que se mede e ROTEAMENTO, nao qualidade de resposta: a IA ve apenas o indice + as
entradas quentes e diz qual entrada fria abriria; o script confere contra o gabarito
da pergunta. E auditavel (gabarito deterministico) e e exatamente o que o index-first
promete. Qualidade de resposta com auto-avaliacao seria vies, e nao se mede aqui.

Divisao de sempre: o script monta o experimento e faz a conta; a IA escreve as
perguntas e faz o roteamento. Le a base, nunca edita — so escreve dentro de eval/.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian",
                "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md"}


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


try:
    import tiktoken  # opcional — precisao maior se disponivel
    _enc = tiktoken.get_encoding("cl100k_base")

    def est_tokens(s: str) -> int:
        return len(_enc.encode(s or ""))

    TOKENIZER = "tiktoken/cl100k_base"
except Exception:
    def est_tokens(s: str) -> int:
        return max(0, round(len(s or "") / 4))

    TOKENIZER = "heuristica ~4 chars/token"

SCAFFOLD = """# Eval — perguntas de roteamento

Um bloco por pergunta. `q` e a pergunta como alguem faria de verdade; `entry` e a
entrada-gabarito, o caminho relativo do arquivo de onde a pergunta saiu.

Regras para escrever um conjunto que mede alguma coisa:

- **Uma entrada-gabarito por pergunta.** Se a resposta exige duas entradas, a pergunta
  nao serve para medir roteamento — ela mede sintese, que e outro teste.
- **Nao copie o titulo da entrada.** "Qual o TTL do cache?" mede o indice; "Fale sobre
  cache-redis.md" mede se voce sabe ler um nome de arquivo.
- **Use as palavras de quem pergunta**, nao as da entrada. O ponto cego que interessa
  e justamente vocabulario diferente para a mesma coisa.
- **Cubra as colecoes**, nao so as entradas faceis. Inclua de proposito coisas que voce
  suspeita que o indice descreve mal — e la que o teste paga.
- 15 a 30 perguntas ja dao sinal. Mais que isso so vale se a base for grande.

Versione este arquivo. Ele e o gabarito: se mudar junto com a base, a nota nao compara
com nada.

- q: <pergunta como alguem faria>
  entry: <colecao/arquivo.md>

- q: <outra pergunta>
  entry: <colecao/arquivo.md>
"""


def read_config(root: Path) -> dict:
    cfg = {"indice": "README.md"}
    aliases = {"index": "indice"}
    f = root / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            k, v = line.split(":", 1)
            cfg[aliases.get(k.strip(), k.strip())] = v.strip()
    return cfg


def split_body(raw: str) -> tuple[dict, str]:
    meta = {}
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if not m:
        return meta, raw
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, raw[m.end():]


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


def load_entries(root: Path, index_name: str) -> list[dict]:
    out = []
    for p in iter_md(root):
        rel = p.relative_to(root).as_posix()
        if rel.lower() == index_name.lower():
            continue
        raw = p.read_text(encoding="utf-8")
        meta, _ = split_body(raw)
        out.append({
            "rel": rel,
            "title": meta.get("title", p.stem),
            "hot": str(meta.get("temperatura", "")).lower() in {"quente", "hot"},
            "tokens": est_tokens(raw),
        })
    return out


def parse_questions(path: Path) -> list[dict]:
    """Blocos '- q: ...' seguidos de '  entry: ...'. Ignora o cabecalho e os exemplos."""
    qs, cur = [], None
    for raw in path.read_text(encoding="utf-8").splitlines():
        mq = re.match(r"^-\s+q:\s*(.+?)\s*$", raw)
        me = re.match(r"^\s+entry:\s*(.+?)\s*$", raw)
        if mq:
            cur = {"q": mq.group(1)}
        elif me and cur is not None:
            cur["gold"] = me.group(1)
            qs.append(cur)
            cur = None
    return [q for q in qs
            if not q["q"].startswith("<") and not q["gold"].startswith("<")]


def build(root: Path, cfg: dict) -> dict:
    index_name = str(cfg.get("indice", "README.md"))
    index_file = root / index_name
    if not index_file.exists():
        print(f"[eval] indice '{index_name}' nao existe na base.")
        raise SystemExit(1)
    qfile = root / "eval" / "questions.md"
    if not qfile.exists():
        print(f"[eval] sem conjunto de perguntas. Rode primeiro:\n"
              f"       python eval-kb.py {root} --scaffold")
        raise SystemExit(1)

    questions = parse_questions(qfile)
    if not questions:
        print(f"[eval] '{qfile.relative_to(root)}' ainda esta com os exemplos. "
              f"A IA precisa escrever as perguntas antes de medir.")
        raise SystemExit(1)

    entries = load_entries(root, index_name)
    by_rel = {e["rel"]: e for e in entries}
    unknown = sorted({q["gold"] for q in questions if q["gold"] not in by_rel})
    if unknown:
        print("[eval] gabarito aponta para entradas que nao existem:")
        for u in unknown:
            print(f"        - {u}")
        raise SystemExit(1)

    index_tokens = est_tokens(index_file.read_text(encoding="utf-8"))
    hot = [e for e in entries if e["hot"]]
    hot_tokens = sum(e["tokens"] for e in hot)
    all_tokens = sum(e["tokens"] for e in entries)

    return {
        "base": root.name,
        "gerado": date.today().isoformat(),
        "tokenizador": TOKENIZER,
        "indice": index_name,
        "indice_tokens": index_tokens,
        "quentes": [e["rel"] for e in hot],
        "quentes_tokens": hot_tokens,
        "entradas": len(entries),
        "entradas_tokens": all_tokens,
        "custo_dump": index_tokens + all_tokens,
        "custo_contexto_index_first": index_tokens + hot_tokens,
        "custo_por_entrada": {e["rel"]: e["tokens"] for e in entries},
        "perguntas": [{"id": i + 1, "q": q["q"], "gold": q["gold"], "pick": None}
                      for i, q in enumerate(questions)],
    }


def score(run: dict) -> dict:
    base_ctx = run["custo_contexto_index_first"]
    dump = run["custo_dump"]
    cost = run["custo_por_entrada"]
    hits, misses, unrouted, totals = 0, [], 0, []
    for q in run["perguntas"]:
        pick = q.get("pick")
        if pick in (None, "", "none", "sem-rota"):
            unrouted += 1
            misses.append({"id": q["id"], "q": q["q"], "gold": q["gold"], "pick": "(sem rota)"})
            totals.append(base_ctx)
            continue
        totals.append(base_ctx + cost.get(pick, 0))
        if pick == q["gold"]:
            hits += 1
        else:
            misses.append({"id": q["id"], "q": q["q"], "gold": q["gold"], "pick": pick})
    n = len(run["perguntas"])
    mean = round(sum(totals) / n) if n else 0
    return {
        "perguntas": n,
        "acertos": hits,
        "acerto_pct": round(100 * hits / n, 1) if n else 0.0,
        "sem_rota": unrouted,
        "custo_medio_index_first": mean,
        "custo_dump": dump,
        "economia_pct": round(100 * (1 - mean / dump), 1) if dump else 0.0,
        "falhas": misses,
    }


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    root = resolve_base(Path(args[0]) if args else Path.cwd())
    cfg = read_config(root)
    evald = root / "eval"
    run_file = evald / "run.json"
    picks_file = evald / "picks.json"

    if "--scaffold" in sys.argv:
        evald.mkdir(exist_ok=True)
        qfile = evald / "questions.md"
        if qfile.exists():
            print(f"[eval] '{qfile.relative_to(root)}' ja existe — nao sobrescrevo.")
            return 0
        qfile.write_text(SCAFFOLD, encoding="utf-8")
        print(f"[eval] criado {qfile.relative_to(root)} — a IA escreve as perguntas, "
              f"depois rode: python eval-kb.py {root}")
        return 0

    if "--score" in sys.argv:
        if not run_file.exists():
            print(f"[eval] sem '{run_file.relative_to(root)}'. Rode a montagem antes.")
            return 1
        run = json.loads(run_file.read_text(encoding="utf-8"))
        if not picks_file.exists():
            print(f"[eval] sem '{picks_file.relative_to(root)}'. Rode a montagem antes.")
            return 1
        picks = {r["id"]: r.get("pick")
                 for r in json.loads(picks_file.read_text(encoding="utf-8"))["respostas"]}
        for q in run["perguntas"]:
            q["pick"] = picks.get(q["id"])
        pending = [q["id"] for q in run["perguntas"] if q.get("pick") is None]
        if pending:
            print(f"[eval] {len(pending)} pergunta(s) sem 'pick' preenchido: "
                  f"{pending[:10]}{'…' if len(pending) > 10 else ''}")
            print("       A IA responde vendo SO o indice + as quentes, e grava o caminho "
                  "da entrada fria que abriria.")
            return 1
        r = score(run)
        if "--json" in sys.argv:
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0
        print(f"[eval] base '{run['base']}' | {r['perguntas']} perguntas | {run['tokenizador']}")
        print(f"  roteamento correto : {r['acertos']}/{r['perguntas']} ({r['acerto_pct']}%)"
              + (f"  · {r['sem_rota']} sem rota" if r["sem_rota"] else ""))
        print(f"  custo medio        : {r['custo_medio_index_first']} tok "
              f"(dump: {r['custo_dump']} tok)")
        print(f"  >> {r['acerto_pct']}% de acerto com {r['economia_pct']}% menos tokens "
              f"que carregar a base inteira")
        if r["falhas"]:
            print("\n  Falhas de roteamento — o indice descreve mal estas entradas:")
            for m in r["falhas"]:
                print(f"    #{m['id']} \"{m['q']}\"")
                print(f"        esperado: {m['gold']}")
                print(f"        escolhido: {m['pick']}")
            print("\n  Isto e defeito do INDICE, nao da base: a entrada existe e nao foi")
            print("  alcancada. Leve ao Curador — melhorar a linha do indice (ou o resumo")
            print("  da entrada) e a correcao, e a proxima rodada mede se resolveu.")
        return 0

    run = build(root, cfg)
    evald.mkdir(exist_ok=True)
    run_file.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    # Folha de respostas SEM gabarito: e este o arquivo que a IA abre. O gold fica so
    # no run.json, que ela nao le ate pontuar. Vazar o gabarito ao lado do campo a
    # preencher tornaria a medida inutil.
    picks_file.write_text(json.dumps(
        {"base": run["base"], "gerado": run["gerado"],
         "respostas": [{"id": q["id"], "q": q["q"], "pick": None} for q in run["perguntas"]]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[eval] base '{run['base']}' | {run['entradas']} entradas | {run['tokenizador']}")
    print(f"  indice ({run['indice']}): {run['indice_tokens']} tok")
    print(f"  quentes ({len(run['quentes'])}): {run['quentes_tokens']} tok")
    print(f"  {'-' * 46}")
    print(f"  contexto index-first (indice + quentes): {run['custo_contexto_index_first']} tok")
    print(f"  dump (indice + todas as entradas):       {run['custo_dump']} tok")
    print(f"\n  {len(run['perguntas'])} pergunta(s) em {picks_file.relative_to(root)}.")
    print("  Agora a IA roteia: para cada pergunta, lendo APENAS o indice e as entradas")
    print("  quentes, grave em 'pick' o caminho da entrada fria que abriria (ou \"none\"")
    print("  se o indice nao levar a lugar nenhum).")
    print(f"  NAO abra {run_file.relative_to(root)} nem eval/questions.md ate pontuar —")
    print("  o gabarito esta nos dois, e ve-lo antes de escolher zera a medida.")
    print(f"  Depois: python eval-kb.py {root} --score")
    return 0


if __name__ == "__main__":
    sys.exit(main())
