"""Intellecta — dossie semantico para arrumacao conversada da base.

Uso:
    python intellecta-kb.py <caminho-da-base>            # dossie em Markdown (stdout)
    python intellecta-kb.py <caminho-da-base> --json     # mesmo dossie em JSON
    python intellecta-kb.py <caminho-da-base> --dup 0.5 --link 0.2 --top 3

Papel no fluxo: este script NAO arruma a base. Ele e o esqueleto deterministico —
le tudo uma vez e entrega a IA um SHORTLIST barato de candidatos (pre-filtro
lexical TF-IDF, sem embeddings, sem rede, stdlib puro), para que a IA leia so as
entradas sinalizadas e aplique o julgamento semantico de verdade, conversando com
o usuario antes de tocar em arquivo. Le, nunca edita.

Sinais gerados:
  - duplicatas    : pares quase-iguais (candidatos a fundir).
  - mal_alocadas  : entrada mais parecida com OUTRA colecao que com a sua.
  - links         : pares semanticamente proximos ainda sem link entre si.
  - temperatura   : quente/fria por FUNCAO (`guia: true`), nao por centralidade.
  - guias         : hubs nao declarados (out-degree > in-degree), p/ marcar `guia`.
  - ciclo_de_vida : status que destoa dos sinais (rascunho citado/robusto; 'a validar' velho).
  - contradicoes  : pares proximos que se contradizem (valor divergente, polaridade
                    oposta, decisoes vivas concorrentes) — com os DOIS trechos citados.
  - deriva_indice : entradas ausentes do indice (README).
  - grafo         : so quando `.kb.yml` declara o bloco `graphify` — le o graph.json
                    como INSUMO (nunca fonte da verdade) e traduz na borda: censo de
                    entidades nao declaradas, fontes que sumiram, arestas INFERRED
                    viradas pergunta. Ver references/graphify.md.
"""
from __future__ import annotations

import json
import math
import posixpath
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows (cp1252) nao quebra

EXCLUDE_DIRS = {"wiki", "docs", "scripts", ".git", "node_modules", ".obsidian", "assets", "raw", "eval", ".kb-ponte"}
EXCLUDE_FILES = {"log.md", "claude.md"}


