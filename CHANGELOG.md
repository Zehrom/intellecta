# Changelog

Todas as mudanças notáveis desta skill são registradas aqui.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o versionamento segue [SemVer](https://semver.org/lang/pt-BR/). A versão vigente
fica em [`VERSION`](VERSION) (fonte única); o build a carimba no rodapé da wiki,
no cabeçalho do `llms.txt` e em cada registro do `rag-index.jsonl`. Ao subir o
`VERSION`, mova o que estiver em _Não lançado_ para a nova seção datada.

## [0.2.0] — 2026-06-18

### Adicionado
- Testes para os scripts (`tests/`): harness Node de `inlineMd`
  (negrito+código, wikilink, restauração de placeholder adjacente a dígitos) e
  smoke test do `build-wiki.py` (índice fora das entradas, `total`, backlinks,
  contagem de órfãs). Ambos rodam no CI.
- Proveniência de versão no `llms.txt` (linha de detalhe) e em cada registro do
  `rag-index.jsonl` (campo `skill_version`), além do rodapé da wiki.
- Este `CHANGELOG.md`.
- Wiki: card "Economia de tokens" no hero (index-first vs dump, com legenda do
  custo por pergunta) e assinatura ZEHROM no rodapé das páginas.

### Corrigido
- `build-wiki.py` deixou de contar o índice (`README.md` ou o configurado em
  `.kb.yml`) como entrada — ele inflava o `total` e aparecia como "Readme" na
  sidebar/grafo. Agora alinhado ao `tokens-kb.py`, que já o excluía.
- `inlineMd` reescrito com placeholders de código: negrito/itálico que contêm
  `código` voltam a renderizar, asteriscos dentro de código não viram ênfase, e
  passou a suportar wikilinks `[[id]]`/`[[id|rótulo]]`.

## [0.1.0]

### Adicionado
- Skill `knowledge`: base de conhecimento Markdown-first configurável por `.kb.yml`.
- `build-wiki.py`: wiki HTML estática e pesquisável (busca, grafo, temas, dark
  mode), `llms.txt` e `rag-index.jsonl` derivados dos `.md`.
- `init-kb.py`: adoção de projeto existente com presets (dev/pessoal/docs).
- `lint-kb.py`, `frontmatter-kb.py`, `tokens-kb.py`: linter, normalização de
  frontmatter e prova da economia index-first.
- `mcp-kb.py`: servidor MCP em stdlib puro expondo a base a qualquer cliente.
- Mermaid vendorizado para a wiki rodar 100% offline (`file://`).
- CI (GitHub Actions): sintaxe, sync EN↔PT dos READMEs e smokes de build/MCP.
