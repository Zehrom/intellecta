"""Ciclo de vida do mundo da base (mundo-kb.py) sobre um Google Drive falso.

O "Drive" e uma pasta temporaria com `Meu Drive/` dentro, apontada por
INTELLECTA_DRIVE — o mesmo que o Google Drive para computador monta. Cobre:
  - `drive:` portavel: "My Drive/..." resolve para "Meu Drive/..." (idioma do Drive);
  - local -> ponte, e a sincronizacao de 3 vias: mudou de um lado, mudou do outro,
    log.md mesclado por linha, conflito sem sobrescrever, --prefer, apagamento indo
    para a lixeira, Drive "desmontado" abortando sem apagar nada;
  - Curador em ponte: hooks SessionStart + SessionEnd, contrato e lembrete;
  - ponte -> drive: a pasta local vira ponteiro e lint, build, MCP e Curador o seguem
    (wiki gerada no ponteiro, nunca no Drive);
  - conectar um projeto novo a base do Drive, e drive -> local de volta;
  - local -> drive direto, e a recusa de levar a raiz de um projeto de codigo;
  - aviso do linter para copia de conflito do sincronizador.

Uso:  python tests/test-mundo-kb.py   (exit 0 = passou, 1 = falhou)
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ASSETS = Path(__file__).resolve().parent.parent / "assets"
failures = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global failures
    if not cond:
        failures += 1
    print(f"  {'ok  ' if cond else 'FAIL'} {label}" + (f" — {detail}" if detail and not cond else ""))


def run(script: str, *args, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ASSETS / script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", input=stdin)


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        gd = tmp / "gd"
        (gd / "Meu Drive").mkdir(parents=True)
        os.environ["INTELLECTA_DRIVE"] = str(gd)
        spec = importlib.util.spec_from_file_location("mundo_kb", ASSETS / "mundo-kb.py")
        mundo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mundo)

        proj = tmp / "proj"
        kb = proj / "kb"
        drv = gd / "Meu Drive" / "Time" / "kb"
        write(kb / ".kb.yml", "nome: t\nidioma: pt-BR  # comentario fica\n")
        write(kb / "README.md", "# Indice\n\n- [A](decisoes/a.md)\n")
        write(kb / "decisoes" / "a.md", "# A\n\ncorpo a\n")
        write(kb / "log.md", "- 2026-10-01 criou a\n")
        write(kb / "wiki" / "index.html", "<html>gerado</html>")

        print("[test] resolucao do drive")
        check("'My Drive/...' resolve para 'Meu Drive/...'",
              mundo.resolve_drive("My Drive/Time/kb", create=True) == drv)
        check("destino inexistente sem create -> None",
              mundo.resolve_drive("My Drive/Time/kb") is None)
        check("caminho absoluto dentro do Drive vira forma portavel",
              mundo.to_spec(drv) == "Meu Drive/Time/kb", mundo.to_spec(drv))

        print("[test] local -> ponte")
        r = run("mundo-kb.py", kb, "--to", "ponte", "--drive", "My Drive/Time/kb")
        check("dry-run nao escreve", r.returncode == 0 and not drv.exists(), r.stdout + r.stderr)
        r = run("mundo-kb.py", kb, "--to", "ponte", "--drive", "My Drive/Time/kb", "--write")
        check("--write sai com 0", r.returncode == 0, r.stdout + r.stderr)
        check("entradas copiadas para o Drive", (drv / "decisoes" / "a.md").exists())
        check("wiki gerada nao viaja", not (drv / "wiki").exists())
        kbtxt = (kb / ".kb.yml").read_text(encoding="utf-8")
        check(".kb.yml ganha mundo: ponte e drive:, preservando o resto",
              "mundo: ponte" in kbtxt and "drive: My Drive/Time/kb" in kbtxt
              and "# comentario fica" in kbtxt, kbtxt)
        check(".kb.yml igual dos dois lados", (drv / ".kb.yml").read_text(encoding="utf-8") == kbtxt)
        check("estado da ponte se auto-ignora no git",
              (kb / ".kb-ponte" / ".gitignore").read_text(encoding="utf-8").strip() == "*")

        print("[test] sincronizacao de 3 vias")
        write(kb / "decisoes" / "a.md", "# A\n\ncorpo a, editado no local\n")
        write(drv / "decisoes" / "b.md", "# B\n\nnovo no drive\n")
        (kb / "log.md").write_text("- 2026-10-01 criou a\n- 2026-10-02 local\n", encoding="utf-8")
        (drv / "log.md").write_text("- 2026-10-01 criou a\n- 2026-10-02 drive\n", encoding="utf-8")
        r = run("mundo-kb.py", kb, "--sync", "--write")
        check("sync sai com 0", r.returncode == 0, r.stdout)
        check("edicao local chega ao Drive",
              "editado no local" in (drv / "decisoes" / "a.md").read_text(encoding="utf-8"))
        check("entrada nova do Drive chega ao local", (kb / "decisoes" / "b.md").exists())
        log_l = (kb / "log.md").read_text(encoding="utf-8")
        check("log.md mesclado por linha, igual dos dois lados",
              "local" in log_l and "drive" in log_l
              and log_l == (drv / "log.md").read_text(encoding="utf-8"), log_l)
        r = run("mundo-kb.py", kb, "--sync")
        check("segunda rodada: em dia", "iguais: 5" in r.stdout and "->" not in r.stdout.split("\n", 1)[1],
              r.stdout)

        write(kb / "decisoes" / "a.md", "# A\n\nversao local\n")
        write(drv / "decisoes" / "a.md", "# A\n\nversao do drive, maior\n")
        r = run("mundo-kb.py", kb, "--sync", "--write")
        check("conflito: exit 1 e listado", r.returncode == 1 and "decisoes/a.md" in r.stdout, r.stdout)
        check("conflito nao sobrescreve nenhum lado",
              "versao local" in (kb / "decisoes" / "a.md").read_text(encoding="utf-8")
              and "drive, maior" in (drv / "decisoes" / "a.md").read_text(encoding="utf-8"))
        r = run("mundo-kb.py", kb, "--sync", "--prefer", "drive", "--write")
        check("--prefer drive resolve", r.returncode == 0
              and "drive, maior" in (kb / "decisoes" / "a.md").read_text(encoding="utf-8"), r.stdout)

        (drv / "decisoes" / "b.md").unlink()
        r = run("mundo-kb.py", kb, "--sync", "--write")
        trash = list((kb / ".kb-ponte" / "lixeira").rglob("b.md"))
        check("apagado no Drive -> lixeira local, nao some",
              not (kb / "decisoes" / "b.md").exists() and len(trash) == 1, r.stdout)
        r = run("lint-kb.py", kb)
        check("lixeira da ponte nao vira entrada", "| 2 entradas" in r.stdout, r.stdout)  # README + a

        hidden = drv.parent / "kb-escondido"
        drv.rename(hidden)
        drv.mkdir()
        r = run("mundo-kb.py", kb, "--sync", "--write")
        check("Drive vazio aborta sem apagar o local",
              r.returncode == 1 and "ABORTADO" in r.stdout and (kb / "decisoes" / "a.md").exists(),
              r.stdout)
        drv.rmdir()
        hidden.rename(drv)

        print("[test] Curador com base em ponte")
        r = run("curador-kb.py", proj, "--write")
        settings = json.loads((proj / ".claude" / "settings.json").read_text(encoding="utf-8"))
        check("hooks SessionStart e SessionEnd instalados",
              "SessionStart" in settings["hooks"] and "SessionEnd" in settings["hooks"], r.stdout)
        check("contrato fala da ponte", "ponte" in (proj / "CLAUDE.md").read_text(encoding="utf-8"))
        write(drv / "decisoes" / "c.md", "# C\n")
        r = run("curador-kb.py", proj, "--remind")
        check("lembrete sincroniza antes de ler",
              "[Intellecta · Ponte]" in r.stdout and (kb / "decisoes" / "c.md").exists(), r.stdout)

        print("[test] ponte -> drive (a pasta local vira ponteiro)")
        r = run("mundo-kb.py", kb, "--to", "drive", "--write")
        check("sai com 0", r.returncode == 0, r.stdout + r.stderr)
        left = sorted(p.relative_to(kb).as_posix() for p in kb.rglob("*")
                      if p.is_file() and ".kb-ponte" not in p.parts and "wiki" not in p.parts)
        check("so o .kb.yml fica na pasta local", left == [".kb.yml"], str(left))
        check("Drive tem tudo", (drv / "decisoes" / "c.md").exists() and (drv / "README.md").exists())
        r = run("mundo-kb.py", kb, "--where")
        check("--where da o caminho no Drive", Path(r.stdout.strip()) == drv.resolve(), r.stdout)
        r = run("lint-kb.py", kb)
        check("lint segue o ponteiro", "| 3 entradas" in r.stdout, r.stdout)  # README + a + c
        r = run("build-wiki.py", kb)
        check("build segue o ponteiro", r.returncode == 0, r.stderr)
        check("wiki gerada no ponteiro, nao no Drive",
              (kb / "wiki" / "data" / "search-index.js").exists() and not (drv / "wiki").exists())
        check("llms.txt no Drive, junto das entradas", (drv / "llms.txt").exists())
        msgs = "\n".join(json.dumps(m) for m in (
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "kb_index", "arguments": {}}})) + "\n"
        r = run("mcp-kb.py", kb, stdin=msgs)
        check("MCP segue o ponteiro", "decisoes/c" in r.stdout, r.stdout[-400:] + r.stderr)
        r = run("curador-kb.py", proj, "--remind")
        check("lembrete da o caminho real no Drive", drv.as_posix() in r.stdout, r.stdout)

        print("[test] projeto novo se conecta; drive -> local")
        kb2 = tmp / "proj2" / "kb"
        r = run("mundo-kb.py", kb2, "--to", "drive", "--drive", str(drv), "--write")
        check("ponteiro criado com drive: portavel",
              r.returncode == 0 and "drive: Meu Drive/Time/kb"
              in (kb2 / ".kb.yml").read_text(encoding="utf-8"), r.stdout)
        r = run("mundo-kb.py", kb2, "--to", "local", "--write")
        check("drive -> local traz as entradas",
              r.returncode == 0 and (kb2 / "decisoes" / "a.md").exists(), r.stdout)
        check("mundo vira local", "mundo: local" in (kb2 / ".kb.yml").read_text(encoding="utf-8"))
        check("Drive fica intocado", (drv / "decisoes" / "a.md").exists()
              and "mundo: drive" in (drv / ".kb.yml").read_text(encoding="utf-8"))

        print("[test] local -> drive direto; recusas")
        kb3 = tmp / "proj3" / "kb"
        write(kb3 / ".kb.yml", "nome: tres\n")
        write(kb3 / "notas" / "x.md", "# X\n")
        r = run("mundo-kb.py", kb3, "--to", "drive", "--drive", "Meu Drive/Tres", "--write")
        check("local -> drive num passo so", r.returncode == 0
              and (gd / "Meu Drive" / "Tres" / "notas" / "x.md").exists()
              and not (kb3 / "notas").exists(), r.stdout)
        code = tmp / "app"
        write(code / ".kb.yml", "nome: app\n")
        write(code / "package.json", "{}")
        r = run("mundo-kb.py", code, "--to", "ponte", "--drive", "Meu Drive/App", "--write")
        check("raiz de projeto de codigo nao vai para o Drive",
              r.returncode == 1 and not (gd / "Meu Drive" / "App").exists(), r.stdout)

        print("[test] linter: copia de conflito do sincronizador")
        write(drv / "decisoes" / "a (1).md", "# A\n\noutra versao\n")
        r = run("lint-kb.py", kb)
        check("aviso de copia de conflito", "copia de conflito" in r.stdout, r.stdout)

    print(f"\n[test] {failures} falha(s)" if failures else "\n[test] tudo verde ✓")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
