"""Linter para uma base de conhecimento da skill intellecta.

Uso:
    python lint-kb.py <caminho-da-base>   # default: diretorio atual

Checagens (sem dependencias externas):
  ERRO  -> exit 1 : links .md internos quebrados; mais quentes que max_quentes;
                    indice acima do teto (mapa virou sintese)
  AVISO -> exit 0 : quente sem ser guia; orfas (sem links de/para);
                    link que aponta para dentro de submodulo git (nao e
                    verificavel: depende da branch em que o submodulo esta);
                    wikilink sem destino ou ambiguo;
                    status 'a validar' antigo (>90d); confianca baixa; lacunas;
                    titulos duplicados; frontmatter faltando;
                    indice grande; pasta que cresceu sem README; indice
                    relistando o que o README da colecao ja lista;
                    copia de conflito de sincronizador ("x (1).md",
                    "Copia de x.md") — base no Drive editada a quatro maos

Markdown e a fonte da verdade; o linter so le, nunca edita.
"""
from __future__ import annotations

import posixpath
import re
import sys
from datetime import date
from pathlib import Path, PurePosixPath

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows (cp1252) nao quebra em ✓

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
CONFLICT_COPY_RE = re.compile(r"(?: \(\d+\)\.md$|^(?:copy of|c[oó]pia de) .+\.md$)", re.I)
INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")
INATIVO = {"obsoleto", "obsolete", "arquivado", "archived", "superseded", "substituido"}
STALE_DAYS = 90
KEY_ALIASES = {"max_hot": "max_quentes", "default_temperature": "temperatura_padrao",
               "index_warn_kb": "indice_aviso_kb", "index_max_kb": "indice_max_kb",
               "readme_per_folder_min": "readme_por_pasta_min"}
# O indice e o unico arquivo pago em TODA sessao (index-first). Ele e o MAPA, nao a
# sintese: uma linha por colecao responde "e aqui?", e o estado de cada frente mora
# no README da colecao. Sem teto mensuravel, "mapa detalhado" vira sintese sem que
# ninguem perceba — foi assim que um indice de 30 KB se defendeu por meses.
INDICE_AVISO_KB = 6
INDICE_MAX_KB = 12
# Pasta tematica que cresceu e ainda nao tem porta de entrada propria (SKILL.md:
# "each with its own README.md index when it grows" — aqui "cresceu" vira numero).
README_POR_PASTA_MIN = 4


def build_link_index(entries: list[dict]) -> tuple[dict[str, str], set[str]]:
    """Indice de resolucao de wikilink: chave normalizada -> caminho relativo.

    Aceita as tres formas que aparecem na pratica — id completo
    (`colecao/slug`), caminho relativo (com ou sem `.md`) e slug final
    (`[[slug]]`). Resolver so por id deixaria invisivel a forma mais usada de
    todas: numa base real, wikilinks sao escritos como `[[fim-de-turno]]`, nao
    como `[[questoes-abertas/fim-de-turno]]`.

    Chave disputada por duas entradas vira ambigua e nao resolve para nenhuma —
    e preferivel avisar do que apontar para a errada.
    """
    index: dict[str, str] = {}
    ambiguous: set[str] = set()
    for e in entries:
        rel = e["rel"]
        keys = {str(e["id"]), rel, rel[:-3] if rel.endswith(".md") else rel,
                PurePosixPath(rel).stem}
        for key in keys:
            key = key.strip().lower()
            if not key:
                continue
            if index.get(key, rel) != rel:
                ambiguous.add(key)
            else:
                index[key] = rel
    for key in ambiguous:
        index.pop(key, None)
    return index, ambiguous


def normalize_wikilink(target: str) -> str:
    key = target.strip().lower()
    return key[:-3] if key.endswith(".md") else key


def strip_code(body: str) -> str:
    """Remove blocos cercados e trechos de crase antes de procurar links.

    Uma entrada que *documenta* a sintaxe — escrevendo `[[alvo]]` ou
    `[texto](x.md)` dentro de crase como exemplo — nao esta ligando a nada.
    Sem isto, o exemplo virava link fantasma no grafo e aviso de alvo morto.
    """
    body = FENCE_RE.sub("\n", body)
    return INLINE_CODE_RE.sub(" ", body)


def parse_scalar(value: str):
    value = value.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        return [v.strip() for v in value[1:-1].split(",") if v.strip()]
    return value


