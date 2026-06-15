---
name: knowledge
description: Cria, adota, consulta e mantem bases de conhecimento locais Markdown-first, configuraveis por projeto via .kb.yml. Substitui RAG localmente lendo o indice e indo direto na entrada certa, minimizando tokens. Use quando o usuario pedir base de conhecimento, knowledge base, KB, BdC, wiki/documentacao viva, registrar/consultar conhecimento de um projeto, consolidar fontes, decisoes, aprendizados, perguntas abertas, procedimentos, ou organizar conhecimento adquirido em arquivos Markdown pesquisaveis.
---

# Knowledge — Base de Conhecimento local

## Objetivo

Transformar conhecimento adquirido em arquivos Markdown estruturados, rastreaveis e faceis de buscar localmente — sem servico de RAG. A base e a fonte da verdade; o agente le um indice leve e abre apenas a entrada relevante, minimizando leitura e gasto de token.

Esta skill e **generica e configuravel**: nao impoe uma estrutura unica. Cada base define suas proprias convencoes uma vez, no arquivo `.kb.yml`, e a skill respeita dali em diante.

## Principio central: a base manda

Antes de aplicar qualquer convencao deste documento, **procure e leia o `.kb.yml` na raiz da base**. O que estiver la vence os defaults daqui. Os defaults abaixo so valem quando uma base nova esta sendo criada e o usuario nao especificou nada.

## Deteccao e configuracao (sempre primeiro)

1. Identifique a pasta da base alvo. Procure, na ordem: `.kb.yml` na raiz de uma pasta de conhecimento do projeto; pastas com nome `BaseDeConhecimento/`, `knowledge/`, `kb/`, `docs-md/`; ou o que o usuario apontar.
2. **Se existir `.kb.yml`**: leia-o e siga as convencoes dele (nome, idioma, estrutura, indice, papel, roteamento). Nao reorganize a base para outro padrao sem pedido explicito.
3. **Se NAO existir** mas houver uma base montada (ex.: `BaseDeConhecimento/` com README): trate como base existente, infira as convencoes a partir do que ja esta la e ofereca gravar um `.kb.yml` para fixa-las.
4. **Se for criar uma base nova**: pergunte (ou confirme defaults) e grave o `.kb.yml`. Decisoes a tomar na criacao:
   - **nome** da pasta raiz (ex.: `BaseDeConhecimento`, `knowledge`, `kb`)
   - **idioma** (default `pt-BR`)
   - **indice**: arquivo porta-de-entrada (default `README.md`)
   - **estrutura**: `numerada-tematica` | `tematica` | `plana`
   - **papel**: `unica` | `oficial` | `pessoal` (para projetos com mais de uma base)
   - **roteamento** (opcional): para onde conteudo amadurecido deve ser promovido

### `.kb.yml` — formato

```yaml
# Configuracao desta base de conhecimento
nome: BaseDeConhecimento      # nome da pasta raiz da base
idioma: pt-BR                 # idioma da documentacao
indice: README.md             # arquivo de indice / porta de entrada
estrutura: numerada-tematica  # numerada-tematica | tematica | plana
papel: oficial                # unica | oficial | pessoal
arquivo_legado: _arquivo/     # pasta para itens arquivados/desatualizados
artefatos_html: false         # se true, gera wiki HTML derivada do Markdown
# Opcional: regra de roteamento entre bases paralelas
roteamento:
  promove_para: ../Github/BaseDeConhecimento
  regra: "ideias/estrategia ficam aqui; doc consolidada vai para a base oficial"
```

## Estrutura (defaults, sobrepostos pelo .kb.yml)

Para `estrutura: numerada-tematica` (default recomendado, espelha um projeto maduro):

- `README.md` — indice: visao geral, mapa de temas, itens recentes, perguntas abertas.
- `01-...md`, `02-...md` — fundamentos numerados, lidos em ordem.
- subpastas tematicas (`fluxos/`, `arquitetura/`, `<frente>/`, ...) — cada uma com seu proprio `README.md` de indice quando crescer.
- `_arquivo/` — documentos arquivados (desatualizados ou redundantes), mantidos so para historico.

Para `estrutura: plana`: poucos arquivos `.md` por tema + um `README.md` indice. Use em bases pequenas.

Markdown e a fonte da verdade. HTML, SVG, PDF, SQL e JSON podem coexistir como anexos, mas nao substituem a entrada Markdown que os explica.

## Multiplas bases e roteamento

Um projeto pode ter mais de uma base **de proposito** (ex.: uma pessoal/estrategica e uma oficial/compartilhavel). Nesse caso:

- Cada base tem seu proprio `.kb.yml` com `papel` distinto.
- Nao force a fusao das bases. Mante-las separadas pode ser intencional.
- Use `roteamento` para promover conteudo amadurecido de uma base para outra, registrando a versao consolidada no destino.
- Ao gravar conhecimento novo, escolha a base pelo papel: raciocinio/estrategia/ideias em elaboracao na pessoal; referencia consolidada e compartilhavel na oficial.

## Fluxo de captura (gravar conhecimento)

Sempre que uma sessao produzir conhecimento reutilizavel (decisao, descoberta, procedimento, conceito, fonte), grave na base do projeto:

1. Decida a base (papel) e a subpasta tematica.
2. Crie uma entrada **atomica**: um assunto por arquivo, nome em kebab-case por assunto.
3. Extraia o que e reutilizavel — nao transcreva a conversa inteira.
4. Inclua frontmatter adequado ao uso da base:
   - **Com `artefatos_html: true`** (wiki HTML gerada): `id` (kebab-case estavel e unico), `title`, `type`, `collection`, `status`, `updated`, `owner`, `tags`, `favorite`.
   - **Sem HTML**: frontmatter minimo `title`, `type`, `status`, `updated`, `tags`.
