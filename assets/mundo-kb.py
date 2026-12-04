"""Mundo da base — onde mora a fonte da verdade: local, drive ou ponte.

Uso:
    python mundo-kb.py <base>                         # estado (em ponte: o que a sincronizacao faria)
    python mundo-kb.py <base> --where                 # so o caminho real da base (p/ agentes e scripts)
    python mundo-kb.py <base> --sync [--prefer local|drive] [--force] [--write]
    python mundo-kb.py <base> --to local|drive|ponte [--drive <caminho>] [--prefer ..] [--write]

Tres mundos, declarados no .kb.yml (`mundo`/`world`):

  local  (padrao) a base mora na pasta do projeto, como sempre foi.
  drive  a base mora numa pasta sincronizada do Google Drive; no projeto fica so o
         `.kb.yml`, como ponteiro. Todo script do Intellecta segue o ponteiro.
  ponte  uma copia de cada lado — a local (no git, onde o agente trabalha) e a do
         Drive (onde o time le e edita) — reconciliadas por `--sync`.

`--to` migra entre quaisquer dois mundos, nos dois sentidos: local -> drive leva a
base e deixa o ponteiro; drive -> local traz de volta; ponte entra e sai de
qualquer um. Numa pasta sem `.kb.yml`, `--to drive --drive X` conecta o projeto a
uma base que ja mora no Drive (cria o ponteiro).

O Drive e uma PASTA, nao uma API: o Google Drive para computador ja sincroniza, o
Intellecta so precisa saber onde ela esta. `drive:` aceita o caminho como voce o
ve ("Drives compartilhados/Time/kb", "Meu Drive/Projetos/kb") e o resolve em cada
maquina — letra do disco, idioma do Drive (My Drive / Meu Drive / Mi unidad) e Mac
incluidos. Caminho absoluto tambem vale (OneDrive, Dropbox, um NAS). Drive em
lugar nao detectado: INTELLECTA_DRIVE=<raiz do Drive>.

Seguranca da ponte (3 vias contra o estado da ultima rodada, guardado por maquina
em `.kb-ponte/`, que se auto-ignora no git):
  - mudou de um lado so -> copia para o outro;
  - mudou dos dois lados -> CONFLITO: nada e sobrescrito; resolva e rode de novo, ou
    `--prefer local|drive`. Excecao: `log.md` (append-only) e mesclado por linha;
  - apagado de um lado -> a copia do outro vai para `.kb-ponte/lixeira/`, nunca some;
  - um lado vazio, ou apagamento em massa -> aborta (Drive desmontado nao apaga a
    base); `--force` passa por cima do apagamento em massa, nunca do lado vazio;
  - a wiki gerada, .git e lixo de SO/Drive nao viajam.
Dry-run por padrao; `--write` aplica.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import string
import sys
import time
from pathlib import Path, PurePosixPath

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MUNDOS = {"local": "local", "drive": "drive", "ponte": "ponte", "bridge": "ponte"}
# Pasta-raiz do Drive em cada idioma: o .kb.yml grava o que o autor ve, e quem tem
# o Drive noutro idioma resolve para a sua.
MY_DRIVE = ("My Drive", "Meu Drive", "Mi unidad")
SHARED_DRIVES = ("Shared drives", "Drives compartilhados", "Unidades compartidas")
STATE_DIR = ".kb-ponte"
STATE_FILE = "estado.json"
SKIP_DIRS = {".git", STATE_DIR, "__pycache__", "node_modules", ".obsidian"}
SKIP_FILES = {"desktop.ini", ".ds_store", "thumbs.db", "icon\r"}
SKIP_SUFFIXES = (".tmp", ".swp", "~", ".gdoc", ".gsheet", ".gslides", ".gdraw",
                 ".gform", ".gmap", ".gsite", ".gjam", ".glink")
# Base que e a raiz de um projeto de codigo nao vai para o Drive: a ponte levaria o
# codigo junto. Mova a base para uma subpasta antes.
PROJECT_MARKERS = ("package.json", "pyproject.toml", "setup.py", "go.mod", "Cargo.toml",
                   "pom.xml", "build.gradle", "composer.json", "Gemfile")
MASS_DELETE = 0.25  # apagar mais que isso dos arquivos rastreados numa rodada exige --force
LIST_MAX = 10


# ── .kb.yml ──────────────────────────────────────────────────────────────────

def read_cfg(folder: Path) -> dict:
    """So as chaves que o mundo usa. Mesmo parser raso do build-wiki.py."""
    cfg = {"mundo": "", "drive": "", "pasta_wiki": "wiki"}
    f = folder / ".kb.yml"
    if not f.exists():
        return cfg
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"\s+#.*$", "", raw.rstrip())
        if not line.strip() or line[0] in " \t" or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = {"world": "mundo", "wiki_dir": "pasta_wiki"}.get(key.strip(), key.strip())
        if key in cfg:
            cfg[key] = val.strip().strip("\"'")
    return cfg


def mundo_of(folder: Path) -> str | None:
    """local | drive | ponte; None quando a pasta nem tem .kb.yml."""
    if not (folder / ".kb.yml").exists():
        return None
    raw = read_cfg(folder)["mundo"].lower() or "local"
    if raw not in MUNDOS:
        raise SystemExit(f"[mundo] valor desconhecido 'mundo: {raw}' em {folder / '.kb.yml'} "
                         f"(use local, drive ou ponte)")
    return MUNDOS[raw]


def with_keys(text: str, updates: dict) -> str:
    """Troca/acrescenta chaves de topo no texto do .kb.yml, preservando o resto."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    names = {"mundo": "mundo|world", "drive": "drive"}
    for key, val in updates.items():
        pat = re.compile(rf"^({names[key]})(\s*:\s*)(.*?)(\s+#.*)?$")
        for i, line in enumerate(lines):
            m = pat.match(line)
            if m:
                lines[i] = f"{m.group(1)}{m.group(2)}{val}{m.group(4) or ''}"
                break
        else:
            lines.append(f"{key}: {val}")
    return nl.join(lines) + nl


