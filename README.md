# knowledge — skill de base de conhecimento local

Skill **multi-tool** (Claude Code + Codex CLI) para criar, adotar, consultar e manter bases de conhecimento locais **Markdown-first**, configuraveis por projeto. Substitui RAG localmente: o agente le um indice leve e abre so a entrada relevante, minimizando tokens.

A skill nao impoe uma estrutura unica — cada base define suas convencoes uma vez em `.kb.yml` e a skill respeita dali em diante. Suporta bases paralelas com papeis distintos (pessoal vs. oficial) e roteamento entre elas.

## Conteudo do repo

```
knowledge/                 (este repo = a propria skill)
├── SKILL.md               # instrucoes da skill (frontmatter name/description)
├── references/modelos.md  # modelos: .kb.yml, indice, entrada, decisao, fonte, etc.
└── agents/openai.yaml     # metadados de interface para o Codex
```

## Instalacao (Windows)

Os dois tools procuram skills em pastas proprias. Aponte ambas para este repo com *junctions* de diretorio (nao exigem admin):

```powershell
# Claude Code
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\knowledge" -Target "C:\Projetos\knowledge-skill"

# Codex CLI
New-Item -ItemType Junction -Path "$env:USERPROFILE\.codex\skills\knowledge" -Target "C:\Projetos\knowledge-skill"
```

Atualizou a skill? Como sao junctions para o mesmo repo, ambos os tools veem a mudanca na hora — basta `git pull`.

## Uso

Invoque `/knowledge` (ou peca para "registrar/consultar na base de conhecimento"). Ao adotar uma base existente, a skill le o `.kb.yml`; ao criar uma nova, ela ajuda a configurar e grava o `.kb.yml`.