5. Marque incertezas com `A validar`. Aponte a origem (conversa, arquivo, link, codigo).
6. Atualize o `README.md` indice da base/subpasta (linha em "itens recentes" e/ou no mapa de temas).
7. Converta datas relativas em absolutas (AAAA-MM-DD).

Quando uma escolha relevante surgir na conversa, crie uma entrada de **decisao**. Quando uma duvida importante surgir, crie uma **pergunta aberta**.

## Fluxo de consulta (substituir RAG, economizar token)

As entradas tem duas temperaturas:
- **Quente** (`temperatura: quente`): entram no contexto a cada sessao. Use para arquitetura, convencoes ativas, decisoes em vigor. Limite recomendado: 5 por base.
- **Fria** (default): carregadas sob demanda, quando o indice apontar para elas.

Ao responder usando a base, va do leve para o pesado:

1. Leia o `README.md` indice da base (mapa + itens recentes).
2. Carregue **todas** as entradas com `temperatura: quente` — sao o contexto permanente da sessao.
3. Use o mapa do indice para localizar entradas frias candidatas.
4. Abra **apenas** as entradas frias relevantes — nao varra a base inteira.
5. So entao, se necessario, desca para anexos (HTML/SQL/JSON) ou para o codigo.
6. Distinga resposta confirmada, inferencia e lacuna. Em conflito, prefira a entrada mais recente/autoritativa e mencione o conflito.
7. Se a pergunta revelar conhecimento novo, obsoleto ou ausente, sugira (ou faca) a atualizacao da base.

Essa ordem — indice -> quentes -> fria candidata -> anexo -> codigo — e o que substitui o RAG com gasto minimo de token.

## Artefatos HTML (wiki navegavel e pesquisavel)

Opcional, ligado por `artefatos_html: true` no `.kb.yml`. Gera uma wiki estatica em `<base>/docs/` que abre direto no navegador (inclusive via `file://`, sem servidor) com busca por titulo, tag e conteudo.

- Gerar/atualizar: `python <skill>/assets/build-wiki.py <caminho-da-base>`. O script le o `.kb.yml`, varre os `.md` (ignora `docs/`, `scripts/`, `.git`, `node_modules`, `assets`) e escreve `docs/index.html`, `docs/app.js`, `docs/styles.css`, `docs/data/search-index.js` e `docs/data/rag-index.jsonl`.
- O `search-index.js` exporta `window.KNOWLEDGE_INDEX` (entradas com blocos, backlinks e temperatura) e `window.KB_STATS`. Carregado via `<script>` — funciona em `file://` sem CORS.
- O `rag-index.jsonl` exporta uma linha JSON por entrada com texto achatado, pronto para ingestao em Chroma, Pinecone ou qualquer embedding pipeline.
- A wiki tem sidebar com filtros dinamicos por `type`, indicador visual de entradas quentes, hero com stats, blocos (texto/tabela/lista) e painel "Citado por" com backlinks automaticos.
- `docs/` e **artefato derivado**: nunca editar a mao; editar os `.md` e regerar. Regerar sempre que algum `.md` da base mudar.
- Markdown segue sendo a fonte da verdade e o caminho primario de consulta do agente (indice -> entrada). A wiki HTML e para consumo humano no navegador.

## Manutencao

- Atualize o `README.md` indice ao criar, renomear ou remover entradas.
- Nao sobrescreva decisoes antigas sem manter historico minimo; marque como `substituida` e aponte a sucessora.
- Mescle duplicatas que tenham o mesmo assunto e a mesma conclusao.
- Mova para `_arquivo/` o que ficou obsoleto, em vez de apagar, quando houver valor historico.
- Promova perguntas abertas para decisoes/procedimentos quando resolvidas.
- Ao terminar, verifique `git status` da base e sugira commit com mensagem clara.

## Linting periodico

Execute uma passada de linting ao iniciar um ciclo de trabalho novo ou quando a base crescer acima de 10 entradas:

1. **Status desatualizado**: entradas `a validar` que ja podem ser aprovadas ou descartadas; decisoes `substituida` ainda marcadas como `aprovada`.
2. **Perguntas resolvidas**: perguntas abertas respondidas implicitamente por entradas mais recentes — promover para decisao ou procedimento.
3. **Temperatura errada**: entradas muito consultadas que deveriam ser `quente`; entradas `quente` raramente acessadas que podem virar `fria`.
4. **Lacunas**: temas mencionados em multiplas entradas mas sem entrada propria — criar rascunho com `status: a validar`.
5. **Duplicatas**: entradas com mesmo assunto e mesma conclusao — mesclar.
6. Atualize o `README.md` indice apos o linting.
7. Verifique `git status` e commit: `chore(kb): linting pass AAAA-MM-DD`.

## Qualidade de uma entrada

- **Atomica**: um assunto especifico.
- **Reutilizavel**: ajuda perguntas futuras, nao so a sessao atual.
- **Rastreavel**: aponta origem/contexto.
- **Atualizavel**: deixa claro o que mudou e quando.
- **Acionavel**: mostra implicacoes, decisoes ou proximos passos quando existirem.

## Modelos

Leia `references/modelos.md` para os formatos de `.kb.yml`, indice (README), entrada de conhecimento, decisao, fonte, pergunta aberta e proxima acao.
