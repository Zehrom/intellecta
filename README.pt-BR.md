# Intellecta

[English](README.md) · **Português (BR)** · [Español](README.es.md)

[![CI](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml/badge.svg)](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml)

<p align="center"><img src="media/hero.svg" alt="Intellecta — memória de projeto barata em tokens para agentes de IA, em Markdown puro" width="100%"></p>

**Memória de projeto durável e barata em tokens para agentes de IA — Markdown puro, sem RAG.**
`capturar → linkar → lintar`

_Um produto aberto da **Zehrom**._

O **Intellecta** constrói e cura uma LLM-wiki do seu projeto: uma skill para **Claude Code** e **Codex CLI** (acionada por `/intellecta`, ou `/intellecta:intellecta` quando instalada como plugin) — e um **servidor MCP** para qualquer outro cliente (Cursor, Windsurf, Claude Desktop). O conhecimento vive como Markdown no disco; o agente lê um índice leve primeiro e abre só o que precisa. Os arquivos-fonte são a verdade — a wiki navegável, o índice de máquina `llms.txt` e o feed de embeddings são todos gerados, e a wiki abre direto do `file://`: sem servidor, sem pipeline de build, sem Node.js.

---

## O problema

Sessões de LLM são sem estado. Cada conversa nova começa do zero — sem memória de decisões passadas, convenções ou perguntas em aberto. Você reexplica tudo (caro) ou perde contexto (caro de outro jeito).

A resposta usual é RAG: fatiar, gerar embeddings, indexar, recuperar. Funciona em escala, mas é maquinário pesado para um dev sozinho ou um time pequeno trabalhando local — e transforma seu texto em fragmentos com perda que você não relê.

---

## O método — LLM-wiki

Uma **LLM-wiki** é uma wiki Markdown que um agente constrói e mantém sobre fontes imutáveis. O Intellecta é uma, e é opinativo. Cinco princípios:

- **Markdown é a verdade.** Todo o resto — wiki, índices, embeddings — é gerado e descartável. Edita o `.md`, regenera.
- **Índice antes do conteúdo.** O agente lê um índice leve e abre *uma* entrada. Nunca carrega a base inteira.
- **Quente e frio.** Um punhado de entradas sempre-ativas (arquitetura, decisões vivas) entra em toda sessão; o resto carrega sob demanda.
- **Toda afirmação é rastreável.** Fontes imutáveis em `raw/` mais um `log.md` append-only — sem afirmações órfãs.
- **Capturar não custa nada.** Solta uma nota com título e corpo; tipo, id, data e links são inferidos.

O loop é **`capturar → linkar → lintar`**: escreve a nota, deixa os backlinks se formarem, roda o linter. É essa a disciplina inteira.