def resolve_base(root: Path) -> Path:
    """Base em mundo drive: segue o ponteiro .kb.yml ate a pasta no Drive (mundo-kb.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mundo_kb", Path(__file__).resolve().parent / "mundo-kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.resolve_base(root)


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#?\s]+\.md)")
# [[alvo]], [[alvo|rotulo]], [[alvo#ancora]] — so o alvo interessa.
WIKILINK_RE = re.compile(r"\[\[\s*([^\]|#\n]+?)\s*(?:[|#][^\]]*)?\]\]")
FENCE_RE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")
WORD_RE = re.compile(r"[a-z0-9]{3,}")
# stopwords minimas PT+EN — ruido que nao carrega tema
STOP = set("""
a o e de da do das dos um uma uns umas para por com sem que se na no nas nos ao aos
as os em ser ter como mais mas ou seu sua seus suas este esta isso aquele entre sobre
the and for with that this from are was were has have had not you your into out per
""".split())

DEFAULTS = {"dup": 0.45, "link": 0.18, "margin": 0.08, "top": 3, "contra": 0.28}

# --- sinais de contradicao (pre-filtro lexical; o juizo e da IA) ---------------
# Negacao/reversao: se um lado nega perto de um termo saliente e o outro afirma.
NEG = set("""
nao nunca jamais sem nenhum nenhuma evitar evite evitamos deixou descontinuado
descontinuada obsoleto obsoleta abandonado abandonada proibido proibida revogada
not never dont doesnt didnt avoid avoided deprecated dropped removed stop stopped
""".split())
# Numeros/versoes citados (para achar o MESMO termo com valores diferentes).
NUM_RE = re.compile(r"\b\d+(?:\.\d+)*\b")
# Datas — nao contam como valor divergente (todo doc tem uma).
DATEISH_RE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?;:])\s+|\n")
DECISION_HINTS = ("decis", "decision", "adr")


def build_link_index(entries: list[dict]) -> dict:
    """Chave normalizada -> caminho relativo, para resolver `[[alvo]]`.

    Aceita id completo (`colecao/slug`), caminho relativo (com ou sem `.md`) e
    slug final. O slug final e a forma dominante numa base real —
    `[[fim-de-turno]]`, nao `[[questoes-abertas/fim-de-turno]]` — entao ignora-lo
    cegava o dossie inteiro: centralidade zerada (toda quente virava candidata a
    esfriar por "0 links de entrada") e pares ja ligados propostos de novo.

    Chave disputada por duas entradas e descartada: apontar para a errada seria
    pior que nao apontar.
    """
    index: dict = {}
    ambiguous = set()
    for e in entries:
        rel = e["rel"]
        for key in {rel, rel[:-3], rel.rsplit("/", 1)[-1][:-3]}:
            key = key.strip().lower()
            if not key:
                continue
            if index.get(key, rel) != rel:
                ambiguous.add(key)
            else:
                index[key] = rel
    for key in ambiguous:
        index.pop(key, None)
    return index


def resolve_wikilink(target: str, index: dict):
    key = target.strip().lower()
    return index.get(key[:-3] if key.endswith(".md") else key)


def strip_code(body: str) -> str:
    """Remove blocos cercados e trechos de crase antes de procurar links.

    Uma entrada que *documenta* a sintaxe — escrevendo `[[alvo]]` dentro de
    crase como exemplo — nao esta ligando a nada. Sem isto, o exemplo virava
    link fantasma no grafo.
    """
    body = FENCE_RE.sub("\n", body)
    return INLINE_CODE_RE.sub(" ", body)


# Status que declaram uma entrada fora de circulacao. Um guia assim e porta de
# entrada de um ramo que ninguem atravessa hoje: continua sendo guia, e nao deve
# ser proposto para quente a cada passada.
INATIVO = {"obsoleto", "obsolete", "arquivado", "archived", "superseded", "substituido"}


def is_guia(e: dict) -> bool:
    """Entrada-indice: existe para dizer ONDE cada coisa mora, nao para conter.

    Quente e funcao, nao popularidade. Um guia e ponto de PARTIDA — quase
    ninguem aponta para ele, e e exatamente o que vale carregar em toda sessao.
    Contar links de entrada inverte o sinal: o conteudo que o guia indexa sobe
    no lugar dele. Por isso a declaracao e explicita (`guia: true`), nunca
    inferida de topologia — a mesma contagem que produziu o defeito nao pode
    ser a que o corrige. O `overview.md` e guia por contrato da skill.
    """
    return e.get("guia") or is_root_by_contract(e)


def is_root_by_contract(e: dict) -> bool:
    """Entrada cuja PASTA e definida pela skill, nao por juizo: so o `overview.md`.

    Distinto de `is_guia`: um guia de componente (`adaptador-discord`) mora
    dentro da pasta do componente e continua sujeito a checagem de mal-alocada.
    """
    return e.get("type") == "overview" or e["rel"].lower() == "overview.md"


def deburr(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def read_config(root: Path) -> dict:
    cfg = {"max_quentes": 5, "indice": "README.md"}
    aliases = {"max_hot": "max_quentes", "index": "indice"}
    f = root / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            k, v = line.split(":", 1)
            k = aliases.get(k.strip(), k.strip())
            cfg[k] = v.strip()
    return cfg


def parse_entry(path: Path, root: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = raw[m.end():]
    rel = path.relative_to(root).as_posix()
    prose = strip_code(body)  # exemplos de sintaxe em crase nao sao links
    links = []
    for href in LINK_RE.findall(prose):
        if href.startswith("http"):
            continue
        links.append(posixpath.normpath((Path(rel).parent / href).as_posix()))
    text = deburr(f"{meta.get('title', path.stem)} {meta.get('title', path.stem)} {body}".lower())
    tokens = [t for t in WORD_RE.findall(text) if t not in STOP]
    return {
        "rel": rel,
        "id": str(meta.get("id", "")).strip(),
        "title": meta.get("title", path.stem),
        "summary": meta.get("summary", meta.get("resumo", "")) or first_line(body),
        "collection": rel.rsplit("/", 1)[0] if "/" in rel else ".",
        "temperatura": str(meta.get("temperatura", "")).lower(),
        "status": str(meta.get("status", "")).lower(),
        "updated": str(meta.get("updated", "")),
        "lacuna": str(meta.get("lacuna", meta.get("gap", ""))).lower() in {"true", "1", "sim", "yes"},
        "guia": str(meta.get("guia", meta.get("hub", ""))).lower() in {"true", "1", "sim", "yes"},
        "confidence": str(meta.get("confianca", meta.get("confidence", ""))).lower(),
        "type": str(meta.get("type", meta.get("tipo", ""))).lower(),
        "sentences": split_sentences(body),
        "size": len(tokens),
        "is_index": path.name.lower() == "readme.md",
        "links": set(links),
        # Resolvidos em analyze(): depende de conhecer todas as entradas.
        "_wikilinks": WIKILINK_RE.findall(prose),
        "tf": Counter(tokens),
    }


def first_line(body: str, limit: int = 120) -> str:
    """Resumo de recurso: 1a linha de texto util do corpo (sem heading/lista/citacao)."""
    for raw in body.splitlines():
        line = raw.strip()
        if line and line[0] not in "#>-*|" and not line.startswith("```"):
            return line[:limit] + ("…" if len(line) > limit else "")
    return ""


def split_sentences(body: str) -> list:
    """(normalizada, original) de cada frase util — a original serve para citar."""
    out = []
    in_fence = False
    for raw in body.splitlines():
        if raw.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = raw.strip().lstrip("#>-*+ ").strip()
        if len(line) < 20:
            continue
        for piece in SENT_SPLIT_RE.split(line):
            piece = piece.strip()
            if 20 <= len(piece) <= 300:
                out.append((deburr(piece.lower()), piece))
    return out[:200]


def salient(vec: dict, k: int = 20) -> list:
    """Termos que mais pesam na entrada — so eles valem comparacao de conflito."""
    return [t for t, _ in sorted(vec.items(), key=lambda x: -x[1])[:k] if len(t) >= 4]


def values_for(sents: list, term: str) -> list:
    """Frases que citam o termo COM numero/versao (datas nao contam)."""
    hits = []
    for norm, orig in sents:
        if term not in norm:
            continue
        nums = set(NUM_RE.findall(DATEISH_RE.sub(" ", norm)))
        if nums:
            hits.append((nums, orig))
    return hits


def polarity(sents: list, term: str, negated: bool):
    """Primeira frase com o termo, negando (ou afirmando) — None se nao houver."""
    for norm, orig in sents:
        if term not in norm:
            continue
        if bool(set(WORD_RE.findall(norm)) & NEG) == negated:
            return orig
    return None


DEAD_STATUS = {"superseded", "substituida", "arquivada", "archived", "revogada", "obsoleta"}


def is_decision(e: dict) -> bool:
    hay = f"{e['type']} {e['collection']}".lower()
    return any(h in hay for h in DECISION_HINTS)


def is_alive(e: dict) -> bool:
    return e["status"] not in DEAD_STATUS and "_archive" not in e["collection"]


def contradictions(content: list, vecs: list, sims: dict, opt: dict) -> list:
    """Pares proximos com sinal de conflito. Candidatos: a IA le os dois e julga."""
    out = []
    for (i, j), s in sims.items():
        if s < opt["contra"]:
            continue
        a, b = content[i], content[j]
        shared = [t for t in salient(vecs[i]) if t in vecs[j]][:8]
        found = None

        # 1) mesmo termo saliente, valores numericos disjuntos
        for t in shared:
            va, vb = values_for(a["sentences"], t), values_for(b["sentences"], t)
            if not (va and vb):
                continue
            na = set().union(*[x[0] for x in va])
            nb = set().union(*[x[0] for x in vb])
            if na and nb and not (na & nb):
                found = {"sinal": "valor divergente", "termo": t,
                         "trecho_a": va[0][1], "trecho_b": vb[0][1]}
                break

        # 2) um lado nega o que o outro afirma sobre o mesmo termo
        if not found:
            for t in shared:
                neg_a, neg_b = polarity(a["sentences"], t, True), polarity(b["sentences"], t, True)
                aff_a, aff_b = polarity(a["sentences"], t, False), polarity(b["sentences"], t, False)
                if neg_a and aff_b and not neg_b:
                    found = {"sinal": "polaridade oposta", "termo": t,
                             "trecho_a": neg_a, "trecho_b": aff_b}
                    break
                if neg_b and aff_a and not neg_a:
                    found = {"sinal": "polaridade oposta", "termo": t,
                             "trecho_a": aff_a, "trecho_b": neg_b}
                    break

        # 3) duas decisoes vivas sobre o mesmo tema (uma provavelmente revogou a outra)
        if not found and is_decision(a) and is_decision(b) and is_alive(a) and is_alive(b):
            found = {"sinal": "decisoes vivas concorrentes", "termo": "",
                     "trecho_a": a["summary"], "trecho_b": b["summary"]}

        if found:
            found.update({"a": a["rel"], "b": b["rel"], "score": round(s, 3)})
            out.append(found)
    out.sort(key=lambda d: -d["score"])
    return out[:25]


# --- grafo do graphify: insumo de terceiro, traduzido na borda -----------------
# Regra dura (references/graphify.md): valor de upstream NUNCA escreve em campo
# nosso. Este bloco so LE o artefato e PROPOE; quem decide e o humano. O grafo e
# instrumento do Curador — nem fonte da verdade, nem caminho de recuperacao.
ENTITY_PREFIXES = ("pessoa_", "person_", "org_", "sistema_", "system_",
                   "servico_", "service_", "ferramenta_", "tool_", "time_", "team_")
GRAPH_CAPS = {"censo": 40, "fontes_ausentes": 15, "perguntas": 10}


def read_graphify_cfg(root: Path) -> dict:
    """Le o bloco aninhado `graphify:` do .kb.yml (out, spec). {} se nao declarado."""
    f = root / ".kb.yml"
    if not f.exists():
        return {}
    cfg, inside = {}, False
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"\s+#.*$", "", raw.rstrip())
        if not line.strip():
            continue
        indented = line[0] in " \t"
        m = re.match(r"\s*(\w+)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("\"'")
        if not indented:
            inside = key == "graphify"
            continue
        if inside and key in {"out", "spec", "saida"}:
            cfg["out" if key == "saida" else key] = val
    return cfg


def graph_signals(root: Path, content: list[dict], gcfg: dict):
    """Traduz o graph.json em candidatos. None quando a base nao declara graphify."""
    if not gcfg.get("out"):
        return None
    gfile = (root / gcfg["out"]).resolve() / "graph.json"
    if not gfile.exists():
        return {"erro": f"bloco graphify declarado, mas graph.json nao existe em "
                        f"{gcfg['out']}", "out": gcfg["out"]}
    try:
        g = json.loads(gfile.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return {"erro": f"graph.json ilegivel: {exc}", "out": gcfg["out"]}

    nodes = g.get("nodes") or []
    edges = g.get("links") or g.get("edges") or []
    by_id = {n.get("id"): n for n in nodes if n.get("id")}

    # Junta pelo id da entidade; cai para o label normalizado dentro de entidades/.
    declared_ids = {e["id"] for e in content if e.get("id")}
    declared_labels = {deburr(e["title"].lower()) for e in content
                       if e["collection"].split("/")[0] in {"entidades", "entities"}}

    # Em quantos arquivos DISTINTOS o no aparece. E o unico numero que separa
    # entidade ("the base keeps talking about") de mencao avulsa. Grau sozinho
    # engana: um no citado 5x no mesmo arquivo nao virou assunto da base.
    arquivos, grau = defaultdict(set), defaultdict(int)
    for n in nodes:
        if n.get("source_file"):
            arquivos[n["id"]].add(n["source_file"])
    for e in edges:
        for end in (e.get("source"), e.get("target")):
            if end in by_id:
                grau[end] += 1
                if e.get("source_file"):
                    arquivos[end].add(e["source_file"])

    censo = [{"id": n["id"], "label": n.get("label", n["id"]),
              "fonte": n.get("source_file", ""),
              "arquivos": len(arquivos[n["id"]]), "grau": grau[n["id"]]}
             for n in nodes
             if str(n.get("id", "")).startswith(ENTITY_PREFIXES)
             and n["id"] not in declared_ids
             and deburr(str(n.get("label", "")).lower()) not in declared_labels]
    censo.sort(key=lambda x: (x["arquivos"], x["grau"]), reverse=True)
    mencoes = sum(1 for x in censo if x["arquivos"] <= 1)

    # Fonte que sumiu: o grafo observou arquivo que a base nao tem mais.
    ausentes, vistos = [], set()
    for n in nodes:
        src = str(n.get("source_file") or "")
        if not src or src in vistos:
            continue
        vistos.add(src)
        if not ((root / src).exists() or (root.parent / src).exists()):
            ausentes.append(src)

    # INFERRED vira PERGUNTA, nunca afirmacao. AMBIGUOUS cai (contado, nao escondido).
    inferred = [e for e in edges if str(e.get("confidence", "")).upper() == "INFERRED"]
    inferred.sort(key=lambda e: float(e.get("confidence_score") or 0), reverse=True)
    perguntas = [{"a": by_id.get(e.get("source"), {}).get("label", e.get("source")),
                  "b": by_id.get(e.get("target"), {}).get("label", e.get("target")),
                  "relacao": e.get("relation", ""),
                  "score": round(float(e.get("confidence_score") or 0), 2)}
                 for e in inferred[:GRAPH_CAPS["perguntas"]]]

    tem_verbete = any("ambiguous" in (e.get("id", "") + " " + e["title"]).lower()
                      for e in content
                      if e["collection"].split("/")[0] in {"lexico", "lexicon"})

    def conta(tag):
        return sum(1 for e in edges if str(e.get("confidence", "")).upper() == tag)

    return {
        "out": gcfg["out"], "commit": g.get("built_at_commit", ""),
        "spec": gcfg.get("spec", ""), "nos": len(nodes), "arestas": len(edges),
        "extraidas": conta("EXTRACTED"), "descartadas": conta("AMBIGUOUS"),
        "censo": censo[:GRAPH_CAPS["censo"]], "censo_total": len(censo),
        "censo_mencoes": mencoes,
        "fontes_ausentes": ausentes[:GRAPH_CAPS["fontes_ausentes"]],
        "fontes_total": len(ausentes),
        "perguntas": perguntas, "inferred_total": len(inferred),
        "semente_lexico": not tem_verbete,
    }


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


def tfidf_vectors(entries: list[dict]) -> list[dict]:
    n = len(entries)
    df: Counter = Counter()
    for e in entries:
        df.update(e["tf"].keys())
    vecs = []
    for e in entries:
        v = {}
        for term, freq in e["tf"].items():
            idf = math.log((n + 1) / (df[term] + 1)) + 1.0
            v[term] = (1 + math.log(freq)) * idf
        norm = math.sqrt(sum(w * w for w in v.values())) or 1.0
        vecs.append({t: w / norm for t, w in v.items()})
    return vecs


def cosine(a: dict, b: dict) -> float:
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return sum(w * big.get(t, 0.0) for t, w in small.items())


def analyze(root: Path, opt: dict) -> dict:
    cfg = read_config(root)
    paths = list(iter_md(root))
    entries = [parse_entry(p, root) for p in paths]
    # Funde os [[alvo]] resolvidos em 'links', antes de qualquer contagem —
    # links sugeridos, centralidade e ciclo de vida leem todos dali.
    link_index = build_link_index(entries)
    for e in entries:
        for target in e.pop("_wikilinks", []):
            rel = resolve_wikilink(target, link_index)
            if rel and rel != e["rel"]:
                e["links"].add(rel)
    content = [e for e in entries if not e["is_index"]]
    vecs = tfidf_vectors(content)
    idx = {e["rel"]: i for i, e in enumerate(content)}

    # matriz de similaridade (triangular superior) so do que importa
    sims: dict[tuple[int, int], float] = {}
    for i in range(len(content)):
        for j in range(i + 1, len(content)):
            s = cosine(vecs[i], vecs[j])
            if s >= opt["link"]:
                sims[(i, j)] = s

    def sim(i: int, j: int) -> float:
        return sims.get((i, j), sims.get((j, i), 0.0)) if i != j else 0.0

    # 1) duplicatas
    duplicatas = sorted(
        ({"a": content[i]["rel"], "b": content[j]["rel"], "score": round(s, 3)}
         for (i, j), s in sims.items() if s >= opt["dup"]),
        key=lambda d: -d["score"],
    )

    # 2) links sugeridos (top-N proximos ainda sem link, abaixo do limiar de duplicata)
    linked = defaultdict(set)
    for k, e in enumerate(content):
        for href in e["links"]:
            if href in idx:
                j = idx[href]
                linked[k].add(j)
                linked[j].add(k)
    links_sug = []
    for k, e in enumerate(content):
        cands = [(j, sim(k, j)) for j in range(len(content))
                 if j != k and j not in linked[k] and opt["link"] <= sim(k, j) < opt["dup"]]
        for j, s in sorted(cands, key=lambda x: -x[1])[: opt["top"]]:
            a, b = sorted((content[k]["rel"], content[j]["rel"]))
            links_sug.append((a, b, round(s, 3)))
    seen = set()
    links_sugeridos = []
    for a, b, s in sorted(links_sug, key=lambda x: -x[2]):
        if (a, b) not in seen:
            seen.add((a, b))
            links_sugeridos.append({"a": a, "b": b, "score": s})

    # 3) mal-alocadas: entrada mais proxima de outra colecao que da sua
    by_col: dict[str, list[int]] = defaultdict(list)
    for k, e in enumerate(content):
        by_col[e["collection"]].append(k)
    mal_alocadas = []
    for k, e in enumerate(content):
        if is_root_by_contract(e):
            continue  # overview mora na raiz por definicao, nao e mal-alocado
        own = e["collection"]
        own_peers = [j for j in by_col[own] if j != k]
        own_sim = sum(sim(k, j) for j in own_peers) / len(own_peers) if own_peers else 0.0
        best_other, best_sim = None, 0.0
        for col, members in by_col.items():
            if col == own or len(members) < 2:
                continue
            avg = sum(sim(k, j) for j in members) / len(members)
            if avg > best_sim:
                best_other, best_sim = col, avg
        if best_other and best_sim - own_sim >= opt["margin"]:
            mal_alocadas.append({
                "entry": e["rel"], "atual": own, "sugerida": best_other,
                "ganho": round(best_sim - own_sim, 3),
            })
    mal_alocadas.sort(key=lambda d: -d["ganho"])

    # 4) temperatura por FUNCAO: quente e o guia, nao o mais citado.
    #    A versao anterior propunha quente por links de entrada. Numa base com
    #    entradas-indice a metrica se inverte — o conteudo que o guia indexa
    #    sobe no lugar do guia, que por ser ponto de partida quase nao e citado.
    incoming: Counter = Counter()
    for e in content:
        for href in e["links"]:
            if href in idx:
                incoming[href] += 1
    max_q = int(cfg.get("max_quentes", 5) or 5)
    temperatura = []
    for e in content:
        if is_guia(e) and e["temperatura"] != "quente" and e["status"] not in INATIVO:
            # Um guia inativo e dispensado: a recomendacao que nao se consegue
            # encerrar vira ruido, e ruido treina a ignorar o dossie inteiro.
            # A dispensa usa `status`, nao `temperatura: fria` escrito a mao —
            # o frontmatter-kb.py preenche `fria` em toda entrada, entao esse
            # valor nao distingue decisao humana de preenchimento automatico.
            temperatura.append({"entry": e["rel"], "de": e["temperatura"] or "fria",
                                "para": "quente", "porque": "guia da base (`guia: true`)"})
        elif e["temperatura"] == "quente" and not is_guia(e):
            temperatura.append({"entry": e["rel"], "de": "quente", "para": "fria",
                                "porque": "conteudo quente: carregado em toda sessao "
                                          "sem ser porta de entrada de nada"})
    guias = [e["rel"] for e in content if is_guia(e)]

    # Guia nao declarado: detecta-se por links de SAIDA, nunca de entrada.
    # Kleinberg (HITS, 1999) separa os dois papeis: `authority` e a pagina
    # apontada por muitos — conteudo; `hub` e a que aponta para muitos — lista
    # de recursos que guia ate as authorities. Procurar hub no in-degree e
    # perguntar as authorities se elas sao hubs. O sinal e apontar para mais
    # gente do que aponta para voce.
    outgoing = {e["rel"]: sum(1 for h in e["links"] if h in idx) for e in content}
    guias_nao_declarados = [
        {"entry": e["rel"], "saida": outgoing[e["rel"]], "entrada": incoming[e["rel"]]}
        for e in sorted(content, key=lambda x: incoming[x["rel"]] - outgoing[x["rel"]])
        if not is_guia(e)
        and outgoing[e["rel"]] >= 3
        and outgoing[e["rel"]] > incoming[e["rel"]]
    ][: max(5, opt["top"])]

    # 5) deriva do indice: entradas ausentes do README
    index_file = root / str(cfg.get("indice", "README.md"))
    deriva = []
    if index_file.exists():
        itext = strip_code(index_file.read_text(encoding="utf-8"))
        refs = set(LINK_RE.findall(itext))
        # Um indice pode apontar por wikilink tambem; sem isto, entrada
        # devidamente indexada por [[alvo]] aparecia como deriva.
        refs |= {r for r in (resolve_wikilink(t, link_index)
                             for t in WIKILINK_RE.findall(itext)) if r}
        norm_refs = {posixpath.normpath(r) for r in refs}
        for e in content:
            name = e["rel"].rsplit("/", 1)[-1]
            if e["rel"] not in norm_refs and not any(r.endswith(name) for r in refs):
                deriva.append(e["rel"])

    # 6) ciclo de vida: status que destoa dos sinais (proposta, nao ordem)
    RASCUNHO = {"rascunho", "draft", ""}
    AVALIDAR = {"a validar", "to validate", "a-validar"}
    hoje = date.today()

    def age_days(s: str):
        try:
            return (hoje - date.fromisoformat(s[:10])).days
        except Exception:
            return None

    ciclo_de_vida = []
    for e in content:
        st, inc, age = e["status"], incoming[e["rel"]], age_days(e["updated"])
        if (st in RASCUNHO and inc >= 1 and e["size"] >= 250
                and not e["lacuna"] and e["confidence"] not in {"baixa", "low"}):
            ciclo_de_vida.append({"entry": e["rel"], "de": st or "(sem)", "para": "consolidado",
                                  "porque": f"citada por {inc}, corpo robusto"})
        elif st in AVALIDAR and age is not None and age > 90:
            ciclo_de_vida.append({"entry": e["rel"], "de": st, "para": "consolidar/rebaixar",
                                  "porque": f"em validacao ha {age}d"})

    # 7) contradicoes: pares proximos que se contradizem (com os dois trechos)
    contradicoes = contradictions(content, vecs, sims, opt)

    # mapa compacto para a varredura semantica da IA (index-first: 1 linha/entrada)
    mapa = [{"rel": e["rel"], "title": e["title"], "collection": e["collection"],
             "summary": e["summary"], "temperatura": e["temperatura"] or "fria",
             "status": e["status"] or "rascunho"}
            for e in content]

    return {
        "base": root.name,
        "entradas": len(content),
        "limiares": opt,
        "duplicatas": duplicatas,
        "mal_alocadas": mal_alocadas,
        "links_sugeridos": links_sugeridos,
        "temperatura": temperatura,
        "guias_nao_declarados": guias_nao_declarados,
        "guias": guias,
        "max_quentes": max_q,
        "ciclo_de_vida": ciclo_de_vida,
        "contradicoes": contradicoes,
        "deriva_indice": deriva,
        "grafo": graph_signals(root, content, read_graphify_cfg(root)),
        "mapa": mapa,
    }


def omitidas(total: int, mostrados: int, criterio: str = "") -> str:
    """Sufixo que declara o corte. Lista truncada em silencio mente sobre cobertura."""
    resto = total - mostrados
    return f" Mostrando {mostrados}{criterio}; {resto} omitida(s)." if resto > 0 else ""


def render_md(d: dict) -> str:
    L = d["limiares"]
    out = [f"# Intellecta — dossie semantico: `{d['base']}`", ""]
    out.append(f"{d['entradas']} entradas analisadas · limiares: "
               f"dup≥{L['dup']} · link≥{L['link']} · margem≥{L['margin']} · top={L['top']}")
    out.append("")
    out.append("> Candidatos lexicais, **nao** ordens. A IA le as entradas sinalizadas, "
               "confirma o que faz sentido semanticamente e conversa antes de aplicar.")
    out.append("")

    out.append(f"## Duplicatas — fundir? ({len(d['duplicatas'])})")
    for x in d["duplicatas"]:
        out.append(f"- `{x['a']}` ⇄ `{x['b']}` — similaridade {x['score']}")
    if not d["duplicatas"]:
        out.append("- (nenhuma)")
    out.append("")

    out.append(f"## Mal-alocadas — mover? ({len(d['mal_alocadas'])})")
    for x in d["mal_alocadas"]:
        out.append(f"- `{x['entry']}` — de `{x['atual']}` → `{x['sugerida']}` (ganho {x['ganho']})")
    if not d["mal_alocadas"]:
        out.append("- (nenhuma)")
    out.append("")

    out.append(f"## Links sugeridos — conectar? ({len(d['links_sugeridos'])})")
    for x in d["links_sugeridos"]:
        out.append(f"- `{x['a']}` ↔ `{x['b']}` — similaridade {x['score']}")
    if not d["links_sugeridos"]:
        out.append("- (nenhum)")
    out.append("")

    out.append(f"## Temperatura — reavaliar? ({len(d['temperatura'])})")
    out.append("> Quente e **funcao**, nao popularidade: o que vale carregar em toda sessao "
               "sao os guias (`guia: true`) — sintese, mapas de ramo, portas de entrada de "
               "componente. Conteudo, por mais citado que seja, e frio e entra sob demanda.")
    for x in d["temperatura"]:
        out.append(f"- `{x['entry']}` — {x['de']} → {x['para']} ({x['porque']})")
    if not d["temperatura"]:
        out.append("- (nenhuma)")
    if len(d["guias"]) > d["max_quentes"]:
        out.append(f"- ⚠ {len(d['guias'])} guias declarados para um limite de "
                   f"{d['max_quentes']} quentes — ou a base tem ramos demais, ou "
                   f"`guia: true` virou etiqueta de importancia.")
    out.append("")

    out.append(f"## Guias nao declarados — marcar `guia: true`? ({len(d['guias_nao_declarados'])})")
    out.append("> Entradas que apontam para mais gente do que aponta para elas — a assinatura "
               "de um hub (Kleinberg, HITS). Observacao, nao recomendacao: pode ser um mapa "
               "que ninguem marcou, ou so uma entrada bem conectada. Leia antes de declarar.")
    for x in d["guias_nao_declarados"]:
        out.append(f"- `{x['entry']}` — {x['saida']} de saida × {x['entrada']} de entrada")
    if not d["guias_nao_declarados"]:
        out.append("- (nenhuma)")
    out.append("")

    out.append(f"## Ciclo de vida — revisar status? ({len(d['ciclo_de_vida'])})")
    for x in d["ciclo_de_vida"]:
        out.append(f"- `{x['entry']}` — {x['de']} → {x['para']} ({x['porque']})")
    if not d["ciclo_de_vida"]:
        out.append("- (nenhuma)")
    out.append("")

    out.append(f"## Contradicoes — conferir? ({len(d['contradicoes'])})")
    out.append("> Cada item cita os DOIS trechos em conflito. Leia os dois antes de decidir: "
               "pode ser contradicao real, contexto diferente, ou uma decisao que substituiu "
               "a outra sem ninguem marcar `superseded`.")
    for x in d["contradicoes"]:
        termo = f" · termo `{x['termo']}`" if x["termo"] else ""
        out.append(f"- **{x['sinal']}**{termo} — `{x['a']}` ⇄ `{x['b']}` (sim. {x['score']})")
        out.append('  - A: "' + x["trecho_a"] + '"')
        out.append('  - B: "' + x["trecho_b"] + '"')
    if not d["contradicoes"]:
        out.append("- (nenhuma)")
    out.append("")

    out.append(f"## Deriva do indice — adicionar ao README? ({len(d['deriva_indice'])})")
    for r in d["deriva_indice"]:
        out.append(f"- `{r}`")
    if not d["deriva_indice"]:
        out.append("- (nenhuma)")
    out.append("")

    g = d.get("grafo")
    if g and g.get("erro"):
        out.append("## Grafo (graphify) — insumo, nao verdade")
        out.append(f"- **{g['erro']}**")
        out.append("")
    elif g:
        pin = f"`{g['spec']}`" if g["spec"] else "**nao fixado** (`spec:` vazio no .kb.yml)"
        out.append("## Grafo (graphify) — insumo, nao verdade")
        out.append(f"> Medicao de `{g['out']}` no commit `{g['commit'] or '(sem carimbo)'}` — "
                   f"{g['nos']} nos, {g['arestas']} arestas ({g['extraidas']} EXTRACTED). "
                   f"Spec fixado: {pin}. Nada aqui entra na base sozinho: o grafo propoe, "
                   f"voce decide. Ver references/graphify.md.")
        if not g["spec"]:
            out.append("- (!) sem `spec`, mudanca no enum upstream vira perda silenciosa: "
                       "a aresta para de casar e cai sem erro.")
        out.append("")
        out.append(f"**Entidades citadas e nao declaradas ({g['censo_total']})** — candidatas "
                   f"a `entidades/`, com `id:` igual ao do no:"
                   + omitidas(g["censo_total"], len(g["censo"])))
        out.append("> Ordenado por **arquivos distintos** que citam o no — o unico numero "
                   "que separa entidade (\"a base fala disso sempre\") de mencao avulsa. "
                   "Antes de escrever qualquer pagina, veja o procedimento de triagem em "
                   "references/curador.md: nem todo candidato vira entidade.")
        for x in g["censo"]:
            fonte = f" — visto em `{x['fonte']}`" if x["fonte"] else ""
            out.append(f"- {x['arquivos']} arq · grau {x['grau']} — `{x['id']}` · "
                       f"{x['label']}{fonte}")
        if not g["censo"]:
            out.append("- (nenhuma)")
        if g["censo_mencoes"]:
            out.append(f"- **{g['censo_mencoes']} aparecem em 1 arquivo so** — mencao, nao "
                       f"entidade: o lugar delas e a entrada que ja as cita. Nao proponha "
                       f"pagina; pagina sem `## Facts` datado some do censo sem resolver nada.")
        out.append("")
        out.append(f"**Fontes que sumiram ({g['fontes_total']})** — o grafo observou "
                   f"arquivos que a base nao tem mais: ou renomearam, ou o grafo esta velho."
                   + omitidas(g["fontes_total"], len(g["fontes_ausentes"])))
        for r in g["fontes_ausentes"]:
            out.append(f"- `{r}`")
        if not g["fontes_ausentes"]:
            out.append("- (nenhuma)")
        out.append("")
        out.append(f"**INFERRED viram pergunta ({g['inferred_total']})** — palpite do extrator, "
                   f"nunca afirmacao: viram `questoes-abertas/`, se virarem algo."
                   + omitidas(g["inferred_total"], len(g["perguntas"]), " de maior score"))
        for x in g["perguntas"]:
            out.append(f"- {x['a']} --{x['relacao']}--> {x['b']} ({x['score']})")
        if not g["perguntas"]:
            out.append("- (nenhuma)")
        out.append("")
        out.append(f"- {g['descartadas']} aresta(s) AMBIGUOUS descartadas: confianca do "
                   f"extrator, nao vigencia de termo — nao se traduz em nada nosso.")
        if g["semente_lexico"]:
            out.append("- **Falta o verbete** `AMBIGUOUS (graphify)` no `lexico/`: o termo "
                       "colide com a vigencia `ambiguo`. Texto pronto em references/graphify.md.")
        out.append("")

    out.append(f"## Mapa para varredura semantica ({len(d['mapa'])})")
    out.append("> A IA *e* o motor semantico: leia este mapa (barato, so titulos+resumos) "
               "e sinalize agrupamentos/duplicatas que o TF-IDF nao pega por usarem "
               "vocabulario diferente. So entao abra os corpos das entradas sinalizadas.")
    col = None
    for x in d["mapa"]:
        if x["collection"] != col:
            col = x["collection"]
            out.append(f"\n**`{col}`**")
        hot = " 🔥" if x["temperatura"] == "quente" else ""
        st = f" [{x['status']}]" if x.get("status") else ""
        resumo = f" — {x['summary']}" if x["summary"] else ""
        out.append(f"- `{x['rel']}` · {x['title']}{hot}{st}{resumo}")
    out.append("")
    return "\n".join(out)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    root = resolve_base(Path(args[0]) if args else Path.cwd())
    opt = dict(DEFAULTS)
    for key in opt:
        flag = f"--{key}"
        if flag in sys.argv:
            i = sys.argv.index(flag)
            if i + 1 < len(sys.argv):
                opt[key] = (int if key == "top" else float)(sys.argv[i + 1])
    d = analyze(root, opt)
    if "--json" in sys.argv:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        print(render_md(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