def submodule_dirs(root: Path) -> list[Path]:
    """Pastas de submodulo git declaradas acima da base, como caminhos absolutos.

    Existe porque link que entra em submodulo nao e verificavel: o arquivo pode
    existir de verdade e ainda assim faltar no disco, porque o submodulo esta
    parado em outra branch. Checar `.gitmodules` (que e versionado) em vez do
    disco torna o resultado independente do estado do checkout.
    """
    dirs: list[Path] = []
    for base in [root, *root.parents]:
        f = base / ".gitmodules"
        if not f.exists():
            continue
        for raw in f.read_text(encoding="utf-8", errors="replace").splitlines():
            line = re.sub(r"\s+#.*$", "", raw).strip()
            if line.startswith("path") and "=" in line:
                dirs.append((base / line.split("=", 1)[1].strip()).resolve())
        break
    return dirs


def dentro_de_submodulo(alvo: Path, subs: list[Path]) -> Path | None:
    """O submodulo que contem `alvo`, ou None."""
    try:
        alvo = alvo.resolve()
    except OSError:
        return None
    for sub in subs:
        try:
            alvo.relative_to(sub)
        except ValueError:
            continue
        return sub
    return None


def read_config(root: Path) -> dict:
    cfg = {"max_quentes": 5, "index": "README.md",
           "indice_aviso_kb": INDICE_AVISO_KB, "indice_max_kb": INDICE_MAX_KB,
           "readme_por_pasta_min": README_POR_PASTA_MIN}
    f = root / ".kb.yml"
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"\s+#.*$", "", raw)
            if not line.strip() or line[0] in " \t" or ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = KEY_ALIASES.get(key.strip(), key.strip())
            cfg[key] = parse_scalar(value)
    return cfg