**Trabalho anterior.** A forma tem vários pais: a nota atômica ligada do Zettelkasten, a separação fonte→derivado do docs-as-code e o [A-MEM](https://arxiv.org/abs/2502.12110) (NeurIPS 2025), que formalizou memória agêntica à la Zettelkasten. Andrej Karpathy batizou e popularizou como [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) em abril de 2026, e a semelhança de família é real — `raw/` imutável, wiki gerada, arquivo de schema, a tríade ingest/query/lint. Isso é o esqueleto. O que o Intellecta acrescenta é tudo que mantém uma base viva depois da terceira semana: orçamento de contexto quente/frio, `.kb.yml` por base, contrato de persistência, um linter que é código e não instrução, Léxico, dossiê de curadoria TF-IDF, wiki estática e servidor MCP. "LLM-wiki" aqui é categoria, do mesmo jeito que "docs-as-code" é.

**Por que quente é declarado, não medido.** O orçamento quente/frio se apoia numa afirmação só: o que o agente deve carregar sempre é a entrada que diz *onde as coisas moram*, não a entrada que todo mundo cita. [O HITS, de Kleinberg](https://en.wikipedia.org/wiki/HITS_algorithm), traçou essa linha em 1999 — uma *authority* é apontada por muitos (conteúdo); um *hub* aponta para muitos (a lista de recursos que guia até as authorities) — e os dois se medem em eixos opostos. Ordene um cofre por links de entrada e o conteúdo sobe enquanto o mapa afunda; por isso `guia: true` é declarado pelo autor e apenas *sugerido* pelo out-degree. O [Diátaxis](https://diataxis.fr/) faz o mesmo movimento para documentação: classificar uma página pela necessidade que ela serve, nunca pela popularidade. E o modo de falha não é hipotético em recuperação agêntica: sistemas de graph-RAG que caminham por Personalized PageRank [têm documentado](https://arxiv.org/pdf/2503.04338) o desvio para nós hub de grau alto antes de alcançar a evidência que importa. O argumento por um contexto always-on pequeno em vez de um ranqueado é o mesmo do [playbook de llms.txt para agentes de código](https://dev.to/toyama0919/using-llmstxt-with-cursor-and-claude-code-a-concrete-playbook-4jln): o ganho está em pontos de entrada previsíveis e menos contexto permanente, não em ranking.

---

## Por que é diferente

Hoje não falta ferramenta que ponha Markdown na frente de um agente — o LLM Wiki do Karpathy como padrão, Basic Memory e ReMe como produtos, as skills oficiais da própria Obsidian. O trunfo não é Markdown, e não é "sem RAG" (a indústria já foi para lá). É o que mantém uma base viva depois da terceira semana:

- **Um contrato de persistência, não uma boa intenção.** O Intellecta liga o `CLAUDE.md`/`AGENTS.md` do projeto **e** hooks de sessão, então "registre isso na base" dispara de forma determinística em vez de depender de o modelo lembrar. Hook sozinho não é novidade — o claude-mem grava toda sessão por eles —, mas o contrato decide *o que* entra (conhecimento durável e curado, em Markdown) e *em qual* base.
- **Um orçamento de contexto.** Quente/frio com teto rígido: um punhado de entradas sempre-ativas mais a que o índice apontar. Nada mais tem a noção do que o agente sempre deve saber — nem do que ele **não** deve carregar.
- **Curadoria com humano no loop.** O Curador lê um dossiê TF-IDF barato, aplica juízo de verdade e propõe fusões / mudanças / links / status — você confirma por lote. A manutenção é o que mata todo second brain; esta é a resposta a ela.
- **Zero infraestrutura, todas as faces geradas.** Só stdlib — sem banco vetorial, sem servidor, sem Node. O mesmo Markdown vira wiki `file://`, índice `llms.txt`, feed JSONL de embeddings e servidor MCP.

Veja a [tabela de comparação](#comparação) abaixo.

---

## Recursos

**Para o agente (eficiência de token)**
- Camadas de temperatura quente/fria — entradas `guia: true` + `temperatura: quente` carregam automaticamente toda sessão. Quente é reservado a **entradas-índice**: a síntese, mapas de ramo, a porta de entrada de um componente. O resto é frio, carregado sob demanda, por mais citado que seja.
- Recuperação índice-primeiro: `README.md` → entradas quentes → uma entrada fria → fim. Substitui RAG para a maior parte do conhecimento de projeto a uma fração do custo em tokens.
- Backlinks automáticos: `links_to` (referências de saída) e `cited_by` (índice reverso) calculados no build a partir dos links Markdown.
- Índice `llms.txt` na raiz da base (padrão llms.txt) — um mapa legível por máquina com links para as entradas reais, quentes primeiro. Seus consumidores reais hoje são agentes de código (Cursor, Claude Code, Continue, Cline), não crawlers da web.
- Rastreabilidade nível-fonte: fontes imutáveis em `raw/` + log de operações append-only em `log.md`.

**Para a wiki (consumo humano)**
- Wiki HTML estática gerada por um único script Python — abre em qualquer navegador via `file://`
- Busca full-text com normalização de acentos e destaque inline — índice sharded: metadados leves + `searchText` upfront, conteúdo de cada entrada carregado sob demanda (escala sem enviar a base inteira)
- Artigo flui como documento: Markdown inline (negrito/itálico/código/links, citações, réguas, tabelas) e diagramas Mermaid (o Mermaid vem embutido localmente — renderiza 100% offline, sem CDN)
- Toggle de dark mode (persistido) + paletas de tema por base — tingidas pelo accent, via `theme:` no `.kb.yml`
- Árvore de navegação recolhível agrupada por módulo → coleção, estado persistido por nó
- Grafo force-directed de backlinks — arrasta nós, zoom/pan, foco no hover, clica para navegar
- Export para RAG: `rag-index.jsonl` — uma linha JSON de texto plano por entrada, pronta para Chroma, Pinecone ou qualquer pipeline de embedding
- Sinais visuais: entradas quentes (ponto laranja / halo no grafo / badge) e qualidade (baixa confiança, lacuna)

**Para o fluxo de trabalho**
- Um `.kb.yml` por base — a skill lê e respeita, sem config global
- Suporta bases paralelas com papéis distintos (pessoal vs. oficial) e roteamento entre elas
- Linter (`lint-kb.py`): erros — links `.md` quebrados, excesso de quentes, índice acima do teto, `vigencia` inválida no Léxico; avisos — quente sem `guia`, órfãs, wikilink sem destino, `a validar` antigo, baixa confiança, lacunas, títulos duplicados, frontmatter faltando, pasta que cresceu sem README próprio, cópias de conflito do Drive
- Normalizador de frontmatter em massa (`frontmatter-kb.py`): preenche o frontmatter faltante em todos os `.md` de uma vez (dry-run por padrão, `--write` aplica)
- Funciona com Claude Code (`/intellecta`) e Codex CLI
- A base mora **no local, no Google Drive ou em ponte entre os dois** (`mundo` no `.kb.yml`) — e migra entre eles, nos dois sentidos, com um comando (`mundo-kb.py`)

---

## Operações — o que você pede ao /intellecta

`/intellecta` é um gatilho único; você pede em linguagem natural e ele roda o passo certo:

- **Capturar** — solta uma nota (título + corpo na pasta certa); `id`/`type`/`collection`/`updated` são inferidos.
- **Ingerir** — para material de fora (documento, transcrição, paper): estaciona em `raw/`, combina os takeaways com você **antes** de escrever, e então escreve a entrada **e atualiza todo vizinho que ela toca** — conceitos que confirma ou contradiz, páginas de `entidades/` que cita, links nas duas pontas.
- **Consultar** — index-first: `README` → entradas quentes → a entrada fria. Substitui RAG, economiza token. Responder é escrever: síntese entre entradas cai em `analises/`, entrada errada é corrigida, beco sem saída vira stub com `lacuna: true`.
- **Curador** — "arruma a base": um dossiê propõe fundir / mover / religar / promover status (você no loop), mais o contrato de persistência.
- **Léxico** — decodifica termos (siglas, apelidos, errados ou ambíguos) antes de responder.
- **Wiki / llms.txt** — gera os artefatos: o *contrato* que consumidores externos leem — um site de docs, busca/chat, um dashboard (ex.: uma futura ferramenta-irmã, **Vox**).

---

## Zero dependências

O gerador da wiki (`assets/build-wiki.py`) usa só a biblioteca padrão do Python. Sem `pip install`. Sem Node.js. Sem pipeline de build.

```
python build-wiki.py <caminho-da-sua-kb>
```

Só isso. Gera `wiki/index.html` + `wiki/data/search-index.js` + `wiki/data/rag-index.jsonl`, mais `llms.txt` na raiz da base (um índice curado para LLMs, seguindo o padrão [llms.txt](https://llmstxt.org)).

---

## Como funciona

```
sua-kb/
├── .kb.yml                  # config da base (nome, idioma, estrutura, papel)
├── README.md                # índice: o mapa — o que existe e onde
├── overview.md              # opcional — a síntese; quente por padrão
├── llms.txt                 # gerado — índice curado para LLMs (padrão llms.txt)
├── log.md                   # log de operações append-only (escrito pelo agente)
├── raw/                     # fontes imutáveis — só leitura, não ingeridas
├── conceitos/
│   └── um-conceito.md       # entrada atômica com frontmatter
├── decisoes/
│   └── uma-decisao.md
├── entidades/               # opcional — pessoas/times/serviços, fatos datados
│   └── um-servico.md
├── analises/                # opcional — segunda ordem: derivada de outras entradas
│   └── uma-comparacao.md
└── wiki/                    # gerado — não editar à mão
    ├── index.html
    ├── app.js
    ├── styles.css
    └── data/
        ├── search-index.js  # metadados leves + searchText (sem os blocks pesados)
        ├── entries/         # um chunk <slug>.js por entrada, carregado sob demanda
        └── rag-index.jsonl
```

### Frontmatter da entrada

Uma captura precisa só de um título e um corpo — o próprio bloco de frontmatter é opcional. O build (e o `frontmatter-kb.py`) inferem `id`, `type` (pela pasta), `collection` e `updated` (de uma data no corpo, senão o mtime do arquivo):

```markdown
# Um conceito que se sustenta sozinho

O corpo vai aqui. Nada mais é necessário.
```

Adicione frontmatter só para sobrescrever uma inferência ou habilitar um recurso:

```yaml
---
title: Título da entrada        # senão o primeiro H1, depois o nome do arquivo
type: conceito                  # senão inferido da pasta (decisoes → decisao, …)
status: consolidado             # rascunho | consolidado | a validar | obsoleto | superseded
tags: [tag-a, tag-b]
favorite: false                 # true = selecionada por padrão ao abrir a wiki
guia: true                      # entrada-índice: diz onde as coisas moram — a razão de ser quente
temperatura: quente             # quente = carrega toda sessão | fria (padrão) = sob demanda
confianca: alta                 # sinal de qualidade: alta | media | baixa  (lacuna: true marca uma lacuna)
---
```

### `.kb.yml`

```yaml
nome: minha-kb
idioma: pt-BR                   # ou en-US, es, etc.
indice: README.md
estrutura: numerada-tematica    # numerada-tematica | tematica | plana
papel: oficial                  # unica | oficial | pessoal
arquivo_legado: _arquivo/
artefatos_html: true            # liga a geração da wiki
temperatura_padrao: fria
max_quentes: 5
mundo: local                    # local | drive | ponte — veja abaixo
```

---

## Versionamento

Uma base é só arquivos, então vira um ótimo repo Git. A regra: **versionar a fonte, ignorar o build.**

- **Versione:** `*.md`, `.kb.yml`, `README.md`, `raw/`, `log.md` e `llms.txt`.
- **Ignore:** a pasta da wiki (`wiki/` por padrão; `docs/` se você setar `wiki_dir: docs`) — é regenerada pelo `build-wiki.py`, e o `search-index.js` muda a cada build. Um `.gitignore` pronto fica em [`references/kb.gitignore`](references/kb.gitignore).
- **Mensagens de commit** (Conventional Commits, escopo `kb`): `docs(kb): add <entrada>`, `docs(kb): update <entrada>`, `chore(kb): lint pass AAAA-MM-DD`.

**Publicando a wiki?** O build escreve em `wiki/` por padrão; o GitHub Pages serve a raiz da branch ou `/docs` nativamente. Para publicar via Pages, configure `wiki_dir: docs` no `.kb.yml`, versione a pasta (tire do `.gitignore`) e aponte Settings → Pages → *Deploy from a branch* → `/docs`. Ou mantenha `wiki/` e publique via Actions — escolha um caminho.

> Já tinha commitado o `docs/` antes de adicionar o ignore? O `.gitignore` só afeta arquivos *não rastreados* — rode `git rm -r --cached wiki/` uma vez (mantém os arquivos no disco) e commite.

---

## Local, Google Drive ou os dois

Uma base pode morar na pasta do projeto (`mundo: local`, o padrão), numa pasta compartilhada do Google Drive (`mundo: drive` — o projeto guarda só o `.kb.yml`, como ponteiro que todo script segue) ou nos dois, sincronizados (`mundo: ponte`: histórico no git na cópia local, Drive para quem não está no repositório).

```bash
python <skill>/assets/mundo-kb.py minha-kb --to ponte --drive "Drives compartilhados/Time/kb" --write
python <skill>/assets/mundo-kb.py minha-kb --sync --write
python <skill>/assets/mundo-kb.py minha-kb --to drive --write
```

- **O Drive é uma pasta, não uma API.** O Google Drive para computador já sincroniza; o Intellecta só acha a pasta — sem OAuth, segue só stdlib. O `drive:` é escrito como você o vê e resolve em qualquer máquina: qualquer letra de disco, macOS e o idioma do Drive (`My Drive` = `Meu Drive` = `Mi unidad`).
- **Migra em qualquer direção** — local → drive, drive → local, entra e sai da ponte, ou conecta um clone novo a uma base que já mora no Drive. Dry-run antes; um arquivo local só sai depois de conferido, byte a byte, no Drive.
- **A ponte nunca sobrescreve.** Sincronização de 3 vias: mudança de um lado é copiada; mudança dos dois lados é conflito que espera você (ou `--prefer local|drive`); `log.md` é mesclado por linha; apagamento vai para uma lixeira; um lado vazio (Drive desmontado) aborta a rodada.
- **Nato, não lembrado.** Com base em ponte, o Curador sincroniza no início e no fim da sessão; em `drive`, o hook da sessão entrega ao agente o caminho real.

Detalhes: [`references/mundo.md`](references/mundo.md).

---

## Instalação

**Requisito: Python 3.10+ no PATH** (só stdlib, sem `pip install`). Sem ele a skill ainda funciona — o agente lê e escreve a base pelo índice — mas os scripts não rodam: wiki, linter, dossiê do Curador, o hook de sessão, a sincronização do `mundo` e o servidor MCP. No Windows: `winget install Python.Python.3.12`.

**Claude Code — plugin (recomendado).** Numa sessão do Claude Code:

```
/plugin marketplace add Zehrom/intellecta
/plugin install intellecta@zehrom
```

A skill aparece como `/intellecta:intellecta` (ou é só pedir; ela dispara pela descrição). Para atualizar depois: `/plugin marketplace update zehrom`. O plugin traz também os hooks de sessão do Curador: rodam em todo projeto, mas ficam mudos a menos que o projeto tenha aceitado o contrato de persistência (`curador-kb.py <projeto> --write`), e nada é gravado no `.claude/settings.json` do projeto.

**Qualquer ferramenta do padrão Agent Skills (Claude Code, Codex, Cursor e outras):**

```bash
npx skills add Zehrom/intellecta
```

**Codex e ChatGPT — plugin da OpenAI.** O `npx skills add` acima já instala para o Codex. Para o diretório de plugins da OpenAI, `python scripts/build-openai-package.py` gera `dist/intellecta-openai-<versão>.zip`: só a skill, sem os hooks de sessão que o diretório não aceita — o Curador segue valendo pelo contrato no `AGENTS.md`.

**Manual — clonar e linkar** (desenvolvimento, ou para fixar uma versão). Este repo é a própria skill; aponte suas ferramentas para ele com junctions de diretório (não exigem admin no Windows):

**Windows**
```powershell
# Claude Code
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\intellecta" `
         -Target "C:\caminho\para\intellecta"

# Codex (versões antigas leem ~/.codex/skills)
New-Item -ItemType Junction -Path "$env:USERPROFILE\.agents\skills\intellecta" `
         -Target "C:\caminho\para\intellecta"
```

**macOS / Linux**
```bash
# Claude Code
ln -s /caminho/para/intellecta ~/.claude/skills/intellecta

# Codex (versões antigas leem ~/.codex/skills)
ln -s /caminho/para/intellecta ~/.agents/skills/intellecta
```

Os dois tools compartilham o mesmo repo via junction/symlink — `git pull` uma vez, ambos veem a atualização na hora.

**Onde ficam os scripts.** Os comandos deste README usam `<skill>/assets/...`: `<skill>` é a pasta onde o Intellecta está instalado — o seu clone (linkado em `~/.claude/skills/intellecta`) na instalação manual, `~/.claude/plugins/cache/zehrom/intellecta/<versão>/` no plugin, ou a pasta que o `npx skills` escolheu. Quase nunca é preciso digitá-los: peça ao `/intellecta` e o agente roda o script certo de onde ele estiver instalado.

---

## Qualquer cliente MCP (Cursor, Windsurf, Claude Desktop)

A mesma base é alcançável por qualquer cliente MCP através de um servidor embutido — implementado em Python stdlib puro, **sem o SDK `mcp`, sem `pip install`**. Adicione ao `mcpServers` do seu cliente (template em [`references/mcp.json`](references/mcp.json)):

```json
{
  "mcpServers": {
    "knowledge": {
      "command": "python",
      "args": ["/caminho/abs/para/intellecta/assets/mcp-kb.py", "/caminho/abs/para/sua-kb"]
    }
  }
}
```

Ele expõe o fluxo index-first como ferramentas:

| Ferramenta | O que faz |
|------------|-----------|
| `kb_index` | o índice leve — ids, títulos, tipos, sínteses, sem corpos. Leia primeiro. |
| `kb_hot` | texto completo de todas as entradas quentes — carregue uma vez por tarefa |
| `kb_search` | busca full-text → ids + trechos, para localizar a entrada fria |
| `kb_get` | Markdown completo de uma entrada por id |
| `kb_capture` | cria uma entrada nova (nunca sobrescreve) — persiste memória de qualquer cliente |

Mesma disciplina de recuperação, mesma fonte Markdown — agora também de editores e apps de desktop.

---

## Início rápido

```bash
# 1. Instale — numa sessão do Claude Code: /plugin marketplace add Zehrom/intellecta
#    e depois /plugin install intellecta@zehrom. Ou clone e linke (passos 1-2):
git clone https://github.com/Zehrom/intellecta

# 2. Linke no seu tool (veja Instalação acima para junctions no Windows)
ln -s "$(pwd)/intellecta" ~/.claude/skills/intellecta

# 3. Crie uma base de conhecimento nova
mkdir minha-kb && cd minha-kb

# 4. Peça ao Claude Code para configurar
# Na sua sessão do Claude Code: /intellecta
# A skill detecta que não há .kb.yml, faz algumas perguntas e monta a base.

# 5. Gere a wiki (quando quiser)
python <skill>/assets/build-wiki.py .
# Abra wiki/index.html no navegador
```

---

## Uso no dia a dia

**Projeto novo (base do zero).** Rode `/intellecta`. Sem `.kb.yml`, a skill faz duas ou três perguntas (nome, idioma, papel, tema) e monta `.kb.yml` + um índice `README.md`.

**Adotar um projeto existente (já tem `.md`, ou nenhum ainda).** Um comando monta a base inteira — escolhe onde ela vive, gera `.kb.yml` + índice, normaliza o frontmatter, builda a wiki:

```
python <skill>/assets/init-kb.py <projeto> --type dev|pessoal|docs   # dry-run
python <skill>/assets/init-kb.py <projeto> --type dev --write           # aplica
```

- `dev` → base numa **subpasta** `knowledge/`, pra nunca encostar no `README.md`/`CLAUDE.md` do repo.
- `pessoal` → a própria pasta é a base. `docs` → in place, voltado a conceitos/fontes.

Dry-run por padrão; nunca sobrescreve; idempotente. O scaffold é determinístico — depois o agente (via `/intellecta`) faz a *adoção guiada*: sínteses, quente/frio, backlinks, índice. (Só quer preencher frontmatter, sem scaffold? `frontmatter-kb.py <base> --write` faz só isso — fill-only.)

**Captura (o gesto do dia a dia).** Solta uma nota na pasta certa (`decisoes/`, `conceitos/`, …) com um título `# H1` e o corpo — só isso é obrigatório. `type` (pela pasta), `id`, `collection` e `updated` são inferidos.

**Atualizar a wiki (`wiki/`) — não é automático.** Regenere quando quiser:

```
python <skill>/assets/build-wiki.py <base>
```

Para regenerar automático ao salvar, deixe o watcher rodando num terminal:

```
python <skill>/assets/watch-wiki.py <base>
```

**Abrir / buscar.** Duplo-clique em `wiki/index.html` (`file://`, sem servidor). Busca, dark mode, árvore, grafo e Mermaid funcionam offline.

**Checagem de saúde (opcional).** `python <skill>/assets/lint-kb.py <base>` aponta links quebrados, órfãs, excesso de quentes, baixa confiança e lacunas.

O fluxo: captura → `frontmatter-kb --write` → `build-wiki` (ou o watcher) → abre `wiki/index.html`.

---

## Curador — curadoria semântica e o contrato de persistência

O **Curador** é a curadoria ativa do Intellecta, com duas metades: mantém limpo o que já está na base (arrumação) e faz o projeto *alimentar* a base (contrato de persistência). Um bibliotecário organiza as estantes **e** garante que os papéis sejam arquivados.

**Arrumação.** O linter pega defeitos *mecânicos* (links quebrados, excesso de quentes, status velho). O Curador pega os *semânticos* — duplicação, deriva, conexões perdidas — e os resolve **conversando com você**, nunca em silêncio.

```
python <skill>/assets/intellecta-kb.py <base>          # dossiê em Markdown (--json para saída de máquina)
```

O script é o esqueleto determinístico: calcula similaridade por cosseno TF-IDF entre as entradas (sem embeddings, sem rede, só stdlib) e emite um **shortlist de candidatos** em oito grupos — quase-duplicatas (fundir?), entradas mal-alocadas (mover?), links sugeridos (próximos mas sem ligação), trocas de temperatura (por função — `guia: true`, nunca por contagem de citações), guias não declarados (saída acima de entrada — a assinatura HITS de uma entrada-índice que ninguém marcou), deriva de ciclo de vida (status velho), **contradições** e deriva do índice (ausentes do README) — mais um **mapa semântico** compacto (título + resumo por entrada).

**Contradição se cita, não se pontua.** Duas entradas podem estar bem-formadas cada uma e erradas juntas — o defeito mais perigoso que uma base carrega, porque as duas soam verdadeiras. O dossiê sinaliza pares topicamente próximos por três sinais léxicos — o mesmo termo com números disjuntos (`TTL de 300s` vs `TTL de 900s`), um lado negando o que o outro afirma, ou duas decisões vivas sobre o mesmo tema sem nenhuma marcada como `superseded` — e sempre imprime **os dois trechos em conflito**, para o juízo sair do texto.

**Sem segundo modelo de embeddings — a IA é o motor.** Por que não plugar um Ollama ou sentence-transformers? Porque a skill já roda dentro de um modelo semântico forte. O TF-IDF é só o shortlist léxico barato; o julgamento semântico de verdade é da IA. A única coisa que embeddings dão no RAG — achar o que é parecido sem ler tudo — já é resolvida pelo index-first: o mapa semântico é pequeno o bastante para a IA ler inteiro, então ela pega os casos que o léxico perde (mesma ideia, palavras diferentes) ao custo de títulos+resumos, com zero dependência. A IA lê só as entradas sinalizadas, descarta falsos positivos, propõe um plano agrupado por ação e **confirma cada lote com você** antes de fundir, mover ou religar. Fusões preservam histórico (`superseded`/`_archive/`), movimentos corrigem os links de entrada, e a passada fecha com uma linha no `log.md`, rebuild da wiki e um lint para provar que nada quebrou.

**Contrato de persistência.** Uma base só ajuda se o conhecimento realmente cair nela — e a memória nativa não garante isso (é ponto-no-tempo e pessoal). Então o Curador planta a regra onde a IA a carrega toda sessão:

```
python <skill>/assets/curador-kb.py <projeto> --write     # contrato + hooks (dry-run sem --write)
```

Ele anexa um bloco idempotente ao `CLAUDE.md` **e** ao `AGENTS.md` do projeto ("registre conhecimento durável na base, consulte o índice primeiro, deixe a memória nativa para pistas efêmeras") e mescla hooks de sessão no `.claude/settings.json`: o `SessionStart` injeta um lembrete de uma linha no início de cada sessão — o reforço determinístico — e, numa base em ponte com o Drive, o `SessionEnd` sincroniza na saída. Instalado como plugin, os hooks vêm com o plugin e nada é gravado no `settings.json`. Aditivo e seguro: nunca sobrescreve, nunca duplica, nunca estraga um `settings.json` inválido. Rode logo após a adoção, para que o gesto que cria a base também instale a disciplina que a mantém alimentada.

**Mais de uma base no projeto?** O Curador acha todas as `.kb.yml` sozinho, lê o papel (`role`: pessoal/oficial) e a regra de `routing` de cada base, e escreve um contrato único listando-as com a orientação de qual usar — sem config extra. (Ex.: uma base pessoal de estratégia fora do repo + a base oficial do time dentro dele.)

## Economia de tokens (medida)

A ordem de recuperação que substitui o RAG:

```
índice README.md          (mapa leve de toda a base)
    ↓
todas as entradas quentes (contexto permanente da sessão — arquitetura, decisões vivas)
    ↓
uma entrada fria          (a coisa específica que você precisa)
    ↓
anexos / código           (só se a entrada apontar pra lá)
```

Responder uma pergunta nunca precisa da base inteira — só do índice, das entradas quentes e da única entrada fria que importa. O `tokens-kb.py` mede a diferença na **sua** base:

```
python <skill>/assets/tokens-kb.py <base>
```

Ele reporta duas estratégias para a mesma pergunta — *dump* (índice + todas as entradas) vs *index-first* (índice + quentes + uma fria):

```
base de lab pequena (18 entradas):    6.933 → 2.909 tokens   ·  58% menos  (pior caso)
base real maior     ( 9 docs longos): 24.264 → 5.904 tokens  ·  76% menos
```

A economia **cresce com a base**: o *dump* escala com o cofre inteiro, enquanto o *index-first* fica ~constante (índice + quentes + uma entrada). A contagem usa `tiktoken` se instalado, senão estimativa ~4 chars/token — a razão independe do tokenizador.

Limite recomendado: **5 entradas quentes por base** — e como quente quer dizer `guia: true`, esse teto é em boa parte consequência: uma base tem poucas portas de entrada de verdade. A síntese, o mapa de ramos, o ponto de entrada de cada componente vivo.

**Mas barato é só metade da afirmação.** O `tokens-kb.py` pressupõe que a entrada certa foi encontrada — a "uma entrada fria" da conta é o alvo que você informou. Se o índice carrega sinal suficiente para *chegar* nessa entrada é outra pergunta, e quem responde é o `eval-kb.py`:

```
python <skill>/assets/eval-kb.py <base> --scaffold   # escreva as perguntas
python <skill>/assets/eval-kb.py <base>              # monta a rodada
python <skill>/assets/eval-kb.py <base> --score      # acerto x custo
```

O agente vê só o índice e as entradas quentes, diz qual entrada fria abriria, e o script confere contra o gabarito de cada pergunta — então a manchete é **acerto de roteamento a um custo medido**, nunca um sem o outro. É detector de regressão e sonda de qualidade do índice, não benchmark adversarial: diz com confiança se o índice de hoje roteia melhor que o do mês passado. Cada erro aponta uma entrada que existe e não foi alcançada — defeito do índice, e entrada direta para a próxima passada do Curador.

---

## Estrutura do repo

```
intellecta/
├── SKILL.md                # instruções da skill (frontmatter name + description)
├── README.md               # versão em inglês
├── README.pt-BR.md         # este arquivo
├── README.es.md            # tradução para espanhol
├── VERSION                 # fonte única da versão (o plugin.json acompanha)
├── CHANGELOG.md            # histórico de mudanças, pt-BR (+ CHANGELOG.en.md, CHANGELOG.es.md)
├── media/hero.svg          # imagem hero do projeto (banner do README)
├── media/icon.svg          # ícone quadrado (pacote do plugin da OpenAI)
├── .claude-plugin/         # manifestos de plugin e marketplace do Claude Code (versão = VERSION)
├── packaging/openai/       # manifesto do plugin da OpenAI, formato portável (versão = VERSION)
├── hooks/hooks.json        # hooks do Curador no plugin — mudos sem o contrato no projeto
├── skills/intellecta/      # entrada do plugin: dá nome fixo à skill e aponta para o SKILL.md da raiz
├── references/             # lidos sob demanda — divulgação progressiva
│   ├── adoption.md         # criar/adotar base; formato completo do .kb.yml
│   ├── collections.md      # lexico/, entidades/, analises/, overview.md
│   ├── curador.md          # protocolo de arrumação + contrato de persistência
│   ├── ingest.md           # ingestão de material de fora para a base
│   ├── graphify.md         # ler um grafo de terceiro sem importar as palavras dele
│   ├── eval.md             # harness de roteamento: acerto x custo em tokens
│   ├── artifacts.md        # wiki HTML, llms.txt, export RAG, servidor MCP
│   ├── maintenance.md      # linting, normalização de frontmatter, Git
│   ├── mundo.md            # onde a base mora: local, Google Drive ou em ponte
│   ├── python.md           # checagem de Python: detecta, oferece instalar, nunca calado
│   ├── models.md           # modelos: .kb.yml, índice, entrada, decisão, fonte, log
│   ├── kb.gitignore        # .gitignore pronto para uma base de conhecimento
│   └── mcp.json            # exemplo de config mcpServers
├── assets/
│   ├── build-wiki.py       # gerador da wiki estática (Python stdlib puro)
│   ├── watch-wiki.py       # regenera a wiki ao salvar (polling 1s, sem deps)
│   ├── lint-kb.py          # linter da base (links quebrados, órfãs, …)
│   ├── init-kb.py          # adota um projeto existente (presets dev/pessoal/docs)
│   ├── frontmatter-kb.py   # normalizador de frontmatter em massa (dry-run / --write)
│   ├── tokens-kb.py        # mede o custo em tokens index-first vs base inteira
│   ├── eval-kb.py          # harness de roteamento — o índice chega na entrada certa?
│   ├── mcp-kb.py           # servidor MCP (stdlib puro) — expõe a base a qualquer cliente
│   ├── intellecta-kb.py    # dossiê do Curador: candidatos TF-IDF (dups, deriva, contradições)
│   ├── curador-kb.py       # contrato de persistência: CLAUDE.md/AGENTS.md + hooks de sessão
│   ├── mundo-kb.py         # local / Drive / ponte: estado, sync de 3 vias, migração nos dois sentidos
│   └── wiki/               # template da wiki (index.html, app.js, styles.css, vendor/mermaid.min.js)
├── scripts/
│   ├── build-openai-package.py  # gera o ZIP do plugin da OpenAI (só a skill, sem hooks)
│   ├── check-changelog-sync.py  # confere se os três CHANGELOGs têm as mesmas versões e seções
│   ├── check-plugin-manifest.py # confere plugin.json, marketplace.json e hooks contra o VERSION e o SKILL.md
│   ├── check-readme-sync.py # confere se todas as traduções do README seguem sincronizadas
│   └── check-skill-size.py  # falha se o corpo do SKILL.md passar do teto de 5k tokens
├── tests/                  # testes do build da wiki, do renderizador de Markdown e do sync do mundo (rodam na CI)
├── .github/workflows/ci.yml # CI: checagens + testes a cada push
├── agents/
│   └── openai.yaml         # metadados de interface do Codex CLI
├── NOTICE                  # atribuições (Mermaid embutido)
└── LICENSE                 # MIT
```

---

## Comparação

Contra as ferramentas que de fato ocupam este espaço hoje — não apps de nota genéricos. `prompt` significa que o comportamento existe como instrução que o modelo pode ou não seguir, não como código.

|                                              | Intellecta | LLM Wiki (gist) | Basic Memory | ReMe | Obsidian + Skills | claude-mem |
|----------------------------------------------|:---:|:---:|:---:|:---:|:---:|:---:|
| Markdown puro como fonte da verdade           | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| Sem índice/banco além dos `.md`               | ✓ | ✓ | — | — | — | — |
| Zero dependências pip / npm                   | ✓ | ✓ | — | — | — | — |
| Automação determinística (código, não prompt) | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Camadas quente/fria com teto rígido           | ✓ | — | — | — | — | — |
| Hooks de sessão (em código, não prompt) | ✓ | — | — | — | — | ✓ |
| Contrato de persistência (`CLAUDE.md`/`AGENTS.md`) | ✓ | — | — | — | — | — |
| Linter de base (links, órfãs, status velho)   | ✓ | prompt | — | — | — | — |
| Curadoria conversada, confirmada por lote     | ✓ | prompt | — | — | — | — |
| Léxico — camada de decode de termos/siglas    | ✓ | — | — | — | — | — |
| Wiki estática própria (`file://`, sem app)    | ✓ | — | — | — | — | — |
| `llms.txt` + export JSONL para embeddings     | ✓ | — | — | — | — | — |
| Servidor MCP para qualquer cliente            | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Consolidação automática das notas             | — | — | — | ✓ | — | — |
| Histórico bitemporal + procedência            | — | — | — | — | — | — |
| Nota em benchmark público                     | — | — | — | — | — | — |

As três últimas linhas são lacunas honestas. Consolidação automática é o `auto_dream` do ReMe; histórico bitemporal e procedência já existem em ferramentas como o [mnemonic](https://github.com/modeled-information-format/mnemonic); e nenhuma ferramenta Markdown-first, esta inclusa, foi medida ainda no [Agent Memory Leaderboard](https://github.com/AML-memory/agent-memory-leaderboard). Estão no roadmap, nessa ordem.

O [claude-mem](https://github.com/thedotmack/claude-mem) é outra camada: grava toda sessão automaticamente num banco SQLite local, com busca. Está na tabela porque usa os mesmos hooks de sessão; os dois podem rodar juntos.

---
## Licença

MIT
