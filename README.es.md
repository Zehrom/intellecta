# Intellecta

[English](README.md) · [Português (BR)](README.pt-BR.md) · **Español**

[![CI](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml/badge.svg)](https://github.com/Zehrom/intellecta/actions/workflows/ci.yml)

<p align="center"><img src="media/hero.svg" alt="Intellecta — memoria de proyecto barata en tokens para agentes de IA, en Markdown plano" width="100%"></p>

**Memoria de proyecto duradera y barata en tokens para agentes de IA — Markdown plano, sin RAG.**
`capturar → enlazar → lint`

_Un producto abierto de **Zehrom**._

**Intellecta** construye y cura una LLM-wiki para tu proyecto: una skill para **Claude Code** y **Codex CLI** (se invoca como `/intellecta`, o `/intellecta:intellecta` cuando se instala como plugin) — y un **servidor MCP** para cualquier otro cliente (Cursor, Windsurf, Claude Desktop). El conocimiento vive como Markdown en disco; el agente lee primero un índice liviano y abre solo lo que necesita. Los archivos fuente son la verdad — la wiki navegable, el índice de máquina `llms.txt` y el feed de embeddings son todos generados, y la wiki abre directo desde `file://`: sin servidor, sin pipeline de build, sin Node.js.

---

## El problema

Las sesiones de LLM no tienen estado. Cada conversación nueva empieza en frío — sin memoria de decisiones pasadas, convenciones ni preguntas abiertas. O reexplicás todo (caro) o perdés el contexto (caro del otro lado).

RAG es la respuesta habitual: trocear, embeber, indexar, recuperar. Funciona a escala, pero es maquinaria pesada para una persona o un equipo chico trabajando en local — y convierte tu prosa en fragmentos con pérdida que ya no podés volver a leer.

---

## El método — LLM-wiki

Una **LLM-wiki** es una wiki en Markdown que un agente construye y mantiene sobre fuentes inmutables. Intellecta es una, y tiene opinión. Cinco principios:

- **El Markdown es la verdad.** Todo lo demás — wiki, índices, embeddings — es generado y descartable. Editás el `.md`, regenerás.
- **Índice antes que contenido.** El agente lee un índice liviano y luego abre *una* entrada. Nunca carga la base entera.
- **Caliente y frío.** Un puñado de entradas siempre presentes (arquitectura, decisiones vivas) viajan en cada sesión; el resto se carga bajo demanda.
- **Toda afirmación es rastreable.** Fuentes inmutables en `raw/` más un `log.md` de solo anexado — nada de afirmaciones huérfanas.
- **Capturar no cuesta nada.** Dejás una nota con título y cuerpo; el tipo, el id, la fecha y los enlaces se infieren.

El ciclo es **`capturar → enlazar → lint`**: escribís la nota, dejás que se formen los backlinks, corrés el linter. Esa es toda la disciplina.

**Trabajo previo.** La forma tiene varios padres: las notas atómicas enlazadas del Zettelkasten, la separación fuente-luego-derivado de docs-as-code, y [A-MEM](https://arxiv.org/abs/2502.12110) (NeurIPS 2025), que formalizó la memoria agéntica tipo Zettelkasten. Andrej Karpathy la nombró y popularizó como [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) en abril de 2026, y el parecido de familia es real — `raw/` inmutable, una wiki generada, un archivo de esquema, la tríada ingest/query/lint. Eso es el esqueleto. Lo que Intellecta agrega es todo lo que mantiene viva una base después de la tercera semana: un presupuesto de contexto caliente/frío, un `.kb.yml` por base, un contrato de persistencia, un linter que es código y no instrucción, un Léxico, un dossier de curaduría por TF-IDF, una wiki estática y un servidor MCP. "LLM-wiki" se usa acá como categoría, igual que "docs-as-code".

**Por qué lo caliente se declara, no se mide.** El presupuesto caliente/frío se apoya en una sola afirmación: lo que un agente debe llevar siempre es la entrada que dice *dónde vive cada cosa*, no la que todos citan. [HITS, de Kleinberg](https://en.wikipedia.org/wiki/HITS_algorithm), trazó esa línea en 1999 — una *autoridad* es apuntada por muchos (contenido); un *hub* apunta a muchos (la lista que te guía hacia las autoridades) — y las dos se miden en ejes opuestos. Si ordenás una base por enlaces entrantes, el contenido sube y el mapa se hunde: por eso `guia: true` lo declara el autor y el grado de salida solo lo *sugiere*. [Diátaxis](https://diataxis.fr/) hace el mismo movimiento con la documentación: clasificar una página por la necesidad que atiende, nunca por su popularidad. Y el modo de falla no es hipotético en recuperación agéntica — hay sistemas graph-RAG que navegan por PageRank personalizado y están [documentados](https://arxiv.org/pdf/2503.04338) desviándose hacia nodos hub de alto grado antes de llegar a la evidencia que importa. El argumento a favor de un contexto fijo y chico frente a uno rankeado es el mismo que hace el [playbook de llms.txt para agentes de código](https://dev.to/toyama0919/using-llmstxt-with-cursor-and-claude-code-a-concrete-playbook-4jln): la ganancia son puntos de entrada predecibles y menos contexto permanente, no rankings.

---

## Por qué es diferente

Hoy hay muchas herramientas que le ponen Markdown adelante a un agente — la LLM Wiki de Karpathy como patrón, Basic Memory y ReMe como productos, las propias skills de agente de Obsidian. La ventaja no es el Markdown, y tampoco es el "sin RAG" (la industria ya se movió para allá). Es lo que mantiene viva una base después de la tercera semana:

- **Un contrato de persistencia, no una buena intención.** Intellecta cablea el `CLAUDE.md`/`AGENTS.md` del proyecto *y* hooks de sesión, así "registrá esto en la base" se dispara de forma determinista en vez de depender de que el modelo se acuerde. Los hooks solos no son nuevos — claude-mem graba cada sesión con ellos —, pero el contrato decide *qué* entra (conocimiento duradero y curado, en Markdown) y *en cuál* base.
- **Un presupuesto de contexto.** Caliente/frío con tope duro: un puñado de entradas siempre presentes más la que señala el índice. Ninguna otra tiene noción de lo que el agente debería saber siempre — ni de lo que *no* debe cargar.
- **Curaduría con humano en el circuito.** El Curador lee un dossier TF-IDF barato, aplica juicio real y propone fusiones / mudanzas / enlaces / cambios de estado — vos confirmás por lote. El mantenimiento es lo que mata a todo segundo cerebro; esta es la respuesta.
- **Cero infraestructura, todas las caras generadas.** Solo stdlib — sin base vectorial, sin servidor, sin Node. El mismo Markdown se vuelve una wiki `file://`, un índice `llms.txt`, un feed JSONL para embeddings y un servidor MCP.

Mirá la [comparación](#comparación) más abajo.

---

## Funcionalidades

**Para el agente (eficiencia de tokens)**
- Capas de temperatura caliente/frío — las entradas con `guia: true` + `temperatura: quente` se cargan automáticamente en cada sesión. Lo caliente se reserva para **entradas-índice**: la síntesis, los mapas de ramas, la puerta de entrada de un componente. Todo lo demás es frío y se carga bajo demanda, por más citado que sea.
- Recuperación índice-primero: `README.md` → entradas calientes → una entrada fría → listo. Reemplaza a RAG para casi todo el conocimiento de proyecto, a una fracción del costo en tokens.
- Backlinks automáticos: `links_to` (referencias hacia adelante) y `cited_by` (índice inverso) calculados en build a partir de los enlaces Markdown.
- Índice curado `llms.txt` en la raíz de la base (estándar llms.txt) — un mapa legible por máquina que enlaza a las entradas reales, primero las calientes. Sus consumidores reales hoy son agentes de código (Cursor, Claude Code, Continue, Cline), no crawlers web.
- Trazabilidad a nivel de fuente: fuentes inmutables en `raw/` + `log.md` de operaciones, solo anexado.

**Para la wiki (consumo humano)**
- Wiki HTML estática generada por un único script de Python — abre en cualquier navegador vía `file://`
- Búsqueda de texto completo con normalización de acentos y resaltado en línea — índice fragmentado: metadatos livianos + `searchText` por adelantado, contenido por entrada cargado bajo demanda (escala sin enviar la base entera)
- Renderizado de artículo con flujo de documento: Markdown en línea (negrita/cursiva/código/enlaces, citas, reglas, tablas) y diagramas Mermaid (Mermaid va empaquetado localmente — renderiza offline, sin CDN)
- Alternador de modo oscuro (persistente) + paletas de tema por base — teñidas por acento, definidas con `theme:` en `.kb.yml`
- Árbol explorador plegable agrupado por módulo → colección, con estado persistido por nodo
- Grafo dirigido por fuerzas de los backlinks — arrastrás nodos, zoom/paneo, hover para enfocar, clic para navegar
- Exportación RAG: `rag-index.jsonl` — una línea JSON de texto plano por entrada, lista para Chroma, Pinecone o cualquier pipeline de embeddings
- Señales visuales: entradas calientes (punto naranja / halo en el grafo / badge) y banderas de calidad (confianza baja, laguna)

**Para el flujo de trabajo**
- Un `.kb.yml` por base — la skill lo lee y lo respeta, sin configuración global
- Soporta bases paralelas con roles distintos (personal vs. oficial) y ruteo entre ellas
- Linter (`lint-kb.py`): errores — enlaces `.md` rotos, exceso de calientes, índice por encima del tope, `vigencia` inválida en el Léxico; advertencias — caliente sin `guia`, huérfanas, wikilink sin destino, `a validar` vencido, confianza baja, lagunas, títulos duplicados, frontmatter faltante, carpeta que creció sin README propio, copias de conflicto de Drive
- Normalizador masivo de frontmatter (`frontmatter-kb.py`): completa el frontmatter faltante en todos los `.md` de una pasada (dry-run por defecto, `--write` para aplicar)
- Funciona tanto con Claude Code (`/intellecta`) como con Codex CLI
- La base vive **en local, en Google Drive o en puente entre ambos** (`mundo` en `.kb.yml`) — y migra entre ellos, en los dos sentidos, con un comando (`mundo-kb.py`)

---

## Operaciones — qué le pedís a /intellecta

`/intellecta` es un único disparador; pedí en lenguaje natural y corre el paso correcto:

- **Capturar** — dejás una nota (título + cuerpo en la carpeta correcta); `id`/`type`/`collection`/`updated` se infieren.
- **Ingerir** — para material de afuera (un documento, una transcripción, un paper): se estaciona en `raw/`, se acuerdan los puntos con vos *antes* de escribir, y recién ahí se escribe la entrada **y se actualiza cada vecina que toca** — conceptos que confirma o contradice, páginas de `entidades/` que nombra, enlaces en ambas puntas.
- **Consultar** — índice-primero: `README` → entradas calientes → la única entrada fría. Reemplaza a RAG, ahorra tokens. Responder es escribir: una síntesis entre entradas aterriza en `analises/`, una entrada equivocada se corrige, un callejón sin salida se vuelve un esbozo con `lacuna: true`.
- **Curador** — "ordená la base": un dossier propone fusiones / mudanzas / enlaces / promociones de estado (con vos en el circuito), más el contrato de persistencia.
- **Léxico** — decodificar términos (siglas, apodos, equivocados o ambiguos) antes de responder.
- **Wiki / llms.txt** — generar los artefactos: el *contrato* que leen los consumidores externos — un sitio de docs, búsqueda/chat, un tablero (por ejemplo una futura herramienta compañera, **Vox**).

---

## Cero dependencias

El generador de la wiki (`assets/build-wiki.py`) usa solo la biblioteca estándar de Python. Sin `pip install`. Sin Node.js. Sin pipeline de build.

```
python build-wiki.py <ruta-a-tu-base>
```

Eso es todo. Genera `wiki/index.html` + `wiki/data/search-index.js` + `wiki/data/rag-index.jsonl`, más `llms.txt` en la raíz de la base (un índice curado para LLMs, siguiendo el estándar [llms.txt](https://llmstxt.org)).

---

## Cómo funciona

```
tu-base/
├── .kb.yml                  # config de la base (nombre, idioma, estructura, rol)
├── README.md                # índice: el mapa — qué existe y dónde
├── overview.md              # opcional — la síntesis; caliente por defecto
├── llms.txt                 # generado — índice curado para LLMs (estándar llms.txt)
├── log.md                   # bitácora de operaciones, solo anexado (la escribe el agente)
├── raw/                     # fuentes inmutables — solo lectura, no se ingieren
├── conceitos/
│   └── algun-concepto.md    # entrada atómica con frontmatter
├── decisoes/
│   └── alguna-decision.md
├── entidades/               # opcional — personas/equipos/servicios, hechos fechados y con fuente
│   └── algun-servicio.md
├── analises/                # opcional — segundo orden: derivadas de otras entradas
│   └── alguna-comparacion.md
└── wiki/                    # generado — no editar a mano
    ├── index.html
    ├── app.js
    ├── styles.css
    └── data/
        ├── search-index.js  # metadatos livianos + searchText (sin bloques pesados)
        ├── entries/         # un fragmento <slug>.js por entrada, carga diferida
        └── rag-index.jsonl
```

### Frontmatter de la entrada

Una captura solo necesita título y cuerpo — el bloque de frontmatter en sí es opcional. El build (y `frontmatter-kb.py`) infieren `id`, `type` (de la carpeta), `collection` y `updated` (de una fecha en el cuerpo, si no del mtime del archivo):

```markdown
# Un concepto que se sostiene solo

El cuerpo va acá. Nada más es obligatorio.
```

Agregá frontmatter solo para sobrescribir una inferencia o activar una funcionalidad:

```yaml
---
title: Título de la entrada      # si no, el primer H1, y después el nombre de archivo
type: conceito                   # si no, se infiere de la carpeta (decisoes → decisao, …)
status: consolidado             # rascunho | consolidado | a validar | obsoleto | superseded
tags: [tag-a, tag-b]
favorite: false                  # true = seleccionada por defecto al abrir la wiki
guia: true                       # entrada-índice: dice dónde vive cada cosa — la razón para ser caliente
temperatura: quente              # quente = se carga en cada sesión | fria (por defecto) = bajo demanda
confianca: alta                  # señal de calidad: alta | media | baixa  (lacuna: true marca una laguna)
---
```

### `.kb.yml`

```yaml
nome: mi-base
idioma: es                      # o pt-BR, en-US, etc.
indice: README.md
estrutura: numerada-tematica    # numerada-tematica | tematica | plana
papel: oficial                  # unica | oficial | pessoal
arquivo_legado: _arquivo/
artefatos_html: true            # habilita la generación de la wiki
temperatura_padrao: fria
max_quentes: 5
mundo: local                    # local | drive | ponte — ver abajo
```

---

## Versionado

Una base son solo archivos, así que hace un repo Git excelente. La regla: **versioná la fuente, ignorá el build.**

- **Commitear:** `*.md`, `.kb.yml`, `README.md`, `raw/`, `log.md` y `llms.txt`.
- **Ignorar:** la carpeta de la wiki (`wiki/` por defecto; `docs/` si ponés `wiki_dir: docs`) — la regenera `build-wiki.py`, y su `search-index.js` cambia en cada build. Hay un archivo de ignore listo en [`references/kb.gitignore`](references/kb.gitignore).
- **Mensajes de commit** (Conventional Commits, scope `kb`): `docs(kb): add <entrada>`, `docs(kb): update <entrada>`, `chore(kb): lint pass AAAA-MM-DD`.

**¿Publicar la wiki?** El build escribe en `wiki/` por defecto; GitHub Pages sirve nativamente la raíz de una rama o `/docs`. Para publicar vía Pages, poné `wiki_dir: docs` en `.kb.yml`, commiteá la carpeta (sacala del `.gitignore`) y apuntá Settings → Pages → *Deploy from a branch* → `/docs`. O quedate con `wiki/` y desplegá vía Actions — elegí un camino.

> ¿Ya commiteaste `docs/` antes de agregar el ignore? `.gitignore` solo afecta archivos *no rastreados* — corré `git rm -r --cached wiki/` una vez (los archivos quedan en disco) y después commiteá.

---

## Local, Google Drive o ambos

Una base puede vivir en la carpeta del proyecto (`mundo: local`, por defecto), en una carpeta compartida de Google Drive (`mundo: drive` — el proyecto guarda solo el `.kb.yml`, como puntero que todo script sigue) o en ambos, sincronizados (`mundo: ponte`, "puente": historial de git en la copia local, Drive para quien no está en el repositorio).

```bash
python <skill>/assets/mundo-kb.py mi-kb --to ponte --drive "Unidades compartidas/Equipo/kb" --write
python <skill>/assets/mundo-kb.py mi-kb --sync --write
python <skill>/assets/mundo-kb.py mi-kb --to drive --write
```

- **Drive es una carpeta, no una API.** Google Drive para computadoras ya sincroniza; Intellecta solo encuentra la carpeta — sin OAuth, sigue siendo solo stdlib. `drive:` se escribe como lo ves y se resuelve en cualquier máquina: cualquier letra de disco, macOS y el idioma del Drive (`My Drive` = `Meu Drive` = `Mi unidad`).
- **Migrá en cualquier dirección** — local → drive, drive → local, entrar y salir del puente, o conectar un clon nuevo a una base que ya vive en Drive. Dry-run antes; un archivo local solo sale después de verificado, byte a byte, en Drive.
- **El puente nunca sobrescribe.** Sincronización de 3 vías: un cambio de un lado se copia; un cambio de ambos lados es un conflicto que te espera (o `--prefer local|drive`); `log.md` se fusiona por línea; lo borrado va a una papelera; un lado vacío (Drive desmontado) aborta la pasada.
- **Nativo, no recordado.** Con una base en puente, el Curador sincroniza al inicio y al final de la sesión; en `drive`, el hook de sesión le pasa al agente la ruta real.

Detalles: [`references/mundo.md`](references/mundo.md).

---

## Instalación

**Requisito: Python 3.10+ en el PATH** (solo stdlib, sin `pip install`). Sin él la skill igual funciona — el agente lee y escribe la base por el índice — pero los scripts no corren: wiki, linter, dossier del Curador, el hook de sesión, la sincronización de `mundo` y el servidor MCP. En Windows: `winget install Python.Python.3.12`.

**Claude Code — plugin (recomendado).** En una sesión de Claude Code:

```
/plugin marketplace add Zehrom/intellecta
/plugin install intellecta@zehrom
```

La skill aparece como `/intellecta:intellecta` (o simplemente pedilo; se dispara por la descripción). Para actualizar después: `/plugin marketplace update zehrom`. El plugin trae también los hooks de sesión del Curador: corren en todo proyecto, pero quedan mudos salvo que el proyecto haya aceptado el contrato de persistencia (`curador-kb.py <proyecto> --write`), y no se escribe nada en el `.claude/settings.json` del proyecto.

**Cualquier herramienta del estándar Agent Skills (Claude Code, Codex, Cursor y otras):**

```bash
npx skills add Zehrom/intellecta
```

**Codex y ChatGPT — plugin de OpenAI.** El `npx skills add` de arriba ya lo instala para Codex. Para el directorio de plugins de OpenAI, `python scripts/build-openai-package.py` genera `dist/intellecta-openai-<versión>.zip`: solo la skill, sin los hooks de sesión que el directorio no acepta — el Curador sigue valiendo por el contrato en `AGENTS.md`.

**Manual — clonar y enlazar** (desarrollo, o para fijar una versión). Este repo es la skill en sí; apuntá tus herramientas hacia él con junctions de directorio (en Windows no hace falta ser admin):

**Windows**
```powershell
# Claude Code
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\intellecta" `
         -Target "C:\ruta\a\intellecta"

# Codex (versiones viejas leen ~/.codex/skills)
New-Item -ItemType Junction -Path "$env:USERPROFILE\.agents\skills\intellecta" `
         -Target "C:\ruta\a\intellecta"
```

**macOS / Linux**
```bash
# Claude Code
ln -s /ruta/a/intellecta ~/.claude/skills/intellecta

# Codex (versiones viejas leen ~/.codex/skills)
ln -s /ruta/a/intellecta ~/.agents/skills/intellecta
```

Las dos herramientas comparten el mismo repo vía el junction/symlink — un `git pull` y las dos ven la actualización al instante.

**Dónde están los scripts.** Los comandos de este README usan `<skill>/assets/...`: `<skill>` es la carpeta donde está instalado Intellecta — tu clon (enlazado en `~/.claude/skills/intellecta`) en la instalación manual, `~/.claude/plugins/cache/zehrom/intellecta/<versión>/` en el plugin, o la carpeta que eligió `npx skills`. Casi nunca hace falta tipearlos: pedíselo a `/intellecta` y el agente corre el script correcto desde donde esté instalado.

---

## Cualquier cliente MCP (Cursor, Windsurf, Claude Desktop)

La misma base es alcanzable desde cualquier cliente MCP a través de un servidor incluido — implementado en Python stdlib puro, **sin SDK `mcp`, sin `pip install`**. Agregalo a los `mcpServers` de tu cliente (plantilla en [`references/mcp.json`](references/mcp.json)):

```json
{
  "mcpServers": {
    "knowledge": {
      "command": "python",
      "args": ["/ruta/abs/a/intellecta/assets/mcp-kb.py", "/ruta/abs/a/tu-base"]
    }
  }
}
```

Expone el flujo índice-primero como herramientas:

| Herramienta | Qué hace |
|------|--------------|
| `kb_index` | el índice liviano — ids, títulos, tipos, resúmenes, sin cuerpos. Se lee primero. |
| `kb_hot` | texto completo de todas las entradas calientes — se carga una vez por tarea |
| `kb_search` | búsqueda de texto completo → ids de entradas + fragmentos, para ubicar la entrada fría |
| `kb_get` | Markdown completo de una entrada por id |
| `kb_capture` | crea una entrada nueva (nunca sobrescribe) — persistir memoria desde cualquier cliente |

Misma disciplina de recuperación, mismo Markdown fuente — ahora también desde editores y apps de escritorio.

---

## Inicio rápido

```bash
# 1. Instalá — en una sesión de Claude Code: /plugin marketplace add Zehrom/intellecta
#    y después /plugin install intellecta@zehrom. O cloná y enlazá (pasos 1-2):
git clone https://github.com/Zehrom/intellecta

# 2. Enlazala en tu herramienta (ver Instalación arriba para junctions de Windows)
ln -s "$(pwd)/intellecta" ~/.claude/skills/intellecta

# 3. Creá una base de conocimiento nueva
mkdir mi-proyecto-kb && cd mi-proyecto-kb

# 4. Pedile a Claude Code que la configure
# En tu sesión de Claude Code: /intellecta
# La skill detecta que no hay .kb.yml, hace unas preguntas y arma el andamiaje.

# 5. Generá la wiki (cuando quieras)
python <skill>/assets/build-wiki.py .
# Abrí wiki/index.html en tu navegador
```

---

## Uso en el día a día

**Proyecto nuevo (base desde cero).** Corré `/intellecta`. Sin `.kb.yml` presente, la skill hace un par de preguntas (nombre, idioma, rol, tema) y arma el `.kb.yml` + un índice `README.md`.

**Adoptar un proyecto existente (con `.md` ya presentes, o ninguno).** Un comando arranca la base entera — elige dónde vive, arma `.kb.yml` + índice, normaliza el frontmatter y construye la wiki:

```
python <skill>/assets/init-kb.py <proyecto> --type dev|pessoal|docs   # dry-run
python <skill>/assets/init-kb.py <proyecto> --type dev --write          # aplica
```

- `dev` → base en una **subcarpeta** `knowledge/`, así nunca toca el `README.md`/`CLAUDE.md` del repo.
- `pessoal` → la carpeta misma es la base. `docs` → en el lugar, orientada a conceptos/fuentes.

Dry-run por defecto; nunca sobrescribe; idempotente. El andamiaje es determinista — después el agente (vía `/intellecta`) hace la *adopción guiada*: resúmenes, caliente/frío, backlinks, índice. (¿Solo necesitás el frontmatter completo, sin andamiaje? `frontmatter-kb.py <base> --write` hace únicamente eso — solo completa.)

**Capturar (el movimiento diario).** Dejá una nota en la carpeta correcta (`decisoes/`, `conceitos/`, …) con un título `# H1` y el cuerpo — eso es todo lo obligatorio. `type` (por la carpeta), `id`, `collection` y `updated` se infieren.

**Actualizar la wiki (`wiki/`) — no es automático.** Regenerá cuando quieras:

```
python <skill>/assets/build-wiki.py <base>
```

Para reconstrucción automática al guardar, dejá el watcher corriendo en una terminal:

```
python <skill>/assets/watch-wiki.py <base>
```

**Abrir / buscar.** Doble clic en `wiki/index.html` (`file://`, sin servidor). Búsqueda, modo oscuro, árbol, grafo y Mermaid funcionan offline.

**Chequeo de salud (opcional).** `python <skill>/assets/lint-kb.py <base>` marca enlaces rotos, huérfanas, exceso de calientes, confianza baja y lagunas.

El flujo: capturar → `frontmatter-kb --write` → `build-wiki` (o el watcher) → abrir `wiki/index.html`.

---

## Curador — curaduría semántica y el contrato de persistencia

**Curador** es la curaduría activa de Intellecta, con dos mitades: mantiene limpio lo que ya está en la base (ordenamiento) y hace que el proyecto *alimente* la base (contrato de persistencia). Un bibliotecario ordena los estantes y además se asegura de que los papeles lleguen al archivo.

**Ordenamiento.** El linter atrapa defectos *mecánicos* (enlaces rotos, exceso de calientes, estado vencido). El Curador atrapa los *semánticos* — duplicación, deriva, conexiones perdidas — y los resuelve **con vos en el circuito**, nunca en silencio.

```
python <skill>/assets/intellecta-kb.py <base>          # dossier en Markdown (--json para salida de máquina)
```

El script es el esqueleto determinista: calcula similitud coseno TF-IDF entre entradas (sin embeddings, sin red, solo stdlib) y emite una **lista corta de candidatos** en ocho baldes — casi-duplicadas (¿fusionar?), entradas mal ubicadas (¿mover?), enlaces sugeridos (cercanas pero sin enlazar), cambios de temperatura (por función — `guia: true`, nunca por cantidad de citas), hubs no declarados (grado de salida por encima del de entrada — la firma HITS de una entrada-índice que nadie marcó), deriva de ciclo de vida (estado vencido), **contradicciones** y deriva del índice (ausentes del README) — más un **mapa semántico** compacto (título + resumen por entrada).

**Las contradicciones se citan, no se puntúan.** Dos entradas pueden estar bien formadas cada una y estar equivocadas en conjunto — el defecto más peligroso que puede cargar una base, porque las dos se leen como verdaderas. El dossier marca pares cercanos por tema con tres señales léxicas — el mismo término con números disjuntos (`TTL de 300s` vs `TTL de 900s`), un lado negando lo que el otro afirma, o dos decisiones vivas sobre un tema sin que ninguna esté marcada `superseded` — y siempre imprime **los dos fragmentos en conflicto**, para que el juicio salga del texto.

**Sin un segundo modelo de embeddings — el motor es el agente.** ¿Por qué no acoplar Ollama o sentence-transformers? Porque la skill ya corre adentro de un modelo semántico fuerte. TF-IDF es solo la lista corta léxica barata; el juicio semántico real es del agente. Lo único que compran los embeddings en RAG — encontrar lo parecido sin leer todo — ya lo resuelve el índice-primero: el mapa semántico es lo bastante chico como para que el agente lo recorra entero, así que atrapa los casos que lo léxico pierde (misma idea, otras palabras) al costo de títulos+resúmenes y cero dependencias. El agente lee solo las entradas marcadas, descarta falsos positivos, propone un plan agrupado por acción y **confirma cada lote con vos** antes de fusionar, mover o reenlazar. Las fusiones conservan historia (`superseded`/`_archive/`), las mudanzas arreglan los enlaces entrantes, y la pasada cierra con una línea en `log.md`, una reconstrucción de la wiki y un lint que prueba que nada se rompió.

**Contrato de persistencia.** Una base solo ayuda si el conocimiento efectivamente aterriza en ella — y la memoria nativa no puede garantizarlo (es puntual y personal). Así que el Curador planta la regla donde el agente la carga en cada sesión:

```
python <skill>/assets/curador-kb.py <proyecto> --write     # contrato + hooks (dry-run sin --write)
```

Anexa un bloque idempotente al `CLAUDE.md` **y** al `AGENTS.md` del proyecto ("registrá conocimiento duradero en la base, consultá el índice primero, dejá la memoria nativa para pistas efímeras") y fusiona hooks de sesión en `.claude/settings.json`: `SessionStart` inyecta un recordatorio de una línea al inicio de cada sesión — el refuerzo determinista — y, en una base en puente con Drive, `SessionEnd` sincroniza al salir. Instalado como plugin, los hooks vienen con el plugin y no se escribe nada en `settings.json`. Aditivo y seguro: nunca sobrescribe, nunca duplica, nunca rompe un `settings.json` inválido. Corrélo justo después de la adopción, para que el gesto que crea la base también instale la disciplina que la mantiene alimentada.

**¿Más de una base en un proyecto?** El Curador encuentra cada `.kb.yml` por su cuenta, lee el `role` de cada base (personal/oficial) y la regla de `routing`, y escribe un único contrato que las lista con la guía de cuál usar — sin configuración extra. (Por ejemplo: una base personal de estrategia fuera del repo + la base oficial del equipo adentro.)

## Economía de tokens (medida)

El orden de recuperación que reemplaza a RAG:

```
índice README.md         (mapa liviano de toda la base)
    ↓
Todas las entradas quente (contexto permanente de sesión — arquitectura, decisiones vivas)
    ↓
Una entrada fría          (lo específico que necesitás)
    ↓
Adjuntos / código         (solo si la entrada apunta ahí)
```

Responder una pregunta nunca necesita la base entera — solo el índice, las entradas calientes y la única entrada fría que importa. `tokens-kb.py` mide la diferencia sobre **tu** base:

```
python <skill>/assets/tokens-kb.py <base>
```

Reporta dos estrategias para la misma pregunta — *dump* (índice + todas las entradas) vs *índice-primero* (índice + calientes + una fría):

```
base chica de laboratorio (18 entradas):  6.933 → 2.909 tokens   ·  58% menos  (peor caso)
base real más grande      ( 9 docs largos): 24.264 → 5.904 tokens  ·  76% menos
```

El ahorro **crece con la base**: el *dump* escala con toda la bóveda, mientras que el *índice-primero* se mantiene casi plano (índice + calientes + una entrada). El conteo usa `tiktoken` si está instalado, si no una estimación de ~4 caracteres por token — la proporción es independiente del tokenizador.

Límite recomendado: **5 entradas calientes por base** — y como caliente significa `guia: true`, ese techo es sobre todo una consecuencia: una base tiene pocas puertas de entrada genuinas. La síntesis, el mapa de ramas, el punto de entrada de cada componente vivo.

**Pero barato es solo la mitad de la afirmación.** `tokens-kb.py` asume que la entrada correcta fue encontrada — la "una entrada fría" de su aritmética es el objetivo que vos le pasaste. Si el índice tiene señal suficiente para *llegar* a esa entrada es otra pregunta, y `eval-kb.py` es lo que la responde:

```
python <skill>/assets/eval-kb.py <base> --scaffold   # escribir las preguntas
python <skill>/assets/eval-kb.py <base>              # armar la corrida
python <skill>/assets/eval-kb.py <base> --score      # acierto x costo
```

El agente ve solo el índice y las entradas calientes, nombra la única entrada fría que abriría, y el script puntúa eso contra la entrada-patrón de cada pregunta — así el titular es **acierto de ruteo a un costo de tokens medido**, no uno sin el otro. Es un detector de regresión y una sonda de calidad del índice, no un benchmark adversarial: te dice de forma confiable si el índice de hoy rutea mejor que el del mes pasado. Cada fallo nombra una entrada que existe y no fue alcanzada — un defecto del índice, y la entrada para la próxima pasada del Curador.

---

## Estructura del repo

```
intellecta/
├── SKILL.md                # instrucciones de la skill (frontmatter name + description)
├── README.md               # el archivo en inglés
├── README.pt-BR.md         # traducción al portugués (BR)
├── README.es.md            # este archivo (español)
├── VERSION                 # fuente única de la versión (plugin.json la sigue)
├── CHANGELOG.md            # historial de cambios, pt-BR (+ CHANGELOG.en.md, CHANGELOG.es.md)
├── media/hero.svg          # imagen hero del proyecto (banner del README)
├── media/icon.svg          # ícono cuadrado (paquete del plugin de OpenAI)
├── .claude-plugin/         # manifiestos de plugin y marketplace de Claude Code (versión = VERSION)
├── packaging/openai/       # manifiesto del plugin de OpenAI, formato portable (versión = VERSION)
├── hooks/hooks.json        # hooks del Curador en el plugin — mudos sin el contrato en el proyecto
├── skills/intellecta/      # entrada del plugin: da nombre fijo a la skill y apunta al SKILL.md de la raíz
├── references/             # lectura bajo demanda — divulgación progresiva
│   ├── adoption.md         # crear/adoptar una base; formato completo de .kb.yml
│   ├── collections.md      # lexico/, entidades/, analises/, overview.md
│   ├── curador.md          # protocolo de ordenamiento + contrato de persistencia
│   ├── ingest.md           # ingerir material externo a la base
│   ├── graphify.md         # leer un grafo ajeno sin importar sus palabras
│   ├── eval.md             # harness de ruteo: acierto x costo en tokens
│   ├── artifacts.md        # wiki HTML, llms.txt, exportación RAG, servidor MCP
│   ├── maintenance.md      # linting, normalización de frontmatter, Git
│   ├── mundo.md            # dónde vive la base: local, Google Drive o en puente
│   ├── python.md           # chequeo de Python: detecta, ofrece instalar, nunca callado
│   ├── models.md           # plantillas: .kb.yml, índice, entrada, decisión, fuente, log
│   ├── kb.gitignore        # .gitignore listo para una base de conocimiento
│   └── mcp.json            # ejemplo de configuración mcpServers
├── assets/
│   ├── build-wiki.py       # generador de wiki estática (Python stdlib puro)
│   ├── watch-wiki.py       # regenera la wiki al guardar (sondeo de 1s, sin deps)
│   ├── lint-kb.py          # linter de la base (enlaces rotos, huérfanas, …)
│   ├── init-kb.py          # adoptar un proyecto existente (presets dev/pessoal/docs)
│   ├── frontmatter-kb.py   # normalizador masivo de frontmatter (dry-run / --write)
│   ├── tokens-kb.py        # mide índice-primero vs costo en tokens de la base entera
│   ├── eval-kb.py          # harness de ruteo — ¿el índice llega a la entrada correcta?
│   ├── mcp-kb.py           # servidor MCP (stdlib puro) — expone la base a cualquier cliente
│   ├── intellecta-kb.py    # dossier del Curador: candidatos TF-IDF (dups, deriva, contradicciones)
│   ├── curador-kb.py       # contrato de persistencia: CLAUDE.md/AGENTS.md + hooks de sesión
│   ├── mundo-kb.py         # local / Drive / puente: estado, sync de 3 vías, migración en ambos sentidos
│   └── wiki/               # plantilla de la wiki (index.html, app.js, styles.css, vendor/mermaid.min.js)
├── scripts/
│   ├── build-openai-package.py  # genera el ZIP del plugin de OpenAI (solo la skill, sin hooks)
│   ├── check-changelog-sync.py  # chequea que los tres CHANGELOG tengan las mismas versiones y secciones
│   ├── check-plugin-manifest.py # chequea plugin.json, marketplace.json y hooks contra VERSION y SKILL.md
│   ├── check-readme-sync.py # chequea que todas las traducciones del README queden sincronizadas
│   └── check-skill-size.py  # falla si el cuerpo de SKILL.md supera el presupuesto de 5k tokens
├── tests/                  # tests del build de la wiki, del renderizador de Markdown y del sync de mundo (corren en la CI)
├── .github/workflows/ci.yml # CI: chequeos + tests en cada push
├── agents/
│   └── openai.yaml         # metadatos de interfaz para Codex CLI
├── NOTICE                  # atribuciones (Mermaid incluido)
└── LICENSE                 # MIT
```

---

## Comparación

Contra las herramientas que realmente ocupan este espacio hoy — no apps de notas de propósito general. `prompt` significa que el comportamiento existe como una instrucción que el modelo puede seguir o no, no como código.

|                                            | Intellecta | LLM Wiki (gist) | Basic Memory | ReMe | Obsidian + Skills | claude-mem |
|--------------------------------------------|:---:|:---:|:---:|:---:|:---:|:---:|
| Markdown plano como fuente de verdad        | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| Sin índice/DB más allá de los `.md`         | ✓ | ✓ | — | — | — | — |
| Cero dependencias pip / npm                 | ✓ | ✓ | — | — | — | — |
| Automatización determinista (código, no prompt) | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Capas caliente/frío con tope duro           | ✓ | — | — | — | — | — |
| Hooks de sesión (en código, no prompt) | ✓ | — | — | — | — | ✓ |
| Contrato de persistencia (`CLAUDE.md`/`AGENTS.md`) | ✓ | — | — | — | — | — |
| Linter de la base (enlaces, huérfanas, estado) | ✓ | prompt | — | — | — | — |
| Curaduría conversada, confirmada por lote   | ✓ | prompt | — | — | — | — |
| Léxico — capa de decodificación de términos | ✓ | — | — | — | — | — |
| Wiki estática propia (`file://`, sin app)   | ✓ | — | — | — | — | — |
| `llms.txt` + exportación JSONL para embeddings | ✓ | — | — | — | — | — |
| Servidor MCP para cualquier cliente         | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Consolidación de notas sin que se la pidan  | — | — | — | ✓ | — | — |
| Historia bi-temporal + procedencia          | — | — | — | — | — | — |
| Puntaje en benchmark público                | — | — | — | — | — | — |

Las últimas tres filas son huecos honestos. La consolidación no pedida es el `auto_dream` de ReMe; la historia bi-temporal y la procedencia ya existen en herramientas como [mnemonic](https://github.com/modeled-information-format/mnemonic); y ninguna herramienta Markdown-first, esta incluida, fue medida todavía en el [Agent Memory Leaderboard](https://github.com/AML-memory/agent-memory-leaderboard). Están en el roadmap, en ese orden.

[claude-mem](https://github.com/thedotmack/claude-mem) es otra capa: graba cada sesión automáticamente en una base SQLite local, con búsqueda. Está en la tabla porque usa los mismos hooks de sesión; los dos pueden correr juntos.

---
## Licencia

MIT