# ── Onde esta o Drive ────────────────────────────────────────────────────────

def drive_roots() -> list[Path]:
    """Raizes do Google Drive para computador nesta maquina (as que contem My Drive /
    Shared drives em algum idioma). INTELLECTA_DRIVE manda, quando definido."""
    env = os.environ.get("INTELLECTA_DRIVE", "").strip()
    if env:
        return [Path(env).expanduser()]
    home = Path.home()
    cands: list[Path] = []
    if os.name == "nt":
        cands += [Path(f"{c}:\\") for c in string.ascii_uppercase[3:]]  # D: .. Z:
        cands.append(home)  # modo espelho: ~\My Drive
    elif sys.platform == "darwin":
        cs = home / "Library" / "CloudStorage"
        if cs.is_dir():
            cands += sorted(cs.glob("GoogleDrive-*"))
        cands.append(Path("/Volumes/GoogleDrive"))
    else:
        cands += [home / "GoogleDrive", home / "google-drive", home / "Google Drive"]
    out = []
    for c in cands:
        try:
            if any((c / h).is_dir() for h in MY_DRIVE + SHARED_DRIVES):
                out.append(c)
        except OSError:
            pass
    return out


def _heads(head: str) -> tuple:
    for group in (MY_DRIVE, SHARED_DRIVES):
        if head.casefold() in {g.casefold() for g in group}:
            return group
    return (head,)


def resolve_drive(spec: str, create: bool = False) -> Path | None:
    """Caminho real de `drive:` nesta maquina. create=True aceita destino ainda
    inexistente (a base vai ser levada para la), desde que a ancora exista: o
    My Drive, ou o drive compartilhado — esse nao se cria pelo sistema de arquivos."""
    spec = (spec or "").strip()
    if not spec:
        return None
    p = Path(os.path.expandvars(spec)).expanduser()
    if p.is_absolute():
        return p if p.exists() or (create and p.parent.is_dir()) else None
    parts = PurePosixPath(spec.replace("\\", "/")).parts
    heads = _heads(parts[0])
    keep = 2 if heads == SHARED_DRIVES else 1  # Shared drives/<Drive> e a ancora
    cands = [(r.joinpath(h, *parts[1:]), r.joinpath(h, *parts[1:keep]))
             for r in drive_roots() for h in heads]
    for c, _ in cands:
        if c.exists():
            return c
    if create:
        for c, anchor in cands:
            if anchor.is_dir():
                return c
    return None


