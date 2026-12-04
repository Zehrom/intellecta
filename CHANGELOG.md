# Changelog

Todas as mudanças notáveis desta skill são registradas aqui.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o versionamento segue [SemVer](https://semver.org/lang/pt-BR/). A versão vigente
fica em [`VERSION`](VERSION) (fonte única); o build a carimba no rodapé da wiki,
no cabeçalho do `llms.txt` e em cada registro do `rag-index.jsonl`. Ao subir o
`VERSION`, mova o que estiver em _Não lançado_ para a nova seção datada e acerte o
`version` de `.claude-plugin/plugin.json` (a CI cobra os dois iguais).

## [Não lançado]

## [0.12.0] — 2026-12-04

### Adicionado

- **Pacote para o diretório de plugins da OpenAI (ChatGPT + Codex).**
  `scripts/build-openai-package.py` gera `dist/intellecta-openai-<versão>.zip` a partir de
  `packaging/openai/plugin.json` (formato portável, com `extensions.com.openai.interface`). O
  ZIP leva a skill inteira em `skills/intellecta/`, porque lá não existe
  `${CLAUDE_PLUGIN_ROOT}`, e vai sem hooks, que o diretório público recusa: o Curador segue
  pelo contrato no `AGENTS.md`. Com `--check`, só valida (versão, limites dos campos, ícone,
  arquivos citados no `SKILL.md`, ausência de hooks) e roda na CI. Ícone quadrado novo em
  `media/icon.svg`.

### Corrigido

- `agents/openai.yaml` ainda chamava a skill de "Knowledge"; agora é Intellecta, em inglês.
- A entrada `skills/intellecta/SKILL.md` diz onde está a raiz quando o agente não expande
  `${CLAUDE_PLUGIN_ROOT}` (`../../SKILL.md`).

## [0.11.3] — 2026-12-04

### Corrigido

- **README conferido contra o código, nos 3 idiomas.** Os valores de `status` do exemplo
  (`aprovado`, que nenhum script conhece) viraram os que o código usa: `rascunho`,
  `consolidado`, `a validar`, `obsoleto`, `superseded` (o `models.md` também). Os comandos
  usam `<skill>/assets/...`, com uma nota dizendo onde fica a pasta em cada instalação (clone,
  plugin, `npx skills`). A seção do Curador conta o hook de fim de sessão da ponte e o modo
  plugin. A lista do linter ganhou os erros e avisos que faltavam. A estrutura do repo ganhou
  `VERSION`, changelogs, `NOTICE`, `tests/`, a CI e as checagens. A comparação deixou de dizer
  que só o Intellecta usa hooks: entrou o claude-mem, e o link do Talamus, que levava a uma
  lista, deu lugar ao mnemonic. A instalação manual no Codex aponta para `~/.agents/skills`.
  No pt-BR, voltaram a linha do `eval.md` e o link da comparação. O `curador.md` falava em
  sete categorias e listava oito.

## [0.11.2] — 2026-12-04

### Corrigido

- **O frontmatter do `SKILL.md` não era YAML válido.** A `description` trazia
  `Intellecta's curation: conversational` sem aspas; `: ` no meio de um escalar é erro de
  YAML, e o Claude Code descartava o frontmatter inteiro (aviso *Failed to parse YAML
  frontmatter*). Na instalação por plugin isso escondia a skill da lista do agente. O texto
  virou `Intellecta's curation — for conversational`, e o `check-plugin-manifest.py` agora
  recusa `: ` ou ` #` em escalar sem aspas no frontmatter dos dois `SKILL.md`.

## [0.11.1] — 2026-12-04

### Corrigido

- **A skill do plugin levava o nome da pasta do cache.** Instalada pelo marketplace, ela
  aparecia como `intellecta:0-11-0`: o plugin do Claude Code nomeia a skill pela pasta, não
  pelo `name` do frontmatter. Nova entrada `skills/intellecta/SKILL.md`, que aponta para o
  `SKILL.md` da raiz via `${CLAUDE_PLUGIN_ROOT}`; agora é `intellecta:intellecta`. O
  `check-plugin-manifest.py` cobra que a entrada exista e repita `name` e `description` da raiz.

## [0.11.0] — 2026-12-04

### Adicionado

- **Plugin do Claude Code com marketplace próprio.** Instala com `/plugin marketplace add
  Zehrom/intellecta` e `/plugin install intellecta@zehrom`, sem clone nem junction. O repo
  segue sendo a skill (o `SKILL.md` da raiz carrega como skill do plugin) e também é
  achado pelo `npx skills add Zehrom/intellecta`. O plugin traz os hooks do Curador em
  `hooks/hooks.json`, com `--remind --if-contract`: rodam em todo projeto e saem na hora
  onde o `CLAUDE.md`/`AGENTS.md` não tem o contrato. Novo `scripts/check-plugin-manifest.py`,
  na CI, cobra a versão do plugin igual ao `VERSION`, o marketplace, o nome no `SKILL.md`
  e os scripts citados nos hooks.

### Alterado

- **Curador sabe quando roda de um plugin.** `--remind`/`--sync` aceitam rodar sem o
  caminho do projeto (usam `CLAUDE_PROJECT_DIR` ou a pasta atual), `--if-contract` sai sem
  varrer a árvore quando o projeto não tem o contrato e, rodando do cache de plugins, o
  Curador não grava hook no `.claude/settings.json` (o caminho do cache muda a cada versão).

## [0.10.0] — 2026-12-04

### Adicionado

- **Python: checar, oferecer, nunca instalar calado.** Novo `references/python.md`, lido
  antes do primeiro script da sessão: detecta Python 3.10+ (inclusive o falso `python` da
  Microsoft Store, que sai com 9009), usa `py -3`/`python3` quando só eles existem, oferece
  o comando de instalação por sistema (`winget ... --scope user`, sem admin) e só roda com o
  sim do usuário; sem Python, segue só com o agente.

- **Mundo da base: local, Google Drive ou ponte.** Nova chave `mundo` no `.kb.yml`
  (`local` | `drive` | `ponte`, alias `world`/`bridge`) e novo `assets/mundo-kb.py`. Em
  `drive`, a base mora numa pasta do Google Drive e o projeto guarda só o `.kb.yml`
  como ponteiro — lint, build, tokens, eval, frontmatter, dossiê do Curador e o servidor
  MCP o seguem; a wiki é gerada no ponteiro, nunca no Drive. Em `ponte`, uma cópia de
  cada lado, reconciliadas por sincronização de 3 vias contra o estado da última rodada:
  conflito nunca sobrescreve, `log.md` é mesclado por linha, apagamento vai para
  `.kb-ponte/lixeira/`, lado vazio (Drive desmontado) ou apagamento em massa aborta.
  `--to` migra entre quaisquer dois mundos, nos dois sentidos, e conecta um projeto
  novo a uma base que já está no Drive. O Drive é tratado como pasta, não como API (sem
  OAuth, segue só stdlib); `drive:` é portável entre máquinas, letras de disco, macOS e
  idiomas do Drive (`My Drive` = `Meu Drive` = `Mi unidad`). O Curador passa a saber
  onde a base mora: o contrato diz, o lembrete do início de sessão entrega o caminho
  real e, em ponte, sincroniza antes — e um hook `SessionEnd` novo sincroniza ao sair.
  O linter avisa cópia de conflito do sincronizador (`x (1).md`). Referência:
  `references/mundo.md`; teste: `tests/test-mundo-kb.py`, na CI.

- **`CHANGELOG.en.md` e `CHANGELOG.es.md`**, traduções deste arquivo (que segue sendo a
  referência, em pt-BR — ao contrário das READMEs, onde o inglês é a referência). Novo
  `scripts/check-changelog-sync.py`, mesma lógica do `check-readme-sync.py` adaptada ao
  changelog: compara a espinha de headings entre os três arquivos e, adicionalmente,
  cobra que todo heading de versão (`## [x.y.z] — data`) seja **idêntico** nos três —
  número e data são fato, não prosa a traduzir. Rodando na CI.

### Corrigido

- **Hook do Curador sem Python não falha mais a cada sessão.** O comando termina em
  `; exit 0`, válido em Git Bash e PowerShell 5.1; rodar o Curador de novo atualiza o hook.

- **Instalação no README.** A junction do Windows criava `skills\knowledge`, mas a
  skill se chama `intellecta`; o clone em pt-BR apontava para `seu-usuario`. E o
  requisito de Python 3.10+ no PATH passa a ser dito, com o que a skill perde sem ele.

- **Curador com base fora do projeto** (`--base <caminho absoluto>`) caía com
  `ValueError` ao montar o caminho relativo; agora usa o caminho absoluto.

## [0.9.0] — 2026-09-24

### Adicionado

- **Orçamento do índice, cobrado pelo linter.** O `README.md` da base era o único
  arquivo pago em *toda* sessão e o único que o `lint-kb.py` nunca olhava — ele até o
  isentava da checagem de órfã. Três checagens novas: **índice acima do teto**
  (aviso > 6 KB, erro > 12 KB, ajustáveis por `indice_aviso_kb`/`indice_max_kb`),
  **pasta temática com 4+ entradas e sem `README.md` próprio**
  (`readme_por_pasta_min`) e **índice relistando link que o README da coleção já
  lista**. As três juntas descrevem o mesmo defeito por ângulos diferentes: o índice
  engorda para compensar coleções que nunca ganharam porta de entrada, e a lista
  duplicada no raiz é a que apodrece. Caso real que motivou: um índice de 30 KB
  (~8,8k tokens por sessão) que relistava 13 dos 29 documentos de uma coleção cujo
  próprio README já listava 28 — reduzido a 4 KB sem perder nada.

- **README em espanhol** (`README.es.md`), terceira tradução. O `check-readme-sync.py`
  deixa de ser pareado EN↔PT e passa a cobrar N idiomas contra o inglês como referência:
  idioma novo entra em `LANGS` e é cobrado igual; se o arquivo declarado não existir, o
  check falha em vez de passar em silêncio. Segue conferindo **espinha de seções**, não
  conteúdo — duas traduções podem ter as mesmas 19 seções e dizer coisas diferentes
  dentro delas, e isso continua sendo de quem edita.

- **Hook de pre-commit** (`lint-kb.py <base> --install-hook`). Escreve um `pre-commit` no
  repositorio da base que roda o linter **so** quando ha `.md` da base (ou o `.kb.yml` dela)
  no staged, e **barra o commit** se houver erro; `--no-verify` continua sendo o escape.
  Existe porque regra que ninguem chama nao e regra: uma base real carregou
  `max_quentes: 5` no `.kb.yml` por tres meses enquanto derivava para **34 quentes e um
  indice de 30 KB** — a configuracao estava certa o tempo todo, faltava alguem rodar. E a
  metade deterministica, o mesmo papel que o hook `SessionStart` faz no Curador. Respeita
  `core.hooksPath` (hook versionado) e nunca sobrescreve um `pre-commit` existente sem
  copia-lo para `pre-commit.pre-intellecta`.

### Corrigido

- **Link para dentro de submódulo git vira aviso, não erro.** O linter checava a
  existência do alvo no disco; quando o alvo mora num submódulo, isso depende da
  branch em que o submódulo está parado, então o mesmo link passa ou falha sem nada
  ter mudado na base. Caso real: três docs da base de um projeto apontam para
  `frontend/e2e/README.md`, que existe em `feat/e2e-tests`;
  com o front em `fix/login`, o hook barrou um commit que não tinha nada a ver.
  Os caminhos de submódulo agora saem do `.gitmodules` (versionado, independente do
  checkout) e um link que cai dentro de um deles vira **AVISO** nomeando o
  submódulo; link quebrado de verdade continua **ERRO**.

- **Título duplicado deixa de cobrar índices.** Todo `README.md` sem `title` no
  frontmatter se chama "readme"; numa base com muitas coleções isso virava um aviso
  único listando dezenas de arquivos, e o ruído crescia junto com a boa prática de
  dar `README.md` a cada pasta.

## [0.8.0] — 2026-09-12

### Adicionado

- **Espécie `medicao`** (`type: medicao`, cobrada pelo `lint-kb.py`). Afirmação sobre o
  mundo **fora do repo** — inventário enumerado de uma API, benchmark, recorte de dataset,
  grafo construído sobre um corpo. Fica entre `raw/` e entrada: imutável depois de tirada
  como o `raw/`, mas **produzida por você**, então carrega receita e envelhece. Exige
  `medido_em` e `receita` (ERRO) e recomenda `estado_observado` (AVISO). Não é coleção —
  mora onde o assunto mora e se declara no frontmatter.

  Deliberadamente **não** vale para afirmação sobre o código deste repo: ali o git já sabe
  quando o comportamento mudou, e carimbo escrito à mão é campo barato de bater e caro de
  merecer. Metadado só onde não existe fonte automática.

- **Contrato de borda para vocabulário de terceiro** (`references/graphify.md`). Um grafo
  do **graphify** é insumo do Curador — instrumento, nunca fonte da verdade nem caminho de
  recuperação. O documento fixa a tabela de tradução por `confidence` (`EXTRACTED` vira
  candidato a fato, `INFERRED` vira pergunta em `questoes-abertas/`, `AMBIGUOUS` cai), a
  junta pelo `id` da entidade, e a regra dura: **valor de upstream nunca escreve em campo
  nosso**. Registra também por que relação tipada e hiperaresta **não** pedem sintaxe nova
  — a primeira é campo de frontmatter (como `derives_from`), a segunda é uma entrada.
- **Ingestao do grafo como oitava dimensao do dossie** (`intellecta-kb.py`). Quando a
  base declara o bloco `graphify`, o dossie le o `graph.json` como **insumo** e traduz na
  borda: censo de entidades que a base cita sempre e nunca declarou (junta pelo `id`),
  fontes que o grafo viu e nao existem mais, arestas `INFERRED` viradas pergunta,
  `AMBIGUOUS` contadas e descartadas. Nenhuma lista corta em silencio — o total sempre
  aparece ao lado do que foi mostrado. Base sem o bloco nao ganha nenhuma linha nova.
- **Triagem do censo: o numero e o procedimento.** O censo passa a ordenar por
  **arquivos distintos** que citam o no — grau sozinho engana, porque citado 5x dentro do
  mesmo arquivo nao virou assunto da base — e separa explicitamente quem aparece em um
  arquivo so (mencao, nao entidade). O julgamento correspondente vira procedimento em
  `references/curador.md`: as tres perguntas antes de declarar, a pagina como colheita e
  nao redacao, lotes pequenos com re-medicao, e a proibicao de gerar stub em massa.

- **Bloco `graphify` no `.kb.yml`** (`references/models.md`): `out` e `spec`. O `spec`
  fixa contra qual versão do extrator a tabela de borda foi escrita — sem isso, uma
  mudança no enum upstream vira perda silenciosa de dados, sem erro.

### Corrigido

- **`lint-kb.py` deixa de esconder a colisão de vocabulário.** `AMBIGUOUS` do graphify
  (confiança de quem extraiu) caía na mesma mensagem genérica de `ambiguo` do léxico
  (propriedade declarada do termo). Os valores de confiança do extrator agora têm erro
  próprio, dizendo o que são e mandando traduzir na borda.

## [0.7.0] — 2026-09-11

### Alterado

- **Quente passa a ser função, não popularidade.** A dimensão de temperatura do
  `intellecta-kb.py` propunha quente por contagem de links de entrada, o que assume
  que importância = ser citado. Numa base com **entradas-índice** — a página que
  existe para dizer onde cada coisa mora — a métrica se inverte: o índice é ponto de
  partida, então quase ninguém aponta para ele, e é exatamente o que mais vale
  carregar em toda sessão. Medido numa base de 68 entradas: `mesa-varias-vozes` (19
  links de entrada), `discord-primeiro-livekit-depois` (16) e `spike-tts-cascata` (13)
  eram propostas para promover — as três são conteúdo; `adaptador-discord` (3),
  `mapa-de-ramos` (5) e `overview.md` (0) eram propostas para esfriar — as três são
  guias. O oposto do certo, com o número aparentemente a favor.
- **Campo novo `guia: true`** (alias `hub`): declara uma entrada-índice. Ortogonal ao
  `type` — `adaptador-discord` é ao mesmo tempo `type: componente` e guia, e pôr as
  duas coisas no mesmo campo forçaria escolher uma. Opcional como `lacuna` e
  `confidence`; o `frontmatter-kb.py` **não** o escreve em toda entrada. `overview.md`
  é guia implícito, por contrato da skill.
- **Declaração, nunca inferência.** Descartada a heurística de razão
  saída÷entrada alta: é circular (usa a mesma contagem que produziu o defeito) e uma
  entrada nova e bem linkada tem exatamente o mesmo formato de um hub.
- **Sem chave de configuração.** Cogitou-se `criterio_quente: funcao | centralidade`
  no `.kb.yml`; descartado por duplicar a semântica da skill em toda a documentação e
  no linter para um ganho que a declaração já dá: base de referência pura não declara
  guia nenhum, e a dimensão simplesmente para de propor promoção.
- **Centralidade rebaixada a observação, no eixo certo.** Grupo novo *Guias não
  declarados* no dossiê, que procura pelos links de **saída**. [Kleinberg
  (HITS, 1999)](https://en.wikipedia.org/wiki/HITS_algorithm) separa os dois papéis:
  *authority* é a página apontada por muitos — conteúdo; *hub* é a que aponta para
  muitos — a lista de recursos que guia até as authorities. Procurar hub no in-degree
  é perguntar às authorities se elas são hubs. O sinal é apontar para mais gente do
  que aponta para você. Observação, não recomendação: pode ser um mapa que ninguém
  marcou, ou só uma entrada bem conectada.
- **`max_quentes` muda de alvo.** O erro de estouro continua como grade de proteção,
  mas o limite de 5 deixa de ser arbitrário: uma base tem poucas portas de entrada
  por natureza. O dossiê avisa quando há mais guias declarados que o limite — ou a
  base tem ramos demais, ou `guia: true` virou etiqueta de importância.

### Adicionado

- **Dispensa para o guia deliberadamente frio.** Um guia de ramo dormente é porta
  de entrada legítima que ninguém atravessa hoje. Sem dispensa, o dossiê propunha
  esquentá-lo *toda passada, para sempre* — a recomendação que não se consegue
  encerrar vira ruído, e ruído treina a ignorar o dossiê inteiro (a mesma patologia
  do bug original, em outra roupa). A dispensa é `status` inativo (`obsoleto`,
  `arquivado`, `superseded`), não `temperatura: fria` escrito à mão: o
  `frontmatter-kb.py` tem `temperatura` no `FIELD_ORDER` e preenche `fria` em toda
  entrada, então esse valor não distingue decisão humana de preenchimento automático.
- **Aviso no linter: guia inativo ainda quente.** O defeito simétrico — o ramo
  dormiu e o custo por sessão ficou.
- **Aviso no linter: quente sem `guia: true`.** O defeito real não é a quantidade de
  quentes, é conteúdo carregado em toda sessão sem ser porta de entrada de nada —
  e até agora nada avisava sobre isso.
- Guias ficam **isentos da checagem de órfã**, como o índice já era: um ponto de
  partida que ninguém cita está se comportando corretamente.

### Corrigido

- **O caso especial `is_fixed_place` vira critério geral.** Ele fundia duas coisas
  distintas: *morar na raiz por contrato* (só o `overview.md`) e *ser hub* (guias em
  geral). Agora são `is_root_by_contract` (isenta de mal-alocada) e `is_guia` (rege a
  temperatura) — um guia de componente mora dentro da pasta do componente e continua
  sujeito à checagem de mal-alocada, como deve.

## [0.6.2] — 2026-09-11

### Corrigido

- **Exemplo de sintaxe em crase virava link.** Com o wikilink passando a contar
  (0.6.1), uma entrada que *documenta* a sintaxe — escrevendo `` `[[alvo]]` `` ou
  `` `[texto](x.md)` `` como exemplo, ou mostrando um bloco cercado — criava aresta
  fantasma no grafo e aviso de "wikilink sem destino". Encontrado pelo próprio linter
  novo, na primeira entrada real que explicava a convenção. Agora `build-wiki.py`,
  `lint-kb.py` e `intellecta-kb.py` removem blocos cercados (``` e ~~~) e trechos de
  crase **antes** de extrair links. Vale só para extração de link: o corpo renderizado
  na wiki e o texto usado no TF-IDF continuam intactos.
- Teste novo na fixture do build: uma entrada só com exemplos em crase e em bloco não
  produz nenhuma aresta, não gera backlink falso no alvo citado, e continua contando
  como órfã.

## [0.6.1] — 2026-09-11

### Corrigido

- **Wikilink não contava como link — em lugar nenhum.** Os quatro scripts e a wiki
  só enxergavam `[texto](caminho.md)`; `[[alvo]]` era invisível para o código,
  embora `references/adoption.md` e `references/curador.md` já mandassem usá-lo
  *"para os backlinks se formarem"*. A documentação estava certa e a implementação
  não. Pior: a resolução existente exigia **id exato**, e numa base real escreve-se
  `[[fim-de-turno]]`, não `[[questoes-abertas/fim-de-turno]]` — medido numa base de
  67 entradas, **51 alvos de wikilink, 0 resolviam**. Consequências que apareciam
  como se fossem defeitos da base:
  - **wiki**: todo `[[link]]` renderizava como texto morto, e `cited_by` ficava
    quase vazio (na mesma base, os backlinks saltaram de ~0 para 348);
  - **linter**: entradas bem ligadas eram acusadas de `orfa`;
  - **Curador**: centralidade zerada — *toda* entrada quente virava candidata a
    esfriar por "0 links de entrada" — e pares já ligados eram propostos de novo
    (dos 86 "links sugeridos" da mesma base, 69 já existiam).

  Agora há um índice de resolução comum aos quatro pontos, que aceita **id completo,
  caminho (com ou sem `.md`) e slug final**, é case-insensitive e ignora `|rótulo`
  e `#âncora`. Slug disputado por duas entradas **não resolve** — link errado é pior
  que link nenhum.
- **Wikilink sem destino virou AVISO no linter** (`wikilink sem destino [[x]]`), e
  ambiguidade também (`wikilink ambiguo [[x]]`). Aviso e não erro de propósito:
  `[[algo-que-ainda-vou-escrever]]` é um marcador legítimo, não um typo.
- **Curador parava de propor bobagem sobre o `overview.md`**: ele mora na raiz e é
  quente por contrato da skill, e ninguém linka para a síntese — então aparecia
  eternamente como "mal-alocada" e "esfriar (0 links de entrada)". Passa a ser
  ignorado nas duas dimensões.
- **`ci.yml` era YAML inválido desde 0.6.0.** O smoke do eval usava `printf` com
  quebras de linha reais, e as linhas de continuação dedentavam para fora do bloco
  `run: |`, invalidando o arquivo inteiro. Trocado por `\n` escapado.
- `mcp-kb.py` carregava um `LINK_RE` que nenhuma linha usava — removido, para não
  parecer que ali havia lógica de link.

### Adicionado

- Testes para o que quebrou: `tests/test-inline-md.js` cobre wikilink por slug, por
  id completo, por caminho com `.md`, e o slug ambíguo que não deve resolver;
  `tests/test-build-wiki.py` ganha uma entrada que linka por `[[slug]]` e um
  `[[fantasma]]` que precisa ser descartado sem quebrar; novo passo de CI prova que
  o linter conta wikilink como link e avisa (sem falhar) no alvo morto.

## [0.6.0] — 2026-09-11

### Adicionado

- **`eval-kb.py` — harness de roteamento.** O `tokens-kb.py` mede o *custo* do
  index-first **assumindo** que a entrada certa foi achada (a "uma entrada fria"
  da conta é o alvo informado). A afirmação que sustenta o método — o índice
  carrega sinal suficiente para *chegar* nela? — nunca era testada. Agora é:
  `--scaffold` cria `eval/questions.md` (perguntas + entrada-gabarito, escritas
  pela IA e versionadas), a montagem gera `eval/run.json` (gabarito + contabilidade)
  e `eval/picks.json` (**folha de respostas sem gabarito** — é o único arquivo que
  a IA abre ao rotear), e `--score` reporta **acerto de roteamento × custo em
  tokens**. Mede roteamento, não qualidade de resposta: auto-avaliação de resposta
  seria viés com cara de número. Cada erro nomeia uma entrada que existe e não foi
  alcançada — defeito do *índice*, que vira input da próxima passada do Curador.
  Protocolo e regras anti-vazamento em `references/eval.md`; smoke na CI.
- `eval/` entrou nas listas de exclusão de todos os scripts, para o gabarito não
  virar entrada da wiki nem aviso de órfã no linter.
- **`scripts/check-skill-size.py` + passo na CI.** Falha se o corpo do `SKILL.md`
  passar de 5k tokens (ou a `description` de 1024 chars) e avisa a partir de 85%.
  Existe porque o corpo cruzou o teto sem ninguém perceber: cada seção nova parecia
  barata sozinha. A correção que ele sugere é mover para `references/`, não cortar.
- **Collections `entidades/` e `analises/`, e `overview.md`.** `entidades/`
  (`type: entidade`, campos `aliases`/`kind`) dá um nó por pessoa/time/serviço/
  ferramenta que acumula fatos **datados e com fonte** — distinto de conceito
  (explica ideia) e de `lexico/` (decodifica palavra). `analises/`
  (`type: analise`, campo `derives_from`) são entradas de **segunda ordem**:
  não registram conhecimento novo, derivam conclusão de entradas existentes —
  é onde a base compõe em vez de só acumular. `overview.md` na raiz é a
  **síntese** (o `README.md` é o *mapa*): `frontmatter-kb.py` carimba
  `type: overview` + `temperatura: quente` automaticamente. Presets `dev` e
  `docs` do `init-kb.py` passam a pré-criar as duas pastas; templates novos em
  `references/models.md`.
- **Consultar virou operação de escrita.** O passo 7 do fluxo de consulta deixou
  de ser "sugira a atualização" e passou a ser um protocolo: resposta já contida
  numa entrada não escreve nada; resposta errada/velha **corrige** a entrada;
  síntese entre entradas vira `analises/`; beco sem saída vira stub
  `lacuna: true` (+ pergunta aberta); fato sobre alguém/algo nomeado entra na
  página de `entidades/`. Teto de uma entrada por consulta e nada é escrito sem
  dizer ao usuário o que foi arquivado e onde.
- **Ingest dialógico com propagação.** Novo sub-fluxo para material vindo de fora
  (documento, transcrição, paper), separado da captura rápida: estaciona em
  `raw/` intacto, **combina os takeaways com o usuário antes de escrever**, e
  fecha atualizando **todos os vizinhos que a fonte toca** — conceitos que ela
  confirma/contradiz, páginas de `entidades/` citadas, links nas duas pontas,
  stub de lacuna. Fonte que não move nada em volta provavelmente não foi lida.
- **Curador — contradições (7ª dimensão).** O dossiê (`intellecta-kb.py`) passa a
  sinalizar pares topicamente próximos que se contradizem, por três sinais léxicos:
  *valor divergente* (mesmo termo saliente com números/versões disjuntos — datas
  ignoradas), *polaridade oposta* (um lado nega o que o outro afirma sobre o mesmo
  termo) e *decisões vivas concorrentes* (duas decisões sobre o mesmo tema sem
  nenhuma marcada `superseded`). Cada item imprime **os dois trechos em conflito**,
  para o juízo sair do texto e não do score. Limiar em `--contra` (padrão 0.28).
  Documentado no `SKILL.md` (com o protocolo de resolução) e nas READMEs.
- **Léxico** — collection `lexico/` (`type: termo`) para decodificar termos/siglas/
  apelidos. Campos: `aliases`, `vigencia` (`canonical | deprecated | errado | ambiguo`),
  `significado`, `correto_ref`. O build emite `data/lexico.json` (índice de decode) e
  uma seção **Léxico** no topo do `llms.txt` (o agente decodifica antes de responder);
  `vigencia`/`aliases` também entram no `rag-index.jsonl`. O linter valida `vigencia`
  e a resolução de `correto_ref` para `errado`/`deprecated`. `SKILL.md` documenta a
  collection e a regra de decode no fluxo de consulta.
- **Curador — ciclo de vida.** O dossiê (`intellecta-kb.py`) ganha a dimensão
  `ciclo_de_vida`: propõe promover `rascunho` citado e robusto a `consolidado` e
  resolver `a validar` antigo (proposta, com o usuário no loop — status é juízo, não
  regex). O mapa semântico passa a exibir o `status` de cada entrada. `SKILL.md`
  documenta a 6ª dimensão e o passo de aplicar status no Curador.

### Mudado

- **"LLM-wiki" passa a ser categoria, não nome emprestado.** A tagline dizia
  "Intellecta é o curador LLM-Wiki", o que lia como se o produto cuidasse do
  padrão de outra pessoa. Agora o sujeito é o Intellecta ("constrói e cura uma
  LLM-wiki do seu projeto"), a seção do método abre pelos cinco princípios, e o
  crédito ao gist do Karpathy desceu para **Trabalho anterior**, no fim da seção
  — junto com os outros pais da forma (Zettelkasten, docs-as-code, A-MEM/NeurIPS
  2025, anterior ao gist). O crédito continua visível; o que muda é o registro:
  trabalho relacionado, não paternidade.
- **`SKILL.md` dividido por divulgação progressiva.** O corpo foi de ~8,8k para
  **~4,1k tokens** (recomendação do padrão Agent Skills: < 5k), mantendo no lugar
  o gatilho, as convenções e os dois fluxos de uso constante — captura e consulta.
  O resto virou `references/` lido sob demanda: `adoption.md` (criar/adotar +
  formato do `.kb.yml`), `collections.md` (`lexico/`, `entidades/`, `analises/`,
  `overview.md`), `ingest.md` (material de fora), `curador.md` (arrumação +
  contrato), `artifacts.md` (wiki/llms.txt/MCP) e `maintenance.md` (lint,
  frontmatter, Git). Nada de conteúdo foi cortado — só movido, com um resumo curto
  e o ponteiro no corpo. Um novo **mapa de referências** no topo do `SKILL.md` diz
  qual arquivo abrir em qual situação.
- **Renomeada a skill `knowledge` → `intellecta`** (comando `/intellecta`). Alinha
  comando/repo/produto à marca **Intellecta** (Zehrom). O auto-trigger continua pela
  `description` (knowledge base, KB, wiki…); `SERVER_NAME` do MCP → `"intellecta"`;
  junctions Claude/Codex recriadas como `intellecta`. Exemplos de `.kb.yml` (nome da
  pasta da base do usuário) seguem livres. Entradas antigas do changelog mantêm `/knowledge`.

### Corrigido

- `ci.yml` testava `docs/index.html`, mas o build escreve em `wiki/` desde a
  mudança de pasta padrão — a CI estava quebrada. Caminhos corrigidos.
- Rodapé do `llms.txt` e docstrings ainda diziam "skill knowledge"; agora
  "skill intellecta", alinhado ao rename.

## [0.5.1] — 2026-06-19

### Corrigido
- **Tachado** `~~texto~~` agora renderiza como `<del>` no `inlineMd` da wiki
  (antes aparecia literal). Teste adicionado.
- **Data do rodapé** passa a ser a data de **geração** do HTML, não a da entrada
  mais recente: `compute_stats` emite `generated` (hoje) e a assinatura do rodapé
  usa `KB_STATS.generated` (fallback para `updated` em índices antigos). A stat
  "Atualizada" do hero continua refletindo a última entrada.

## [0.5.0] — 2026-06-18

### Adicionado
- **Curador** — a curadoria ativa do Intellecta, em duas metades. (1) *Arrumação*
  conversada (a antiga seção "Intellecta — semantic tidy-up", agora rebatizada): o
  dossiê do `intellecta-kb.py` + o protocolo de fundir/mover/religar com confirmação.
  (2) *Contrato de persistência* — novo `assets/curador-kb.py`: garante que o
  conhecimento durável caia na base em vez de só na memória nativa.
- `curador-kb.py` (stdlib, dry-run por padrão, `--write`): anexa um bloco
  idempotente (entre marcadores `intellecta:curador`) ao `CLAUDE.md` **e**
  `AGENTS.md` do projeto e mescla um hook `SessionStart` no `.claude/settings.json`
  que roda `--remind` no início de cada sessão (reforço determinístico). Aditivo e
  seguro: não sobrescreve, não duplica, não estraga `settings.json` inválido.
  Opções: `--base`, `--lang`, `--no-hook`. `init-kb.py` sugere o comando no fim da adoção.
- **Curador multi-base.** `curador-kb.py` descobre todas as `.kb.yml` do projeto
  sozinho, lê o `role`/`papel` (pessoal/oficial) e a regra de `routing` de cada
  base, e escreve UM contrato listando-as com o roteamento (qual base usar por
  papel; promover pessoal → oficial ao amadurecer). O hook/`--remind` cobre todas.
  Sem config nova — lê as etiquetas que já existem nos `.kb.yml`.

### Mudado
- Seção de arrumação do `SKILL.md`/READMEs renomeada de "Intellecta — semantic
  tidy-up" para **"Curador"** (a marca Intellecta é o produto; Curador é a função
  de curadoria). `description` da skill atualizada.
- **Idioma é a primeira pergunta.** Ao criar/adotar uma base, o protocolo agora
  manda perguntar o idioma (`pt-BR` ou `en-US`) antes de escrever qualquer coisa
  (passo 0 da configuração) — exceto quando o `.kb.yml` já define `language`/`idioma`
  ou o usuário já disse. O valor flui pro `.kb.yml` e pros scripts via `--lang`.

## [0.4.0] — 2026-06-18

### Mudado
- **Rebrand para Intellecta.** O produto agora se chama **Intellecta** — o curador
  LLM-Wiki — aposentando o nome provisório anterior. Rebrand de *capa*, não de
  encanamento: títulos das duas READMEs e do `SKILL.md`, hero (`media/hero.svg`:
  wordmark, inicial do badge e alt), badge de CI e nome do repo/pasta de clone
  (`knowledge-skill` → `intellecta`), além do `references/mcp.json`.
- **Camadas de nome explicitadas** (nota no topo do `SKILL.md`): **Intellecta** =
  produto/marca; **LLM-Wiki** = método; `knowledge` = trigger funcional (a skill
  continua sendo acionada por `/knowledge`); *base de conhecimento*/`.kb.yml`/wiki
  = substrato. O `name:` da skill segue `knowledge` para preservar a descoberta
  por intenção — Intellecta é a identidade, não um comando novo.
- "Intellecta" deixa de designar só o modo de arrumação semântica e passa a ser o
  nome do todo; a arrumação vira a *assinatura* do Intellecta. `description`,
  scripts (`intellecta-kb.py`), comando e `.kb.yml` inalterados.

## [0.3.0] — 2026-06-18

### Adicionado
- **Intellecta** — modo de arrumação semântica conversada. Novo
  `assets/intellecta-kb.py` (read-only, stdlib puro): calcula similaridade por
  cosseno TF-IDF entre as entradas e emite um dossiê de candidatos em cinco
  grupos — quase-duplicatas, entradas mal-alocadas, links sugeridos, trocas de
  temperatura (por centralidade de links de entrada) e deriva do índice. Saída
  em Markdown ou `--json`; limiares ajustáveis (`--dup/--link/--margin/--top`).
  Segue a divisão da skill: o script é o esqueleto lexical; a IA lê só as
  entradas sinalizadas, descarta falsos positivos e confirma cada lote com o
  usuário antes de fundir/mover/religar.
- Seção "Intellecta" no `SKILL.md` (protocolo conversado: dossiê → julgar →
  conversar → aplicar com segurança → fechar o ciclo) e nas duas READMEs;
  gatilho adicionado à `description` da skill.
- **Mapa para varredura semântica** no dossiê (1 linha/entrada: caminho · título
  · resumo, por coleção) e passo "2b" do protocolo: a IA *é* o motor de
  embeddings. Em vez de plugar Ollama/sentence-transformers, o index-first
  entrega o mapa compacto e a própria IA pega as duplicatas/agrupamentos de
  vocabulário diferente que o TF-IDF não vê — zero dependência nova.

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
