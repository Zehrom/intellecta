# Modelos para a skill knowledge

Pontos de partida. Adapte os nomes de campo ao que o `.kb.yml` da base definir. Tudo em pt-BR por padrao (ou no idioma do `.kb.yml`).

## .kb.yml

```yaml
# Configuracao desta base de conhecimento
nome: BaseDeConhecimento      # nome da pasta raiz da base
idioma: pt-BR
indice: README.md
estrutura: numerada-tematica  # numerada-tematica | tematica | plana
papel: oficial                # unica | oficial | pessoal
arquivo_legado: _arquivo/
artefatos_html: false
temperatura_padrao: fria      # quente | fria — default para novas entradas
max_quentes: 5                # limite recomendado de entradas quentes por base
# Opcional — apenas quando houver bases paralelas
roteamento:
  promove_para: ../Github/BaseDeConhecimento
  regra: "ideias/estrategia ficam aqui; doc consolidada vai para a base oficial"
```

## Indice (README.md da base)

```markdown
# Base de Conhecimento: <nome>

Atualizado em: <AAAA-MM-DD> · Escopo: <projeto/estudo/produto/tema> · Papel: <oficial/pessoal/unica>

## Fundamentos (leitura em ordem)

1. [Titulo](01-arquivo.md)
2. [Titulo](02-arquivo.md)

## Mapa de temas

| Pasta | Descricao | Pontos de entrada |
| --- | --- | --- |
| `fluxos/` | <resumo> | [item](fluxos/item.md) |

## Itens recentes

| Data | Tipo | Item | Origem |
| --- | --- | --- | --- |
| <AAAA-MM-DD> | decisao/fonte/insight | [titulo](caminho.md) | <referencia> |

## Perguntas abertas

| Pergunta | Status | Proximo passo |
| --- | --- | --- |
| <pergunta> | A validar | <acao> |
```

## Entrada de conhecimento

```markdown
---
id: <id-estavel-em-kebab-case>          # unico na base; chave na wiki e no rag-index
title: <titulo>
type: <conceito/decisao/procedimento/insight/fonte/pergunta>
collection: <Conceitos/Decisoes/...>    # subpasta de origem; inferido automaticamente se omitido
status: <aprovado | a validar | obsoleto>
updated: <AAAA-MM-DD>
owner: <nome ou equipe>                 # opcional
tags: [<tag>, <tag>]
favorite: false                         # true = entrada selecionada ao abrir a wiki
temperatura: fria                       # quente = carregada em toda sessao | fria = sob demanda
---

# <titulo>

## Sintese
<ideia principal em poucas linhas>

## Detalhes
- <fato, regra, padrao ou explicacao>

## Implicacoes
- <como isso muda decisoes, trabalho ou proximos passos>

## Relacionados
- [<entrada relacionada>](caminho.md)
```

## Decisao

```markdown
# Decisao: <titulo>

Data: <AAAA-MM-DD> · Status: <proposta | aprovada | revertida | substituida> · Origem: <referencia>

## Contexto
<situacao que levou a decisao>

## Decisao
<o que foi decidido>

## Alternativas consideradas
- <alternativa>: <por que aceita/rejeitada>

## Consequencias
- <efeito, risco, tradeoff ou dependencia>
```

## Fonte

```markdown
# Fonte: <titulo>

Tipo: <documento/link/conversa/reuniao/codigo> · Local: <caminho/URL> · Acesso: <AAAA-MM-DD> · Confiabilidade: <alta/media/baixa>

## Relevancia
<por que importa para a base>

## Pontos extraidos
- <ponto>

## Limitacoes
- <lacuna, incerteza ou vies>
```

## Pergunta aberta

```markdown
# Pergunta aberta: <pergunta>

Criada em: <AAAA-MM-DD> · Status: <aberta | a validar | resolvida> · Origem: <referencia>

## Por que importa
<impacto>

## O que ja sabemos
- <fato conhecido>

## Proximo passo
<como resolver/validar>
```

## Proxima acao

```markdown
# Acao: <verbo + objeto>

Status: <pendente | em andamento | concluida | bloqueada> · Dono: <nome> · Prazo: <data ou sem prazo> · Origem: <referencia>

## Resultado esperado
<criterio de conclusao>

## Dependencias
- <dependencia>
```