def to_spec(path: Path) -> str:
    """Caminho absoluto -> forma portavel ("Drives compartilhados/Time/kb") quando
    esta dentro de um Drive detectado; senao fica absoluto."""
    env = bool(os.environ.get("INTELLECTA_DRIVE", "").strip())
    for r in drive_roots():
        try:
            rel = path.resolve().relative_to(r.resolve())
        except (ValueError, OSError):
            continue
        if rel.parts and (env or _heads(rel.parts[0]) != (rel.parts[0],)):
            return rel.as_posix()
    return str(path)


def unreachable(folder: Path, spec: str) -> str:
    roots = drive_roots()
    seen = ", ".join(str(r) for r in roots) or "nenhuma"
    if not spec:
        return f"[mundo] {folder}: 'mundo: drive' sem a chave 'drive:' no .kb.yml."
    return (f"[mundo] a base {folder} mora no Drive ('drive: {spec}'), mas a pasta nao foi "
            f"encontrada nesta maquina. Raizes do Drive detectadas: {seen}. O Google Drive "
            f"para computador esta rodando e com acesso a essa pasta? Se o Drive estiver "
            f"noutro lugar, defina INTELLECTA_DRIVE=<raiz do Drive>.")


def resolve_base(folder: Path) -> Path:
    """O que os outros scripts chamam: a pasta onde as entradas estao de fato.
    Em mundo drive segue o ponteiro; nos demais, a propria pasta."""
    folder = Path(folder).resolve()
    if mundo_of(folder) != "drive":
        return folder
    spec = read_cfg(folder)["drive"]
    target = resolve_drive(spec)
    if target is None:
        raise SystemExit(unreachable(folder, spec))
    return target.resolve()


# ── Arquivos que viajam ──────────────────────────────────────────────────────

def travels(name: str) -> bool:
    low = name.lower()
    return not (low in SKIP_FILES or low.startswith("~$") or low.startswith(".~lock")
                or low.endswith(SKIP_SUFFIXES))


def scan(root: Path, wiki_dir: str) -> dict:
    """casefold(rel) -> (rel, caminho). Chave sem caixa: Windows, Mac e o proprio
    Drive tratam A.md e a.md como o mesmo arquivo."""
    out = {}
    if not root.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        top = Path(dirpath) == root
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and not d.startswith(".tmp.drive")
                       and not (top and d == wiki_dir)]
        for fn in filenames:
            if not travels(fn):
                continue
            p = Path(dirpath) / fn
            rel = p.relative_to(root).as_posix()
            out[rel.casefold()] = (rel, p)
    return out


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sig(path: Path) -> list:
    st = path.stat()
    return [st.st_size, st.st_mtime_ns]


def digest(path: Path, rec: dict | None, side: str) -> str:
    """sha com atalho: se tamanho+mtime batem com a ultima rodada, o conteudo e o de
    entao — no Drive em modo streaming, isso evita baixar a base inteira a cada sync."""
    if rec and rec.get(side) == sig(path):
        return rec["sha"]
    return sha(path)


def copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    try:
        shutil.copystat(src, dst)
    except OSError:
        pass  # alguns sistemas de arquivos virtuais recusam metadados; o conteudo basta


def to_trash(root: Path, path: Path, rel: str, stamp: str) -> None:
    dst = root / STATE_DIR / "lixeira" / stamp / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(dst))


def is_log(rel: str) -> bool:
    return rel.casefold() == "log.md"


def merge_log(local: str, drive: str) -> str:
    """log.md e append-only: o do Drive inteiro + as linhas que so o local tem."""
    seen = set(drive.splitlines())
    extra = [ln for ln in local.splitlines() if ln.strip() and ln not in seen]
    if not extra:
        return drive
    return drive.rstrip("\n") + "\n" + "\n".join(extra) + "\n"


def code_project(folder: Path) -> str | None:
    for m in PROJECT_MARKERS:
        if (folder / m).exists():
            return m
    hit = next(iter(list(folder.glob("*.sln")) + list(folder.glob("*.csproj"))), None)
    return hit.name if hit else None


# ── Estado da ponte (por maquina) ────────────────────────────────────────────

