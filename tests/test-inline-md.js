// Testa inlineMd (e suas auxiliares) de assets/wiki/app.js sem um navegador.
//
// Por que existe: o render inline (negrito contendo `código`, wikilinks, e o
// quase-desastre da restauração de placeholders adjacente a dígitos) já quebrou
// e foi consertado na mão, sem rede de segurança. Este harness fixa os casos.
//
// Como funciona: app.js é um script de browser que toca o DOM no topo, então não
// dá para `require()`-lo. Em vez de duplicar as funções (que sairiam de sincronia),
// extraímos o texto-fonte das funções puras de app.js e as avaliamos num contexto
// vm com um `entries` controlável. app.js continua sendo a única fonte da verdade.
//
// Uso:  node tests/test-inline-md.js   (exit 0 = passou, 1 = falhou)

"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const APP = path.join(__dirname, "..", "assets", "wiki", "app.js");
const src = fs.readFileSync(APP, "utf8");

// Extrai o fonte de uma `function nome(...) { ... }` por contagem de chaves.
// Pressupõe chaves balanceadas no corpo (verdade para as funções puras que
// testamos — sem `{`/`}` literais desbalanceados em strings/regex).
function extractFn(name) {
  const head = src.indexOf("function " + name + "(");
  if (head === -1) throw new Error(`não encontrei function ${name} em app.js`);
  const open = src.indexOf("{", head);
  let depth = 0;
  for (let i = open; i < src.length; i++) {
    if (src[i] === "{") depth++;
    else if (src[i] === "}" && --depth === 0) return src.slice(head, i + 1);
  }
  throw new Error(`chave não fechou para function ${name}`);
}

// Contexto isolado com um `entries` mutável (inlineMd o consulta para wikilinks).
const sandbox = { entries: [], String, RegExp, Map, Set };
vm.createContext(sandbox);
for (const name of ["normalize", "escapeHtml", "highlight", "resolveWikilink", "inlineMd", "fmt"]) {
  vm.runInContext(extractFn(name), sandbox);
}
const { inlineMd, fmt } = sandbox;

// Troca o conjunto de entradas visível a inlineMd. Precisa substituir o array,
// não mutá-lo: resolveWikilink memoiza o índice pela identidade de `entries`.
function setEntries(list) { sandbox.entries = list; }

let failures = 0;
function check(label, got, want) {
  const ok = got === want;
  if (!ok) failures++;
  console.log(`  ${ok ? "ok  " : "FAIL"} ${label}`);
  if (!ok) {
    console.log(`       esperado: ${JSON.stringify(want)}`);
    console.log(`       obtido:   ${JSON.stringify(got)}`);
  }
}

console.log("[test] inlineMd / fmt");

// 1) Negrito contendo código: os ** devem casar mesmo com a crase no meio.
check("negrito com código",
  inlineMd("**texto `code`**"),
  "<strong>texto <code>code</code></strong>");

// 2) Itálico contendo código.
check("itálico com código",
  inlineMd("*texto `code`*"),
  "<em>texto <code>code</code></em>");

// 3) Asteriscos DENTRO de código não viram negrito/itálico (motivo do placeholder).
check("código protege asteriscos",
  inlineMd("`a*b*c`"),
  "<code>a*b*c</code>");

// 4) Dígitos logo após um span de código: a restauração não pode engolir os dígitos.
check("código seguido de dígitos",
  inlineMd("`x`42 e `y`"),
  "<code>x</code>42 e <code>y</code>");

// 4b) Tachado ~~...~~ vira <del>.
check("tachado",
  inlineMd("~~cortado~~"),
  "<del>cortado</del>");

// 5) Wikilink para entrada existente vira âncora interna.
setEntries([{ id: "foo" }]);
check("wikilink existente",
  inlineMd("[[foo]]"),
  '<a class="wikilink" data-id="foo" role="link" tabindex="0">foo</a>');

// 6) Wikilink com rótulo usa o rótulo como texto.
check("wikilink com rótulo",
  inlineMd("[[foo|Rótulo]]"),
  '<a class="wikilink" data-id="foo" role="link" tabindex="0">Rótulo</a>');

// 7) Wikilink para entrada inexistente cai para texto puro.
check("wikilink inexistente",
  inlineMd("[[ghost]]"),
  "ghost");

// 7a) Wikilink pelo slug final resolve para o id completo. É a forma dominante
// numa base real ([[fim-de-turno]], não [[questoes-abertas/fim-de-turno]]);
// exigir id exato fazia praticamente todo wikilink virar texto morto.
setEntries([{ id: "questoes-abertas/fim-de-turno",
             source: "questoes-abertas/fim-de-turno.md" }]);
check("wikilink por slug final",
  inlineMd("[[fim-de-turno]]"),
  '<a class="wikilink" data-id="questoes-abertas/fim-de-turno" role="link" tabindex="0">fim-de-turno</a>');

check("wikilink por id completo",
  inlineMd("[[questoes-abertas/fim-de-turno]]"),
  '<a class="wikilink" data-id="questoes-abertas/fim-de-turno" role="link" tabindex="0">questoes-abertas/fim-de-turno</a>');

check("wikilink por caminho com .md",
  inlineMd("[[questoes-abertas/fim-de-turno.md|turno]]"),
  '<a class="wikilink" data-id="questoes-abertas/fim-de-turno" role="link" tabindex="0">turno</a>');

// 7b) Slug disputado por duas entradas não resolve: link errado é pior que nenhum.
setEntries([{ id: "a/dupe", source: "a/dupe.md" },
            { id: "b/dupe", source: "b/dupe.md" }]);
check("wikilink com slug ambíguo vira texto",
  inlineMd("[[dupe]]"),
  "dupe");
check("wikilink ambíguo ainda resolve pelo id completo",
  inlineMd("[[a/dupe]]"),
  '<a class="wikilink" data-id="a/dupe" role="link" tabindex="0">a/dupe</a>');

// 8) Link http vira âncora externa; link relativo vira texto.
check("link http",
  inlineMd("[site](https://ex.com)"),
  '<a href="https://ex.com" target="_blank" rel="noopener">site</a>');
check("link relativo vira texto",
  inlineMd("[doc](../outro.md)"),
  "doc");

// 9) fmt() encadeia escape + highlight + inline: HTML é escapado antes do inline.
setEntries([]);
check("fmt escapa html",
  fmt("a < b e **forte**", ""),
  "a &lt; b e <strong>forte</strong>");

console.log(failures ? `\n[test] ${failures} falha(s)` : "\n[test] tudo verde ✓");
process.exit(failures ? 1 : 0);
