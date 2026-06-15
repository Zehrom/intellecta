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

Ao responder usando a base, va do leve para o pesado:

1. Leia primeiro o `README.md` indice da base (mapa + itens recentes).
2. Use os nomes de arquivo previsiveis e o mapa para localizar a entrada candidata.
3. Abra **apenas** a(s) entrada(s) relevante(s) — nao varra a base inteira.
4. So entao, se necessario, desca para anexos (HTML/SQL/JSON) ou para o codigo.
5. Distinga resposta confirmada, inferencia e lacuna. Em conflito entre entradas, prefira a mais recente/autoritativa e mencione o conflito.
6. Se a pergunta revelar conhecimento novo, obsoleto ou ausente, sugira (ou faca) a atualizacao da base.

Essa ordem — indice -> entrada -> anexo -> codigo — e o que substitui o RAG: busca dirigida por convencao de nomes e indice, lendo o minimo necessario.

## Artefatos HTML (wiki navegavel e pesquisavel)

Opcional, ligado por `artefatos_html: true` no `.kb.yml`. Gera uma wiki estatica em `<base>/docs/` que abre direto no navegador (inclusive via `file://`, sem servidor) com busca por titulo, tag e conteudo.

- Gerar/atualizar: `python <skill>/assets/build-wiki.py <caminho-da-base>`. O script le o `.kb.yml`, varre os `.md` (ignora `docs/`, `scripts/`, `.git`, `node_modules`, `assets`) e escreve `docs/index.html`, `docs/app.js`, `docs/styles.css` e `docs/data/search-index.js`.
- O `search-index.js` exporta `window.KNOWLEDGE_INDEX` (entradas com blocos estruturados) e `window.KB_STATS` (total, colecoes, data de atualizacao). Carregado via `<script>` — funciona em `file://` sem CORS.
- A wiki tem sidebar pesquisavel com filtros dinamicos por `type`, hero com stats e renderizacao de blocos (texto, tabela, lista).
- `docs/` e **artefato derivado**: nunca editar a mao; editar os `.md` e regerar. Regerar sempre que algum `.md` da base mudar.
- Markdown segue sendo a fonte da verdade e o caminho primario de consulta do agente (indice -> entrada). A wiki HTML e para consumo humano no navegador.

## Manutencao

- Atualize o `README.md` indice ao criar, renomear ou remover entradas.
- Nao sobrescreva decisoes antigas sem manter historico minimo; marque como `substituida` e aponte a sucessora.
- Mescle duplicatas que tenham o mesmo assunto e a mesma conclusao.
- Mova para `_arquivo/` o que ficou obsoleto, em vez de apagar, quando houver valor historico.
- Promova perguntas abertas para decisoes/procedimentos quando resolvidas.
- Ao terminar, verifique `git status` da base e sugira commit com mensagem clara.

## Qualidade de uma entrada

- **Atomica**: um assunto especifico.
- **Reutilizavel**: ajuda perguntas futuras, nao so a sessao atual.
- **Rastreavel**: aponta origem/contexto.
- **Atualizavel**: deixa claro o que mudou e quando.
- **Acionavel**: mostra implicacoes, decisoes ou proximos passos quando existirem.

## Modelos

Leia `references/modelos.md` para os formatos de `.kb.yml`, indice (README), entrada de conhecimento, decisao, fonte, pergunta aberta e proxima acao.