def load_state(local: Path, drive: Path) -> dict:
    f = local / STATE_DIR / STATE_FILE
    try:
        st = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    # Estado de outro destino nao serve de base: com ele, um Drive novo e vazio
    # pareceria "tudo apagado do outro lado".
    if st.get("drive") != str(drive):
        return {}
    return st.get("files", {})


def save_state(local: Path, drive: Path, files: dict) -> None:
    d = local / STATE_DIR
    d.mkdir(exist_ok=True)
    (d / ".gitignore").write_text("*\n", encoding="utf-8")  # estado e por maquina
    (d / STATE_FILE).write_text(
        json.dumps({"drive": str(drive), "files": files}, ensure_ascii=False, indent=1),
        encoding="utf-8")


def record(lp: Path, dp: Path, rel: str) -> dict:
    return {"rel": rel, "sha": sha(lp), "l": sig(lp), "d": sig(dp)}


# ── Sincronizacao (ponte) ────────────────────────────────────────────────────

def sync(local: Path, drive: Path, wiki_dir: str, write: bool,
         prefer: str | None = None, force: bool = False) -> dict:
    """Reconcilia as duas copias em 3 vias. Devolve o relatorio; aplica se write."""
    rep = {k: [] for k in ("push", "pull", "del_drive", "del_local", "merged",
                           "conflicts", "errors")}
    rep["same"], rep["aborted"] = 0, None
    files = load_state(local, drive)
    L, D = scan(local, wiki_dir), scan(drive, wiki_dir)

    if files and not D:
        rep["aborted"] = (f"o lado do Drive ({drive}) esta vazio mas ja teve {len(files)} "
                          f"arquivos — Drive desmontado ou sem acesso? Nada foi feito.")
        return rep
    if files and not L:
        rep["aborted"] = (f"a copia local ({local}) esta vazia mas ja teve {len(files)} "
                          f"arquivos. Nada foi feito; para trazer do Drive, use --to.")
        return rep

    plan = []  # (acao, chave, rel, sha local, sha drive)
    for k in sorted(set(L) | set(D) | set(files)):
        b = files.get(k)
        rel = (L.get(k) or D.get(k) or (b["rel"],))[0]
        try:
            l = digest(L[k][1], b, "l") if k in L else None
            d = digest(D[k][1], b, "d") if k in D else None
        except OSError as e:  # Drive offline com arquivo so na nuvem, permissao...
            rep["errors"].append(f"{rel}: ilegivel ({e.__class__.__name__}) — pulado")
            if b:
                plan.append(("keep", k, rel, None, None))
            continue
        base = b["sha"] if b else None
        if l == d:
            action = "same" if l else "gone"
        elif l == base:
            action = "del_local" if d is None else "pull"
        elif d == base:
            action = "del_drive" if l is None else "push"
        elif l and d and is_log(rel):
            action = "merged"
        elif prefer == "local":
            action = "del_drive" if l is None else "push"
        elif prefer == "drive":
            action = "del_local" if d is None else "pull"
        else:
            action = "conflicts"
        plan.append((action, k, rel, l, d))

    dels = sum(1 for p in plan if p[0] in ("del_drive", "del_local"))
    if files and dels > 3 and dels > MASS_DELETE * len(files) and not force:
        rep["aborted"] = (f"{dels} de {len(files)} arquivos seriam apagados numa rodada so — "
                          f"parece acidente (pasta movida, Drive parcial). Confira e, se for "
                          f"isso mesmo, rode de novo com --force.")
        return rep

    stamp = time.strftime("%Y%m%d-%H%M%S")
    new_files = {}
    for action, k, rel, l, d in plan:
        if action == "keep":
            new_files[k] = files[k]
            continue
        if action == "gone":
            continue
        if action == "same":
            rep["same"] += 1
            if write:  # sha ja conhecido: nada e relido
                new_files[k] = {"rel": L[k][0], "sha": l, "l": sig(L[k][1]), "d": sig(D[k][1])}
            continue
        if action == "conflicts":
            rep["conflicts"].append((rel, L.get(k, (None, None))[1], D.get(k, (None, None))[1]))
            if k in files:
                new_files[k] = files[k]  # segue pendente, com a mesma base
            continue
        rep[action].append(rel)
        if not write:
            continue
        try:
            if action == "push":
                lp = L[k][1]
                dp = D[k][1] if k in D else drive / rel
                copy(lp, dp)
                new_files[k] = {"rel": rel, "sha": l, "l": sig(lp), "d": sig(dp)}
            elif action == "pull":
                dp = D[k][1]
                lp = L[k][1] if k in L else local / rel
                copy(dp, lp)
                new_files[k] = {"rel": rel, "sha": d, "l": sig(lp), "d": sig(dp)}
            elif action == "del_drive":
                to_trash(drive, D[k][1], D[k][0], stamp)
            elif action == "del_local":
                to_trash(local, L[k][1], L[k][0], stamp)
            elif action == "merged":
                lp, dp = L[k][1], D[k][1]
                text = merge_log(lp.read_text(encoding="utf-8"), dp.read_text(encoding="utf-8"))
                lp.write_text(text, encoding="utf-8")
                dp.write_text(text, encoding="utf-8")
                new_files[k] = record(lp, dp, rel)
        except (OSError, UnicodeDecodeError) as e:
            rep["errors"].append(f"{rel}: {action} falhou ({e})")
            if k in files:
                new_files[k] = files[k]
    if write:
        save_state(local, drive, new_files)
    return rep