def parse_entry(path: Path, root: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", raw, re.DOTALL)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = parse_scalar(v)
        body = raw[m.end():]
    rel = path.relative_to(root).as_posix()
    prose = strip_code(body)  # exemplos de sintaxe em crase nao sao links
    links = []
    for href in LINK_RE.findall(prose):
        if href.startswith("http"):
            continue
        links.append(posixpath.normpath((Path(rel).parent / href).as_posix()))
    return {
        "id": meta.get("id", rel[:-3]),
        "rel": rel,
        "title": meta.get("title", path.stem),
        "type": str(meta.get("type", "")).lower(),
        "vigencia": str(meta.get("vigencia", "")).lower(),
        "correto_ref": meta.get("correto_ref", meta.get("correct_ref", "")),
        "medido_em": str(meta.get("medido_em", meta.get("measured_at", ""))).strip(),
        "receita": str(meta.get("receita", meta.get("recipe", ""))).strip(),
        "estado_observado": str(meta.get("estado_observado",
                                         meta.get("observed_state", ""))).strip(),
        "status": str(meta.get("status", "")).lower(),
        "updated": str(meta.get("updated", "")),
        "temperatura": meta.get("temperatura", ""),
        "confidence": str(meta.get("confianca", meta.get("confidence", ""))).lower(),
        "gap": bool(meta.get("lacuna", meta.get("gap", False))),
        "guia": str(meta.get("guia", meta.get("hub", ""))).lower() in {"true", "1", "sim", "yes"}
                or str(meta.get("type", "")).lower() == "overview"
                or rel.lower() == "overview.md",
        "has_frontmatter": bool(m),
        "is_index": path.name.lower() == "readme.md",
        "links": links,
        # Resolvidos em main(): depende de conhecer todas as entradas.
        "wikilinks": WIKILINK_RE.findall(prose),
    }


def iter_md(root: Path):
    for p in sorted(root.rglob("*.md")):
        if set(p.relative_to(root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if p.name.lower() in EXCLUDE_FILES:
            continue
        yield p


HOOK_MARK = "# intellecta:lint-kb"
HOOK_TMPL = """#!/bin/sh
{mark} — nao editar a mao; regerar com `lint-kb.py <base> --install-hook`.
#
# Barra o commit quando a base de conhecimento quebra. Existe porque a regra
# sozinha nao segura: um .kb.yml pode dizer max_quentes: 5 por meses enquanto a
# base chega a 34 quentes, se ninguem chamar o linter. Aqui ele e chamado sempre.
#
# So roda quando ha .md da base (ou o proprio .kb.yml) no staged — commit de
# codigo nao paga nada. Escape deliberado: `git commit --no-verify`.
BASE="{base}"
if git diff --cached --name-only --diff-filter=ACM \\
   | grep -Eq "^{base_re}/.*\\.md$|^{base_re}/\\.kb\\.yml$"; then
  "{py}" -X utf8 "{linter}" "$BASE" || {{
    echo ""
    echo "commit barrado: a base '$BASE' tem erro de lint (acima)."
    echo "conserte, ou use 'git commit --no-verify' se for deliberado."
    exit 1
  }}
fi
"""


def install_hook(root: Path) -> int:
    """Escreve o pre-commit do repo que contem a base.

    Em .git/hooks por padrao (nao versionado, protege este clone); respeita
    core.hooksPath se o repo declarar um, que e onde mora o hook versionado.
    """
    import shutil
    import subprocess

    def git(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True,
                              text=True).stdout.strip()

    top = git("rev-parse", "--show-toplevel")
    if not top:
        print(f"[hook] '{root}' nao esta dentro de um repositorio git.")
        return 1
    repo = Path(top)
    # core.hooksPath vazio -> nao cair em Path("") == Path("."), que e truthy e
    # escreveria o hook na raiz do repo em vez de .git/hooks.
    cfg_hooks = git("config", "core.hooksPath")
    if cfg_hooks:
        hooks = Path(cfg_hooks)
        hooks = hooks if hooks.is_absolute() else repo / hooks
    else:
        # git-dir real: resolve worktree e submodulo, onde .git e arquivo, nao pasta.
        gitdir = Path(git("rev-parse", "--absolute-git-dir") or (repo / ".git"))
        hooks = gitdir / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    alvo = hooks / "pre-commit"

    if alvo.exists() and HOOK_MARK not in alvo.read_text(encoding="utf-8", errors="replace"):
        bkp = alvo.with_suffix(".pre-intellecta")
        shutil.copy2(alvo, bkp)
        print(f"[hook] ja havia um pre-commit; copia em {bkp.name}. "
              f"Ele NAO foi encadeado — junte os dois a mao se quiser os dois.")

    base_rel = root.relative_to(repo).as_posix()
    alvo.write_text(HOOK_TMPL.format(
        mark=HOOK_MARK, base=base_rel, base_re=re.escape(base_rel),
        py=sys.executable.replace("\\", "/"),
        linter=str(Path(__file__).resolve()).replace("\\", "/"),
    ), encoding="utf-8", newline="\n")
    alvo.chmod(0o755)
    print(f"[hook] instalado em {alvo}")
    print(f"[hook] base vigiada: {base_rel}/  |  escape: git commit --no-verify")
    if not (repo / ".git").exists():
        print("[hook] atencao: hooksPath versionado — cada clone precisa de "
              "`git config core.hooksPath <dir>` uma vez.")
    return 0


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = resolve_base(Path(args[0]) if args else Path.cwd())
    if "--install-hook" in sys.argv[1:]:
        return install_hook(root)
    cfg = read_config(root)
    entries = [parse_entry(p, root) for p in iter_md(root)]
    by_rel = {e["rel"]: e for e in entries}

    errors: list[str] = []
    warnings: list[str] = []

    # Wikilinks: resolve [[alvo]] e funde em 'links', para que quebra, orfas e
    # centralidade enxerguem as duas formas de ligar entradas. Alvo que nao
    # resolve e AVISO, nao ERRO: [[algo-a-escrever]] e um marcador legitimo.
    link_index, ambiguous = build_link_index(entries)
    for e in entries:
        resolved = []
        for target in e["wikilinks"]:
            rel = link_index.get(normalize_wikilink(target))
            if rel is None:
                if normalize_wikilink(target) in ambiguous:
                    warnings.append(f"wikilink ambiguo [[{target}]] em {e['rel']}: "
                                    "mais de uma entrada atende esse nome")
                else:
                    warnings.append(f"wikilink sem destino [[{target}]] em {e['rel']}")
            elif rel != e["rel"]:
                resolved.append(rel)
        e["links"] = list(dict.fromkeys(e["links"] + resolved))

    # Links .md internos quebrados (ERRO), menos os que entram em submodulo (AVISO)
    subs = submodule_dirs(root)
    for e in entries:
        for href in e["links"]:
            if href in by_rel or (root / href).exists():
                continue
            sub = dentro_de_submodulo(root / href, subs)
            if sub is not None:
                warnings.append(
                    f"link para submodulo nao verificavel ({sub.name} pode estar "
                    f"em outra branch): {e['rel']} -> {href}")
            else:
                errors.append(f"link quebrado em {e['rel']} -> {href}")

    # Excesso de quentes (ERRO)
    quentes = [e for e in entries if e["temperatura"] == "quente"]
    limit = int(cfg.get("max_quentes", 5) or 5)
    if len(quentes) > limit:
        errors.append(f"{len(quentes)} entradas quentes (limite {limit}): "
                      + ", ".join(e["rel"] for e in quentes))

    # Quente sem ser guia (AVISO): quente e funcao, nao popularidade. So guias
    # — sintese, mapas de ramo, portas de entrada — merecem toda sessao.
    for e in quentes:
        if not e["guia"]:
            warnings.append(f"quente sem `guia: true` (conteudo em toda sessao?): {e['rel']}")

    # Guia fora de circulacao ainda quente (AVISO): o ramo dormiu, o custo ficou.
    for e in quentes:
        if e["guia"] and e["status"] in INATIVO:
            warnings.append(f"guia `{e['status']}` ainda quente (custa toda sessao): {e['rel']}")

    # Indice reverso para orfas
    incoming: dict[str, int] = {e["rel"]: 0 for e in entries}
    for e in entries:
        for href in e["links"]:
            if href in incoming:
                incoming[href] += 1
    for e in entries:
        if e["is_index"] or e["guia"]:
            continue  # indice/guia e ponto de partida: nao ser citado e o normal
        if incoming[e["rel"]] == 0 and not e["links"]:
            warnings.append(f"orfa (sem links de/para): {e['rel']}")

    # Status 'a validar' antigo (AVISO)
    today = date.today()
    for e in entries:
        if e["status"] in {"a validar", "to validate", "a-validar"} and e["updated"]:
            try:
                age = (today - date.fromisoformat(e["updated"])).days
                if age > STALE_DAYS:
                    warnings.append(f"status '{e['status']}' ha {age}d: {e['rel']}")
            except ValueError:
                pass

    # Confianca baixa, lacunas, frontmatter (AVISO)
    for e in entries:
        if e["confidence"] in {"baixa", "low"}:
            warnings.append(f"confianca baixa: {e['rel']}")
        if e["gap"]:
            warnings.append(f"lacuna (a investigar): {e['rel']}")
        if not e["is_index"] and (not e["has_frontmatter"] or not e["updated"]):
            warnings.append(f"frontmatter incompleto (sem updated): {e['rel']}")

    # Léxico: vigência válida (ERRO) e correto_ref que resolve p/ errado|deprecated (AVISO)
    VIGENCIAS = {"", "canonical", "deprecated", "errado", "ambiguo"}
    # Vocabulario de terceiro que colide com o nosso: confianca do extrator do graphify
    # (EXTRACTED|INFERRED|AMBIGUOUS) descreve a duvida de quem leu, nao a vigencia do
    # termo, que e declarada por humano. Mensagem propria porque "vigencia invalida"
    # esconde a causa. Ver references/graphify.md.
    CONFIANCA_UPSTREAM = {"extracted", "inferred", "ambiguous"}
    for e in entries:
        if not (e["type"] == "termo" or e["rel"].startswith(("lexico/", "lexicon/"))):
            continue
        if e["vigencia"] not in VIGENCIAS:
            if e["vigencia"] in CONFIANCA_UPSTREAM:
                errors.append(f"'{e['vigencia']}' é confiança do extrator do graphify, "
                              f"não vigência de termo — vigência é declarada por humano "
                              f"(use canonical|deprecated|errado|ambiguo); traduza na "
                              f"borda, ver references/graphify.md: {e['rel']}")
            else:
                errors.append(f"vigência inválida '{e['vigencia']}' "
                              f"(use canonical|deprecated|errado|ambiguo): {e['rel']}")
        if e["vigencia"] in {"errado", "deprecated"}:
            ref = str(e["correto_ref"] or "")
            if not ref:
                warnings.append(f"léxico '{e['vigencia']}' sem correto_ref: {e['rel']}")
            elif ref not in by_rel and not (root / ref).exists():
                warnings.append(f"correto_ref nao resolve ({ref}): {e['rel']}")

    # Medicao: afirmacao sobre o mundo fora do repo (inventario, grafo, benchmark).
    # Sem data ela e lida como atual; sem receita ninguem consegue re-medir, e o unico
    # jeito de saber se ainda vale e re-medir. O estado observado (commit, corte, regiao)
    # e o que diz CONTRA O QUE a medicao vale — recomendado, nem sempre nomeavel.
    # Nao vale para afirmacao sobre o proprio repo: ali o git ja sabe, e carimbo a mao
    # so cria campo facil de bater e dificil de merecer.
    MEDICAO = {"medicao", "measurement"}
    for e in entries:
        if e["type"] not in MEDICAO:
            continue
        if not e["medido_em"]:
            errors.append(f"medicao sem `medido_em`: sem data ela e lida como atual: {e['rel']}")
        if not e["receita"]:
            errors.append(f"medicao sem `receita`: se nao da para re-medir, e fonte "
                          f"imutavel (`raw/`), nao medicao: {e['rel']}")
        if not e["estado_observado"]:
            warnings.append(f"medicao sem `estado_observado` (commit, data de corte, "
                            f"regiao): contra o que ela vale? {e['rel']}")

    # --- Indice: o unico arquivo pago em toda sessao ---------------------------
    # Ate aqui o linter nunca olhou para ele (e ainda o isenta da checagem de orfa).
    # As tres checagens abaixo tornam cobravel o que SKILL.md ja manda: indice e
    # mapa, subpasta que cresce ganha README, e o mapa nao repete o que o README
    # da colecao ja lista.
    indice_rel = str(cfg.get("index", "README.md")).strip() or "README.md"
    indice_path = root / indice_rel
    if indice_path.exists():
        kb = indice_path.stat().st_size / 1024
        teto = float(cfg.get("indice_max_kb", INDICE_MAX_KB) or INDICE_MAX_KB)
        aviso = float(cfg.get("indice_aviso_kb", INDICE_AVISO_KB) or INDICE_AVISO_KB)
        if kb > teto:
            errors.append(f"indice {indice_rel} tem {kb:.1f} KB (teto {teto:.0f} KB): "
                          f"mapa virou sintese — uma linha por colecao; o estado vai "
                          f"para o README da colecao (ou para overview.md)")
        elif kb > aviso:
            warnings.append(f"indice {indice_rel} tem {kb:.1f} KB (aviso acima de "
                            f"{aviso:.0f} KB): custa em toda sessao, revise se e mapa")

    # Pasta tematica que cresceu e nao tem README proprio (AVISO)
    por_pasta: dict[str, list[str]] = {}
    for e in entries:
        pasta = PurePosixPath(e["rel"]).parent.as_posix()
        if pasta in {".", ""} or pasta.startswith(("_", ".")):
            continue
        por_pasta.setdefault(pasta, []).append(e["rel"])
    minimo = int(cfg.get("readme_por_pasta_min", README_POR_PASTA_MIN)
                 or README_POR_PASTA_MIN)
    for pasta, rels in sorted(por_pasta.items()):
        docs = [r for r in rels if not r.lower().endswith("/readme.md")]
        if len(docs) >= minimo and f"{pasta}/README.md" not in by_rel:
            warnings.append(f"pasta '{pasta}/' tem {len(docs)} entradas e nenhum "
                            f"README.md: sem porta de entrada, o indice raiz engorda "
                            f"para compensar")

    # Indice relistando o que o README da colecao ja lista (AVISO): fork silencioso
    # — duas listas do mesmo conteudo divergem, e a do indice e a que apodrece.
    indice_entry = by_rel.get(indice_rel)
    if indice_entry:
        for pasta, rels in sorted(por_pasta.items()):
            col_readme = by_rel.get(f"{pasta}/README.md")
            if not col_readme:
                continue
            repetidos = [h for h in indice_entry["links"]
                         if h in col_readme["links"] and h.startswith(f"{pasta}/")]
            if repetidos:
                warnings.append(f"indice relista {len(repetidos)} link(s) que "
                                f"{pasta}/README.md ja lista: deixe o roteamento no "
                                f"indice e a lista na colecao ({repetidos[0]}...)")

    # Titulos duplicados (AVISO). Indices ficam de fora: todo README se chama
    # "README" — cobrar isso so gera ruido proporcional ao numero de colecoes.
    seen: dict[str, list[str]] = {}
    for e in entries:
        if e["is_index"]:
            continue
        seen.setdefault(e["title"].lower(), []).append(e["rel"])
    for title, rels in seen.items():
        if len(rels) > 1:
            warnings.append(f"titulo duplicado '{title}': {', '.join(rels)}")

    # Copias de conflito (AVISO). O Drive nao funde edicoes simultaneas: guarda as
    # duas e numera uma. Numa base em mundo drive isso e o sinal de que duas pessoas
    # editaram a mesma entrada — compare com a original e funda.
    for e in entries:
        name = PurePosixPath(e["rel"]).name
        if CONFLICT_COPY_RE.search(name):
            warnings.append(f"possivel copia de conflito do sincronizador: {e['rel']} "
                            f"— compare com a original e funda")

    print(f"[lint] base '{root.name}' | {len(entries)} entradas | "
          f"{len(errors)} erro(s), {len(warnings)} aviso(s)")
    for x in errors:
        print(f"  ERRO  {x}")
    for x in warnings:
        print(f"  aviso {x}")
    if not errors and not warnings:
        print("  tudo limpo ✓")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