def changed(rep: dict) -> int:
    return sum(len(rep[k]) for k in ("push", "pull", "del_drive", "del_local", "merged"))


def summary(rep: dict) -> str:
    """Uma linha — para o hook de sessao."""
    if rep["aborted"]:
        return f"ABORTADO: {rep['aborted']}"
    parts = []
    for key, label in (("pull", "do Drive"), ("push", "para o Drive"),
                       ("del_local", "apagados aqui"), ("del_drive", "apagados no Drive"),
                       ("merged", "log mesclado")):
        if rep[key]:
            parts.append(f"{len(rep[key])} {label}")
    if rep["conflicts"]:
        parts.append(f"{len(rep['conflicts'])} CONFLITO(S): "
                     + ", ".join(r for r, _, _ in rep["conflicts"][:5]))
    if rep["errors"]:
        parts.append(f"{len(rep['errors'])} erro(s)")
    return "; ".join(parts) or "em dia"


def print_report(rep: dict, write: bool) -> None:
    if rep["aborted"]:
        print(f"  ABORTADO: {rep['aborted']}")
        return

    def show(key: str, label: str) -> None:
        items = rep[key]
        if not items:
            return
        print(f"  {label}: {len(items)}")
        for rel in items[:LIST_MAX]:
            print(f"      {rel}")
        if len(items) > LIST_MAX:
            print(f"      ... +{len(items) - LIST_MAX}")

    verb = "" if write else " (faria)"
    show("push", f"local -> Drive{verb}")
    show("pull", f"Drive -> local{verb}")
    show("del_drive", f"apagado aqui, vai p/ a lixeira do Drive{verb}")
    show("del_local", f"apagado no Drive, vai p/ a lixeira local{verb}")
    show("merged", f"log mesclado por linha{verb}")
    print(f"  iguais: {rep['same']}")
    if rep["conflicts"]:
        print(f"  CONFLITOS: {len(rep['conflicts'])} — mudaram dos dois lados; nada foi sobrescrito")
        for rel, lp, dp in rep["conflicts"]:
            print(f"    ! {rel}")
            print(f"        local: {lp or '(apagado)'}")
            print(f"        drive: {dp or '(apagado)'}")
        print("    resolva (deixe os dois lados iguais) e rode de novo, ou --prefer local|drive")
    for e in rep["errors"]:
        print(f"  erro: {e}")


# ── Migracao entre mundos ────────────────────────────────────────────────────

def place(src: Path, dst: Path, wiki_dir: str, src_wins: bool | None,
          back: bool = True) -> tuple:
    """Plano para `dst` conter tudo de `src` (menos .kb.yml, tratado a parte).
    Arquivo que difere: src_wins True copia src -> dst; False copia dst -> src (so se
    `back`, isto e, se o lado de origem tambem pode ser escrito); None e conflito.
    -> (copiar [(rel, de, para)], iguais, mesclar [(rel, src, dst)], conflitos [rel])."""
    S, T = scan(src, wiki_dir), scan(dst, wiki_dir)
    todo, same, merge, conflicts = [], 0, [], []
    for k, (rel, sp) in S.items():
        if k == ".kb.yml":
            continue
        if k not in T:
            todo.append((rel, sp, dst / rel))
            continue
        tp = T[k][1]
        if sha(sp) == sha(tp):
            same += 1
        elif is_log(rel):
            merge.append((rel, sp, tp))
        elif src_wins is True:
            todo.append((rel, sp, tp))
        elif src_wins is False:
            if back:
                todo.append((rel, tp, sp))
        else:
            conflicts.append(rel)
    return todo, same, merge, conflicts


def apply_place(todo: list, merge: list, back: bool = True) -> None:
    for _, sp, dp in todo:
        copy(sp, dp)
    for _, src, dst in merge:
        text = merge_log(src.read_text(encoding="utf-8"), dst.read_text(encoding="utf-8"))
        dst.write_text(text, encoding="utf-8")
        if back:
            src.write_text(text, encoding="utf-8")


def build_state(local: Path, drive: Path, wiki_dir: str) -> int:
    L, D = scan(local, wiki_dir), scan(drive, wiki_dir)
    files = {}
    for k in set(L) & set(D):
        if sha(L[k][1]) == sha(D[k][1]):
            files[k] = record(L[k][1], D[k][1], L[k][0])
    save_state(local, drive, files)
    return len(files)


def cut_local(local: Path, drive: Path, wiki_dir: str) -> tuple:
    """Deixa a pasta local so com o ponteiro. Remove apenas o que tem copia IDENTICA
    no Drive, conferida arquivo a arquivo; o resto fica e e reportado."""
    L, D = scan(local, wiki_dir), scan(drive, wiki_dir)
    removed, kept = 0, []
    for k, (rel, lp) in L.items():
        if k == ".kb.yml":
            continue
        if k in D and sha(lp) == sha(D[k][1]):
            lp.unlink()
            removed += 1
        else:
            kept.append(rel)
    for dirpath, dirnames, filenames in os.walk(local, topdown=False):
        p = Path(dirpath)
        if p == local or set(p.relative_to(local).parts) & (SKIP_DIRS | {wiki_dir}):
            continue
        try:
            p.rmdir()  # so sai se ficou vazia
        except OSError:
            pass
    st = local / STATE_DIR / STATE_FILE
    if st.exists():
        st.unlink()
    return removed, kept


def cmd_to(folder: Path, target: str, spec_arg: str, prefer: str | None,
           write: bool, force: bool) -> int:
    cur = mundo_of(folder)
    cfg = read_cfg(folder)
    wiki = cfg["pasta_wiki"]
    spec = to_spec(Path(spec_arg)) if spec_arg and Path(spec_arg).expanduser().is_absolute() \
        else (spec_arg or cfg["drive"])
    tag = "WRITE" if write else "dry-run"
    print(f"[mundo] {folder}: {cur or 'sem base'} -> {target} | modo {tag}")

    if cur == target:
        if target == "ponte":
            if spec_arg and spec != cfg["drive"]:
                print("  ja esta em ponte com outro destino. Para trocar, volte para local "
                      "(--to local) e entre em ponte de novo com o --drive novo.")
                return 1
            return cmd_sync(folder, prefer, write, force)
        print(f"  ja esta em {target}. Nada a fazer.")
        return 0
    if cur is None and not spec:
        print("  sem .kb.yml aqui. Para trazer uma base do Drive: --to local|ponte|drive "
              "--drive <caminho>.")
        return 1
    if not spec:
        print("  falta o destino: passe --drive <caminho no Drive> "
              "(ex.: \"Drives compartilhados/Time/kb\").")
        return 1

    pushing = cur == "local"  # a verdade sai daqui para o Drive
    drive = resolve_drive(spec, create=pushing)
    if drive is None:
        print("  " + unreachable(folder, spec))
        return 1
    drive = drive.resolve()
    if drive == folder or folder in drive.parents or drive in folder.parents:
        print(f"  o destino {drive} e a propria base (ou esta dentro/acima dela).")
        return 1
    print(f"  drive: {spec} -> {drive}")
    src_wins = {"local": pushing, "drive": not pushing}.get(prefer) if prefer else None

    # ── local -> ponte | drive: leva a base ──
    if pushing:
        marker = code_project(folder)
        if marker:
            print(f"  {folder} parece a raiz de um projeto de codigo ({marker}): a ponte "
                  f"levaria o codigo junto. Mova a base para uma subpasta antes.")
            return 1
        if drive.exists() and any(drive.iterdir()) and not (drive / ".kb.yml").exists():
            print(f"  {drive} ja tem arquivos e nao e uma base Intellecta. Use uma pasta "
                  f"vazia (ou inexistente) no Drive.")
            return 1
        todo, same, merge, conflicts = place(folder, drive, wiki, src_wins)
        print(f"  copiar para o Drive: {len(todo)} | ja iguais: {same} | log mesclado: {len(merge)}")
        if conflicts:
            print(f"  CONFLITOS: {len(conflicts)} arquivos diferem dos que ja estao no Drive:")
            for rel in conflicts[:LIST_MAX]:
                print(f"    ! {rel}")
            print("  nada foi feito. Decida o lado com --prefer local|drive.")
            return 1
        if target == "drive":
            print("  depois: a pasta local fica so com o .kb.yml (ponteiro); cada arquivo "
                  "so sai daqui depois de conferido, identico, no Drive.")
        if not write:
            print("  (dry-run — rode com --write para aplicar)")
            return 0
        drive.mkdir(parents=True, exist_ok=True)
        apply_place(todo, merge)
        text = with_keys((folder / ".kb.yml").read_text(encoding="utf-8"),
                         {"mundo": target, "drive": spec})
        (folder / ".kb.yml").write_text(text, encoding="utf-8")
        (drive / ".kb.yml").write_text(text, encoding="utf-8")
        if target == "ponte":
            n = build_state(folder, drive, wiki)
            print(f"  pronto: ponte ativa, {n} arquivos iguais dos dois lados.")
            print("  rode o Curador (curador-kb.py <projeto> --write) para sincronizar no "
                  "inicio e no fim de cada sessao.")
            return 0
        removed, kept = cut_local(folder, drive, wiki)
        print(f"  pronto: a base mora no Drive. {removed} arquivos locais removidos "
              f"(identicos no Drive); a pasta local agora e o ponteiro.")
        for rel in kept:
            print(f"    ficou aqui (sem copia identica no Drive): {rel}")
        return 0

    # ── ponte -> drive | local: primeiro reconcilia, depois corta ──
    if cur == "ponte":
        rep = sync(folder, drive, wiki, write, prefer, force)
        print_report(rep, write)
        if rep["aborted"] or rep["conflicts"] or rep["errors"]:
            print("  migracao parada: a ponte precisa estar limpa antes de sair dela.")
            return 1
        if target == "drive":
            print("  depois: a pasta local fica so com o .kb.yml (ponteiro).")
        else:
            print("  depois: a copia local vira a fonte da verdade; a do Drive fica onde "
                  "esta, sem sincronizar (avise o time ou arquive-a).")
        if not write:
            print("  (dry-run — rode com --write para aplicar)")
            return 0
        text = with_keys((folder / ".kb.yml").read_text(encoding="utf-8"), {"mundo": target})
        (folder / ".kb.yml").write_text(text, encoding="utf-8")
        if target == "drive":
            (drive / ".kb.yml").write_text(text, encoding="utf-8")
            removed, kept = cut_local(folder, drive, wiki)
            print(f"  pronto: a base mora no Drive. {removed} arquivos locais removidos.")
            for rel in kept:
                print(f"    ficou aqui (sem copia identica no Drive): {rel}")
        else:
            st = folder / STATE_DIR / STATE_FILE
            if st.exists():
                st.unlink()
            print("  pronto: a base voltou a ser local.")
        return 0

    # ── drive (ou pasta sem base) -> ponte | local | drive: traz do Drive ──
    if not (drive / ".kb.yml").exists():
        print(f"  {drive} nao e uma base Intellecta (sem .kb.yml).")
        return 1
    src_text = (drive / ".kb.yml").read_text(encoding="utf-8")
    if target == "drive":  # pasta sem base: so cria o ponteiro
        print("  criar o ponteiro .kb.yml aqui; nada e copiado.")
        if not write:
            print("  (dry-run — rode com --write para aplicar)")
            return 0
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".kb.yml").write_text(with_keys(src_text, {"mundo": "drive", "drive": spec}),
                                        encoding="utf-8")
        print("  pronto: projeto conectado a base do Drive.")
        return 0
    back = target == "ponte"  # em local, o Drive fica intocado
    todo, same, merge, conflicts = place(drive, folder, wiki, src_wins, back)
    print(f"  trazer do Drive: {len(todo)} | ja iguais: {same} | log mesclado: {len(merge)}")
    if conflicts:
        print(f"  CONFLITOS: {len(conflicts)} arquivos locais diferem dos do Drive:")
        for rel in conflicts[:LIST_MAX]:
            print(f"    ! {rel}")
        print("  nada foi feito. Decida o lado com --prefer local|drive.")
        return 1
    if target == "local":
        print("  a copia do Drive fica onde esta, sem sincronizar.")
    if not write:
        print("  (dry-run — rode com --write para aplicar)")
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    apply_place(todo, merge, back)
    text = with_keys(src_text, {"mundo": target, "drive": spec})
    (folder / ".kb.yml").write_text(text, encoding="utf-8")
    if target == "ponte":
        (drive / ".kb.yml").write_text(text, encoding="utf-8")
        n = build_state(folder, drive, wiki)
        print(f"  pronto: ponte ativa, {n} arquivos iguais dos dois lados.")
        print("  rode o Curador (curador-kb.py <projeto> --write) para sincronizar no "
              "inicio e no fim de cada sessao.")
    else:
        print("  pronto: a base agora e local.")
    return 0


def cmd_sync(folder: Path, prefer: str | None, write: bool, force: bool) -> int:
    if mundo_of(folder) != "ponte":
        print(f"[mundo] {folder} nao esta em ponte — so a ponte sincroniza.")
        return 1
    cfg = read_cfg(folder)
    drive = resolve_drive(cfg["drive"])
    if drive is None:
        print(unreachable(folder, cfg["drive"]))
        return 1
    print(f"[mundo] ponte {folder} <-> {drive} | modo {'WRITE' if write else 'dry-run'}")
    rep = sync(folder, drive.resolve(), cfg["pasta_wiki"], write, prefer, force)
    print_report(rep, write)
    if not write and changed(rep):
        print("  (dry-run — rode com --write para aplicar)")
    return 1 if rep["aborted"] or rep["conflicts"] else 0


def cmd_status(folder: Path) -> int:
    cur = mundo_of(folder)
    print(f"[mundo] {folder}")
    if cur is None:
        print("  sem .kb.yml — nao e uma base. Para conectar a uma base do Drive: "
              "--to drive --drive <caminho>.")
        return 1
    cfg = read_cfg(folder)
    print(f"  mundo: {cur}")
    if cfg["drive"]:
        d = resolve_drive(cfg["drive"])
        print(f"  drive: {cfg['drive']} -> {d or 'NAO ENCONTRADO nesta maquina'}")
    if cur == "drive":
        try:
            print(f"  as entradas moram em: {resolve_base(folder)}")
        except SystemExit as e:
            print(f"  {e}")
            return 1
    if cur == "ponte":
        return cmd_sync(folder, None, False, False)
    return 0


def main() -> int:
    argv = sys.argv[1:]
    opts = {"--to", "--drive", "--prefer"}
    pos, i = [], 0
    while i < len(argv):
        if argv[i] in opts:
            i += 2
            continue
        if not argv[i].startswith("--"):
            pos.append(argv[i])
        i += 1

    def opt(name: str) -> str:
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else ""

    folder = Path(pos[0]).resolve() if pos else Path.cwd()
    write, force = "--write" in argv, "--force" in argv
    prefer = opt("--prefer").lower() or None
    if prefer not in (None, "local", "drive"):
        print("--prefer aceita local ou drive")
        return 2
    if "--where" in argv:
        print(resolve_base(folder))
        return 0
    if "--to" in argv:
        target = MUNDOS.get(opt("--to").lower())
        if not target:
            print("--to aceita local, drive ou ponte")
            return 2
        return cmd_to(folder, target, opt("--drive"), prefer, write, force)
    if "--sync" in argv:
        return cmd_sync(folder, prefer, write, force)
    return cmd_status(folder)


if __name__ == "__main__":
    sys.exit(main())
