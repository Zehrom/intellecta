# Changelog

Todos los cambios notables de esta skill se registran aquí.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado sigue [SemVer](https://semver.org/lang/es/). La versión vigente
está en [`VERSION`](VERSION) (fuente única); el build la estampa en el pie de la
wiki, en el encabezado de `llms.txt` y en cada registro de `rag-index.jsonl`. Al
subir `VERSION`, mueve lo que esté en _Sin publicar_ a la nueva sección fechada y ajusta el
`version` de `.claude-plugin/plugin.json` (la CI exige que sean iguales).

## [Sin publicar]

## [0.12.0] — 2026-12-04

### Añadido

- **Paquete para el directorio de plugins de OpenAI (ChatGPT + Codex).**
  `scripts/build-openai-package.py` genera `dist/intellecta-openai-<versión>.zip` a partir de
  `packaging/openai/plugin.json` (formato portable, con `extensions.com.openai.interface`). El
  ZIP lleva la skill entera en `skills/intellecta/`, porque allí no existe
  `${CLAUDE_PLUGIN_ROOT}`, y va sin hooks, que el directorio público rechaza: el Curador sigue
  por el contrato en `AGENTS.md`. Con `--check` solo valida (versión, límites de los campos,
  ícono, archivos citados en `SKILL.md`, ausencia de hooks) y corre en la CI. Ícono cuadrado
  nuevo en `media/icon.svg`.

### Corregido

- `agents/openai.yaml` todavía llamaba a la skill "Knowledge"; ahora es Intellecta, en inglés.
- La entrada `skills/intellecta/SKILL.md` dice dónde está la raíz cuando el agente no expande
  `${CLAUDE_PLUGIN_ROOT}` (`../../SKILL.md`).

## [0.11.3] — 2026-12-04

### Corregido

- **README contrastado con el código, en los 3 idiomas.** Los valores de `status` del ejemplo
  (`aprovado`, que ningún script conoce) pasaron a ser los que usa el código: `rascunho`,
  `consolidado`, `a validar`, `obsoleto`, `superseded` (también en `models.md`). Los comandos
  usan `<skill>/assets/...`, con una nota sobre dónde queda esa carpeta en cada instalación
  (clon, plugin, `npx skills`). La sección del Curador cuenta el hook de fin de sesión del
  puente y el modo plugin. La lista del linter ganó los errores y advertencias que faltaban.
  La estructura del repo ganó `VERSION`, los changelogs, `NOTICE`, `tests/`, la CI y los
  chequeos. La comparación dejó de decir que solo Intellecta usa hooks: entró claude-mem, y el
  enlace a Talamus, que llevaba a una lista, dio paso a mnemonic. La instalación manual en
  Codex apunta a `~/.agents/skills`. En pt-BR volvieron la línea de `eval.md` y el enlace de
  la comparación. `curador.md` hablaba de siete categorías y listaba ocho.

## [0.11.2] — 2026-12-04

### Corregido

- **El frontmatter del `SKILL.md` no era YAML válido.** La `description` llevaba
  `Intellecta's curation: conversational` sin comillas; `: ` dentro de un escalar es un error
  de YAML, y Claude Code descartaba todo el frontmatter (*Failed to parse YAML frontmatter*).
  Instalada como plugin, eso ocultaba la skill de la lista del agente. El texto pasó a
  `Intellecta's curation — for conversational`, y `check-plugin-manifest.py` rechaza `: ` o
  ` #` en un escalar sin comillas en el frontmatter de ambos `SKILL.md`.

## [0.11.1] — 2026-12-04

### Corregido

- **La skill del plugin llevaba el nombre de la carpeta del caché.** Instalada desde el
  marketplace, aparecía como `intellecta:0-11-0`: un plugin de Claude Code nombra la skill
  por su carpeta, no por el `name` del frontmatter. Nueva entrada `skills/intellecta/SKILL.md`,
  que apunta al `SKILL.md` de la raíz vía `${CLAUDE_PLUGIN_ROOT}`; ahora es
  `intellecta:intellecta`. `check-plugin-manifest.py` exige que la entrada exista y repita
  `name` y `description` de la raíz.

## [0.11.0] — 2026-12-04

### Añadido

- **Plugin de Claude Code con marketplace propio.** Se instala con `/plugin marketplace add
  Zehrom/intellecta` y `/plugin install intellecta@zehrom`, sin clone ni junction. El repo
  sigue siendo la skill (el `SKILL.md` de la raíz carga como skill del plugin) y también lo
  encuentra `npx skills add Zehrom/intellecta`. El plugin trae los hooks del Curador en
  `hooks/hooks.json`, con `--remind --if-contract`: corren en todo proyecto y salen al
  instante donde el `CLAUDE.md`/`AGENTS.md` no tiene el contrato. Nuevo
  `scripts/check-plugin-manifest.py`, en la CI, exige la versión del plugin igual a
  `VERSION`, el marketplace, el nombre en `SKILL.md` y los scripts citados en los hooks.

### Cambiado

- **El Curador sabe cuándo corre desde un plugin.** `--remind`/`--sync` corren sin la
  ruta del proyecto (usan `CLAUDE_PROJECT_DIR` o la carpeta actual), `--if-contract` sale
  sin recorrer el árbol cuando el proyecto no tiene el contrato y, corriendo desde el
  caché de plugins, el Curador no escribe hook en `.claude/settings.json` (la ruta del
  caché cambia con cada versión).

## [0.10.0] — 2026-12-04

### Añadido

- **Python: chequear, ofrecer, nunca instalar callado.** Nuevo `references/python.md`,
  leído antes del primer script de la sesión: detecta Python 3.10+ (incluido el `python`
  falso de la Microsoft Store, que sale con 9009), usa `py -3`/`python3` cuando solo existen
  esos, ofrece el comando de instalación por sistema (`winget ... --scope user`, sin admin) y
  solo lo corre con el sí del usuario; sin Python, sigue solo con el agente.

- **Dónde vive la base: local, Google Drive o puente.** Nueva clave `mundo` en
  `.kb.yml` (`local` | `drive` | `ponte`, alias `world`/`bridge`) y nuevo
  `assets/mundo-kb.py`. En `drive`, la base vive en una carpeta de Google Drive y el
  proyecto guarda solo el `.kb.yml` como puntero — lint, build, tokens, eval,
  frontmatter, el dossier del Curador y el servidor MCP lo siguen; la wiki se genera en
  el puntero, nunca en Drive. En `ponte`, una copia de cada lado, reconciliadas por una
  sincronización de 3 vías contra el estado de la última pasada: un conflicto nunca
  sobrescribe, `log.md` se fusiona por línea, lo borrado va a `.kb-ponte/lixeira/`, un
  lado vacío (Drive desmontado) o un borrado masivo aborta. `--to` migra entre
  cualquier par de mundos, en los dos sentidos, y conecta un proyecto nuevo a una base
  que ya está en Drive. Drive se trata como carpeta, no como API (sin OAuth, sigue
  siendo solo stdlib); `drive:` es portable entre máquinas, letras de disco, macOS e
  idiomas del Drive (`My Drive` = `Meu Drive` = `Mi unidad`). El Curador ahora sabe
  dónde vive la base: el contrato lo dice, el recordatorio de inicio de sesión entrega
  la ruta real y, en puente, sincroniza antes — y un hook `SessionEnd` nuevo sincroniza
  al salir. El linter avisa de copias de conflicto del sincronizador (`x (1).md`).
  Referencia: `references/mundo.md`; test: `tests/test-mundo-kb.py`, en la CI.

- **`CHANGELOG.en.md` y `CHANGELOG.es.md`**, traducciones de este archivo (que sigue
  siendo la referencia, en pt-BR — a diferencia de los READMEs, donde el inglés es la
  referencia). Nuevo `scripts/check-changelog-sync.py`, la misma lógica de
  `check-readme-sync.py` adaptada al changelog: compara la espina de headings entre los
  tres archivos y, además, exige que todo heading de versión (`## [x.y.z] — fecha`) sea
  **idéntico** en los tres — el número y la fecha son un hecho, no prosa a traducir.
  Corriendo en la CI.

### Corregido

- **El hook del Curador sin Python ya no falla en cada sesión.** El comando termina en
  `; exit 0`, válido en Git Bash y PowerShell 5.1; correr el Curador de nuevo actualiza el hook.

- **Instalación en el README.** La junction de Windows creaba `skills\knowledge`,
  pero la skill se llama `intellecta`; el clone en pt-BR apuntaba a `seu-usuario`. Y el
  requisito de Python 3.10+ en el PATH pasa a estar dicho, con lo que la skill pierde sin él.

- **Curador con una base fuera del proyecto** (`--base <ruta absoluta>`) caía con
  `ValueError` al armar la ruta relativa; ahora usa la ruta absoluta.

## [0.9.0] — 2026-09-24

### Añadido

- **Presupuesto del índice, exigido por el linter.** El `README.md` de la base era el
  único archivo pagado en *toda* sesión y el único que `lint-kb.py` nunca miraba —
  incluso lo eximía del chequeo de huérfanas. Tres chequeos nuevos: **índice por encima
  del techo** (aviso > 6 KB, error > 12 KB, ajustables con
  `indice_aviso_kb`/`indice_max_kb`), **carpeta temática con 4+ entradas y sin
  `README.md` propio** (`readme_por_pasta_min`) y **índice que vuelve a listar un enlace
  que el README de la colección ya lista**. Los tres describen el mismo defecto desde
  ángulos distintos: el índice engorda para compensar colecciones que nunca tuvieron
  puerta de entrada, y la lista duplicada en la raíz es la que se pudre. Caso real que lo
  motivó: un índice de 30 KB (~8,8k tokens por sesión) que volvía a listar 13 de los 29
  documentos de una colección cuyo propio README ya listaba 28 — reducido a 4 KB sin
  perder nada.

- **README en español** (`README.es.md`), tercera traducción. `check-readme-sync.py`
  deja de estar pareado EN↔PT y pasa a exigir N idiomas contra el inglés como
  referencia: un idioma nuevo entra en `LANGS` y se exige igual; si el archivo declarado
  no existe, el chequeo falla en vez de pasar en silencio. Sigue verificando solo la
  **espina de secciones**, no el contenido — dos traducciones pueden tener las mismas 19
  secciones y decir cosas distintas dentro de ellas, y eso sigue siendo responsabilidad
  de quien edita.

- **Hook de pre-commit** (`lint-kb.py <base> --install-hook`). Escribe un `pre-commit` en
  el repositorio de la base que corre el linter **solo** cuando hay un `.md` de la base
  (o su `.kb.yml`) en el staged, y **bloquea el commit** si hay error; `--no-verify` sigue
  siendo la vía de escape deliberada. Existe porque una regla que nadie invoca no es una
  regla: una base real cargó `max_quentes: 5` en su `.kb.yml` durante tres meses mientras
  derivaba hacia **34 entradas calientes y un índice de 30 KB** — la configuración estuvo
  correcta todo el tiempo, faltaba que alguien la ejecutara. Es la mitad determinista, el
  mismo papel que el hook `SessionStart` cumple en Curador. Respeta `core.hooksPath`
  (hook versionado) y nunca sobrescribe un `pre-commit` existente sin antes copiarlo a
  `pre-commit.pre-intellecta`.

### Corregido

- **Un enlace hacia dentro de un submódulo git pasa a ser aviso, no error.** El linter
  comprobaba la existencia del destino en disco; cuando el destino vive en un submódulo,
  eso depende de en qué rama está detenido el submódulo, así que el mismo enlace pasa o
  falla sin que nada haya cambiado en la base. Caso real: tres documentos de la base de
  conocimiento de un proyecto apuntan a `frontend/e2e/README.md`, que existe en
  `feat/e2e-tests`; con el frontend en `fix/login`, el hook bloqueó
  un commit que no tenía nada que ver. Las rutas de submódulo ahora salen de
  `.gitmodules` (versionado, independiente del checkout), y un enlace que cae dentro de
  uno se convierte en **AVISO** nombrando el submódulo; un enlace realmente roto sigue
  siendo **ERROR**.

- **El título duplicado deja de inflar el índice.** Todo `README.md` sin `title` en el
  frontmatter se llama "readme"; en una base con muchas colecciones esto se convertía en
  un único aviso listando decenas de archivos, y el ruido crecía junto con la buena
  práctica de dar un `README.md` a cada carpeta.

## [0.8.0] — 2026-09-12

### Añadido

- **Tipo `medicao`** (`type: medicao`, exigido por `lint-kb.py`). Una afirmación sobre el
  mundo **fuera del repo** — un inventario enumerado de una API, un benchmark, un recorte
  de dataset, un grafo construido sobre un corpus. Está entre `raw/` y una entrada:
  inmutable una vez tomada, como `raw/`, pero **producida por ti**, así que lleva receta
  y envejece. Exige `medido_en` y `receita` (receta) (ERROR) y recomienda
  `estado_observado` (AVISO). No es una colección — vive donde vive el tema y se declara
  en el frontmatter.

  Deliberadamente **no** aplica a una afirmación sobre el código de este repo: ahí git ya
  sabe cuándo cambió el comportamiento, y un sello escrito a mano es un campo barato de
  desactualizar y caro de merecer. Metadato solo donde no existe una fuente automática.

- **Contrato de frontera para vocabulario de terceros** (`references/graphify.md`). Un
  grafo de **graphify** es insumo de Curador — un instrumento, nunca la fuente de verdad
  ni un camino de recuperación. El documento fija la tabla de traducción por
  `confidence` (`EXTRACTED` se vuelve candidato a hecho, `INFERRED` se vuelve pregunta en
  `questoes-abertas/`, `AMBIGUOUS` se descarta), une por el `id` de la entidad, y la regla
  dura: **un valor de upstream nunca escribe en un campo nuestro**. También registra por
  qué una relación tipada y una hiperarista **no** piden sintaxis nueva — la primera es un
  campo de frontmatter (como `derives_from`), la segunda es una entrada.
- **Ingesta del grafo como octava dimensión del dosier** (`intellecta-kb.py`). Cuando la
  base declara el bloque `graphify`, el dosier lee `graph.json` como **insumo** y traduce
  en la frontera: censo de entidades que la base cita siempre y nunca declaró (unidas por
  `id`), fuentes que el grafo vio y ya no existen, aristas `INFERRED` convertidas en
  pregunta, `AMBIGUOUS` contadas y descartadas. Ninguna lista se corta en silencio — el
  total siempre aparece junto a lo mostrado. Una base sin el bloque no gana ninguna línea
  nueva.
- **Triaje del censo: el número y el procedimiento.** El censo ahora ordena por
  **archivos distintos** que citan el nodo — el grado solo engaña, porque ser citado 5
  veces dentro del mismo archivo nunca se convirtió en tema de la base — y separa
  explícitamente a quien aparece en un solo archivo (una mención, no una entidad). El
  juicio correspondiente se vuelve procedimiento en `references/curador.md`: las tres
  preguntas antes de declarar, la página como cosecha y no redacción, lotes pequeños con
  re-medición, y la prohibición de generar stubs en masa.

- **Bloque `graphify` en `.kb.yml`** (`references/models.md`): `out` y `spec`. `spec`
  fija contra qué versión del extractor se escribió la tabla de frontera — sin eso, un
  cambio en el enum de upstream se vuelve pérdida silenciosa de datos, sin error.

### Corregido

- **`lint-kb.py` deja de esconder la colisión de vocabulario.** `AMBIGUOUS` de graphify
  (confianza de quien extrajo) caía en el mismo mensaje genérico que `ambiguo` del léxico
  (propiedad declarada del término). Los valores de confianza del extractor ahora tienen
  su propio error, diciendo qué son y remitiendo a traducir en la frontera.

## [0.7.0] — 2026-09-11

### Cambiado

- **Caliente pasa a ser función, no popularidad.** La dimensión de temperatura de
  `intellecta-kb.py` proponía "caliente" por conteo de enlaces entrantes, lo que asume
  que importancia = ser citado. En una base con **entradas-índice** — la página que
  existe para decir dónde vive cada cosa — la métrica se invierte: el índice es el punto
  de partida, así que casi nadie apunta hacia él, y es exactamente lo que más vale la
  pena cargar en cada sesión. Medido en una base de 68 entradas: `mesa-varias-vozes` (19
  enlaces entrantes), `discord-primeiro-livekit-depois` (16) y `spike-tts-cascata` (13)
  eran propuestas para promover — las tres son contenido; `adaptador-discord` (3),
  `mapa-de-ramos` (5) y `overview.md` (0) eran propuestas para enfriar — las tres son
  guías. Lo opuesto a lo correcto, con el número aparentemente a favor.
- **Campo nuevo `guia: true`** (alias `hub`): declara una entrada-índice. Ortogonal al
  `type` — `adaptador-discord` es a la vez `type: componente` y guía, y poner ambas cosas
  en el mismo campo obligaría a elegir una. Opcional como `lacuna` y `confidence`;
  `frontmatter-kb.py` **no** lo escribe en cada entrada. `overview.md` es guía implícita,
  por contrato de la skill.
- **Declaración, nunca inferencia.** Se descartó la heurística de razón salida÷entrada
  alta: es circular (usa el mismo conteo que produjo el defecto) y una entrada nueva y
  bien enlazada tiene exactamente la misma forma que un hub.
- **Sin clave de configuración.** Se consideró `criterio_quente: funcao | centralidade`
  en `.kb.yml`; descartado por duplicar la semántica de la skill en toda la
  documentación y en el linter, para una ganancia que la declaración ya da: una base de
  referencia pura no declara ninguna guía, y la dimensión simplemente deja de proponer
  promociones.
- **Centralidad rebajada a observación, en el eje correcto.** Grupo nuevo *Guías no
  declaradas* en el dosier, que busca por los enlaces de **salida**. [Kleinberg
  (HITS, 1999)](https://en.wikipedia.org/wiki/HITS_algorithm) separa los dos roles:
  *authority* es la página a la que muchos apuntan — contenido; *hub* es la que apunta a
  muchos — la lista de recursos que guía hasta las authorities. Buscar un hub por
  in-degree es preguntarles a las authorities si son hubs. La señal es apuntar a más
  gente de la que apunta hacia ti. Observación, no recomendación: puede ser un mapa que
  nadie ha marcado, o solo una entrada bien conectada.
- **`max_quentes` cambia de objetivo.** El error de desborde sigue como salvaguarda,
  pero el límite de 5 deja de ser arbitrario: una base tiene pocas puertas de entrada por
  naturaleza. El dosier ahora avisa cuando hay más guías declaradas que el límite — o la
  base tiene demasiadas ramas, o `guia: true` se convirtió en etiqueta de importancia.

### Añadido

- **Exención para la guía deliberadamente fría.** Una guía de rama dormida es una puerta
  de entrada legítima que hoy nadie atraviesa. Sin exención, el dosier proponía
  calentarla *en cada pasada, para siempre* — una recomendación que no se puede cerrar se
  vuelve ruido, y el ruido entrena a ignorar todo el dosier (la misma patología del bug
  original, con otra ropa). La exención es un `status` inactivo (`obsoleto`,
  `arquivado`, `superseded`), no un `temperatura: fria` escrito a mano:
  `frontmatter-kb.py` tiene `temperatura` en `FIELD_ORDER` y rellena `fria` en cada
  entrada, así que ese valor no distingue una decisión humana de un relleno automático.
- **Aviso en el linter: guía inactiva aún caliente.** El defecto simétrico — la rama se
  durmió y el costo por sesión se quedó.
- **Aviso en el linter: caliente sin `guia: true`.** El defecto real no es la cantidad de
  entradas calientes, es contenido cargado en cada sesión sin ser puerta de entrada de
  nada — y hasta ahora nada avisaba sobre esto.
- Las guías quedan **exentas del chequeo de huérfana**, como ya lo estaba el índice: un
  punto de partida que nadie cita se está comportando correctamente.

### Corregido

- **El caso especial `is_fixed_place` se vuelve criterio general.** Fusionaba dos cosas
  distintas: *vivir en la raíz por contrato* (solo `overview.md`) y *ser hub* (guías en
  general). Ahora son `is_root_by_contract` (exenta de mal ubicada) e `is_guia` (rige la
  temperatura) — la guía de un componente vive dentro de la carpeta del componente y
  sigue sujeta al chequeo de mal ubicada, como debe ser.

## [0.6.2] — 2026-09-11

### Corregido

- **Un ejemplo de sintaxis entre comillas invertidas se volvía enlace.** Con el wikilink
  empezando a contar (0.6.1), una entrada que *documenta* la sintaxis — escribiendo
  `` `[[destino]]` `` o `` `[texto](x.md)` `` como ejemplo, o mostrando un bloque
  delimitado — creaba una arista fantasma en el grafo y un aviso de "wikilink sin
  destino". Detectado por el propio linter nuevo, en la primera entrada real que
  explicaba la convención. Ahora `build-wiki.py`, `lint-kb.py` e `intellecta-kb.py`
  eliminan bloques delimitados (``` y ~~~) y fragmentos entre comillas invertidas
  **antes** de extraer enlaces. Aplica solo a la extracción de enlaces: el cuerpo
  renderizado en la wiki y el texto usado en TF-IDF quedan intactos.
- Test nuevo en el fixture del build: una entrada con solo ejemplos entre comillas
  invertidas y en bloque no produce ninguna arista, no genera backlink falso en el
  destino citado, y sigue contando como huérfana.

## [0.6.1] — 2026-09-11

### Corregido

- **El wikilink no contaba como enlace — en ningún lado.** Los cuatro scripts y la wiki
  solo veían `[texto](ruta.md)`; `[[destino]]` era invisible para el código, aunque
  `references/adoption.md` y `references/curador.md` ya mandaban usarlo *"para que se
  formen los backlinks"*. La documentación tenía razón y la implementación no. Peor: la
  resolución existente exigía **id exacto**, y en una base real se escribe
  `[[fim-de-turno]]`, no `[[questoes-abertas/fim-de-turno]]` — medido en una base de 67
  entradas, **51 destinos de wikilink, 0 resolvían**. Consecuencias que aparecían como si
  fueran defectos de la base:
  - **wiki**: cada `[[enlace]]` se renderizaba como texto muerto, y `cited_by`
    quedaba casi vacío (en la misma base, los backlinks saltaron de ~0 a 348);
  - **linter**: entradas bien enlazadas eran acusadas de `orfa`;
  - **Curador**: centralidad en cero — *toda* entrada caliente se volvía candidata a
    enfriar por "0 enlaces entrantes" — y pares ya enlazados se proponían de nuevo
    (de los 86 "enlaces sugeridos" de la misma base, 69 ya existían).

  Ahora hay un único índice de resolución compartido por los cuatro puntos, que acepta
  **id completo, ruta (con o sin `.md`) y slug final**, no distingue mayúsculas/minúsculas
  e ignora `|etiqueta` y `#ancla`. Un slug disputado por dos entradas **no resuelve** —
  un enlace equivocado es peor que ningún enlace.
- **El wikilink sin destino se volvió AVISO en el linter** (`wikilink sem destino [[x]]`),
  y la ambigüedad también (`wikilink ambiguo [[x]]`). Aviso y no error a propósito:
  `[[algo-que-todavia-voy-a-escribir]]` es un marcador legítimo, no un typo.
- **Curador dejó de proponer tonterías sobre `overview.md`**: vive en la raíz y es
  caliente por contrato de la skill, y nadie enlaza hacia la síntesis — así que aparecía
  eternamente como "mal ubicada" y "enfriar (0 enlaces entrantes)". Ahora se ignora en
  ambas dimensiones.
- **`ci.yml` era YAML inválido desde 0.6.0.** El smoke del eval usaba `printf` con saltos
  de línea reales, y las líneas de continuación se salían del bloque `run: |`,
  invalidando todo el archivo. Reemplazado por `\n` escapado.
- `mcp-kb.py` cargaba un `LINK_RE` que ninguna línea usaba — eliminado, para que no
  pareciera que ahí había lógica de enlaces.

### Añadido

- Tests para lo que se rompió: `tests/test-inline-md.js` cubre wikilink por slug, por id
  completo, por ruta con `.md`, y el slug ambiguo que no debe resolver;
  `tests/test-build-wiki.py` gana una entrada que enlaza por `[[slug]]` y un
  `[[fantasma]]` que debe descartarse sin romper nada; un paso nuevo de CI prueba que el
  linter cuenta el wikilink como enlace y avisa (sin fallar) en el destino muerto.

## [0.6.0] — 2026-09-11

### Añadido

- **`eval-kb.py` — arnés de enrutamiento.** `tokens-kb.py` mide el *costo* del
  index-first **asumiendo** que se encontró la entrada correcta (la "una entrada fría"
  de la cuenta es el destino informado). La afirmación que sostiene el método — ¿el
  índice lleva suficiente señal para *llegar* a ella? — nunca se probaba. Ahora sí:
  `--scaffold` crea `eval/questions.md` (preguntas + entrada-respuesta, escritas por la
  IA y versionadas), el ensamblado genera `eval/run.json` (respuesta + contabilidad) y
  `eval/picks.json` (**hoja de respuestas sin la clave** — el único archivo que la IA
  abre al enrutar), y `--score` reporta **acierto de enrutamiento × costo en tokens**.
  Mide enrutamiento, no calidad de respuesta: la autoevaluación de respuesta sería sesgo
  con forma de número. Cada error nombra una entrada que existe y no fue alcanzada —
  defecto del *índice*, que alimenta la siguiente pasada de Curador. Protocolo y reglas
  anti-filtración en `references/eval.md`; smoke en CI.
- `eval/` entró en las listas de exclusión de todos los scripts, para que la clave de
  respuestas no se vuelva entrada de la wiki ni aviso de huérfana en el linter.
- **`scripts/check-skill-size.py` + un paso en CI.** Falla si el cuerpo de `SKILL.md`
  pasa de 5k tokens (o su `description` de 1024 caracteres) y avisa desde el 85%. Existe
  porque el cuerpo cruzó el techo sin que nadie lo notara: cada sección nueva parecía
  barata por sí sola. La corrección que sugiere es mover a `references/`, no recortar.
- **Colecciones `entidades/` y `analises/`, y `overview.md`.** `entidades/`
  (`type: entidade`, campos `aliases`/`kind`) da un nodo por persona/equipo/servicio/
  herramienta que acumula hechos **fechados y con fuente** — distinto de un concepto
  (explica una idea) y de `lexico/` (decodifica una palabra). `analises/`
  (`type: analise`, campo `derives_from`) son entradas de **segundo orden**: no
  registran conocimiento nuevo, derivan una conclusión de entradas existentes — es donde
  la base compone en vez de solo acumular. `overview.md` en la raíz es la **síntesis**
  (`README.md` es el *mapa*): `frontmatter-kb.py` estampa `type: overview` +
  `temperatura: quente` automáticamente. Los presets `dev` y `docs` de `init-kb.py`
  ahora precrean ambas carpetas; plantillas nuevas en `references/models.md`.
- **Consultar se volvió una operación de escritura.** El paso 7 del flujo de consulta
  dejó de ser "sugiere la actualización" y pasó a ser un protocolo: una respuesta ya
  contenida en una entrada no escribe nada; una respuesta equivocada/vieja **corrige**
  la entrada; una síntesis entre entradas se vuelve `analises/`; un callejón sin salida
  se vuelve stub `lacuna: true` (+ una pregunta abierta); un hecho sobre alguien/algo
  nombrado entra en la página de `entidades/`. Tope de una entrada por consulta, y nada
  se escribe sin decirle al usuario qué se archivó y dónde.
- **Ingesta dialógica con propagación.** Nuevo subflujo para material que llega de
  afuera (documento, transcripción, paper), separado de la captura rápida: se
  estaciona intacto en `raw/`, **acuerda los takeaways con el usuario antes de
  escribir**, y cierra actualizando **todos los vecinos que la fuente toca** —
  conceptos que confirma/contradice, páginas de `entidades/` nombradas, enlaces en
  ambos extremos, stub de vacío. Una fuente que llega sin mover nada a su alrededor
  probablemente no se leyó bien.
- **Curador — contradicciones (7ª dimensión).** El dosier (`intellecta-kb.py`) ahora
  señala pares temáticamente cercanos que se contradicen, por tres señales léxicas:
  *valor divergente* (mismo término saliente con números/versiones disjuntos — fechas
  ignoradas), *polaridad opuesta* (un lado niega lo que el otro afirma sobre el mismo
  término) y *decisiones vivas en competencia* (dos decisiones sobre el mismo tema sin
  ninguna marcada `superseded`). Cada ítem imprime **los dos fragmentos en conflicto**,
  para que el juicio salga del texto y no del puntaje. Umbral en `--contra`
  (predeterminado 0.28). Documentado en `SKILL.md` (con el protocolo de resolución) y en
  los READMEs.
- **Léxico** — colección `lexico/` (`type: termo`) para decodificar términos/siglas/
  apodos. Campos: `aliases`, `vigencia` (`canonical | deprecated | errado | ambiguo`),
  `significado`, `correto_ref`. El build emite `data/lexico.json` (índice de
  decodificación) y una sección **Léxico** al inicio de `llms.txt` (el agente decodifica
  antes de responder); `vigencia`/`aliases` también entran en `rag-index.jsonl`. El
  linter valida `vigencia` y la resolución de `correto_ref` para `errado`/`deprecated`.
  `SKILL.md` documenta la colección y la regla de decodificación en el flujo de consulta.
- **Curador — ciclo de vida.** El dosier (`intellecta-kb.py`) gana la dimensión
  `ciclo_de_vida`: propone promover un `rascunho` (borrador) citado y robusto a
  `consolidado`, y resolver un `a validar` (por validar) viejo — propuesto, con el
  usuario en el ciclo, porque el status es un juicio, no una regex. El mapa semántico
  ahora muestra el `status` de cada entrada. `SKILL.md` documenta la 6ª dimensión y el
  paso de aplicar status en Curador.

### Cambiado

- **"LLM-wiki" pasa a ser categoría, no un nombre prestado.** El eslogan decía
  "Intellecta es el curador LLM-Wiki", lo que se leía como si el producto cuidara el
  estándar de otra persona. Ahora el sujeto es Intellecta ("construye y cura una
  LLM-wiki de tu proyecto"), la sección del método abre con los cinco principios, y el
  crédito al gist de Karpathy bajó a **Trabajo previo**, al final de la sección — junto
  a los otros antecedentes de la forma (Zettelkasten, docs-as-code, A-MEM/NeurIPS 2025,
  anterior al gist). El crédito sigue visible; lo que cambia es el registro: trabajo
  relacionado, no autoría.
- **`SKILL.md` dividido por divulgación progresiva.** El cuerpo pasó de ~8,8k a
  **~4,1k tokens** (recomendación del estándar Agent Skills: < 5k), manteniendo en su
  lugar el disparador, las convenciones y los dos flujos de uso constante — captura y
  consulta. El resto se volvió `references/` leído bajo demanda: `adoption.md`
  (crear/adoptar + formato de `.kb.yml`), `collections.md` (`lexico/`, `entidades/`,
  `analises/`, `overview.md`), `ingest.md` (material de afuera), `curador.md` (orden +
  contrato), `artifacts.md` (wiki/llms.txt/MCP) y `maintenance.md` (lint, frontmatter,
  Git). No se recortó ningún contenido — solo se movió, con un resumen corto y el
  puntero en el cuerpo. Un **mapa de referencias** nuevo al inicio de `SKILL.md` dice
  qué archivo abrir en qué situación.
- **Skill renombrada de `knowledge` a `intellecta`** (comando `/intellecta`). Alinea
  comando/repo/producto con la marca **Intellecta** (Zehrom). El auto-disparador sigue
  funcionando por la `description` (knowledge base, KB, wiki…); `SERVER_NAME` del MCP →
  `"intellecta"`; las junctions de Claude/Codex recreadas como `intellecta`. Los
  ejemplos de `.kb.yml` (nombre de la carpeta de la base del usuario) siguen libres. Las
  entradas antiguas del changelog conservan `/knowledge`.

### Corregido

- `ci.yml` probaba `docs/index.html`, pero el build escribía en `wiki/` desde el cambio
  de carpeta predeterminada — la CI estaba rota. Rutas corregidas.
- El pie de `llms.txt` y los docstrings todavía decían "skill knowledge"; ahora "skill
  intellecta", alineado con el renombrado.

## [0.5.1] — 2026-06-19

### Corregido
- **Tachado** `~~texto~~` ahora se renderiza como `<del>` en el `inlineMd` de la wiki
  (antes aparecía literal). Test agregado.
- **Fecha del pie de página** pasa a ser la fecha de **generación** del HTML, no la de
  la entrada más reciente: `compute_stats` emite `generated` (hoy) y la firma del pie de
  página usa `KB_STATS.generated` (con reserva a `updated` en índices antiguos). La
  estadística "Actualizada" del hero sigue reflejando la entrada más reciente.

## [0.5.0] — 2026-06-18

### Añadido
- **Curador** — la curaduría activa de Intellecta, en dos mitades. (1) *Orden*
  conversado (la antigua sección "Intellecta — semantic tidy-up", ahora rebautizada): el
  dosier de `intellecta-kb.py` + el protocolo de fusionar/mover/reenlazar con
  confirmación. (2) *Contrato de persistencia* — nuevo `assets/curador-kb.py`: garantiza
  que el conocimiento duradero caiga en la base en vez de solo en la memoria nativa.
- `curador-kb.py` (stdlib, dry-run por defecto, `--write`): anexa un bloque idempotente
  (entre marcadores `intellecta:curador`) al `CLAUDE.md` **y** al `AGENTS.md` del
  proyecto, y fusiona un hook `SessionStart` en `.claude/settings.json` que corre
  `--remind` al inicio de cada sesión (refuerzo determinista). Aditivo y seguro: no
  sobrescribe, no duplica, no rompe un `settings.json` inválido. Opciones: `--base`,
  `--lang`, `--no-hook`. `init-kb.py` sugiere el comando al final de la adopción.
- **Curador multi-base.** `curador-kb.py` descubre solo todas las `.kb.yml` del
  proyecto, lee el `role`/`papel` (personal/oficial) y la regla de `routing` de cada
  base, y escribe UN contrato listándolas con el enrutamiento (qué base usar por rol;
  promover personal → oficial al madurar). El hook/`--remind` las cubre a todas. Sin
  configuración nueva — lee las etiquetas que ya existen en los `.kb.yml`.

### Cambiado
- La sección de orden de `SKILL.md`/READMEs renombrada de "Intellecta — semantic
  tidy-up" a **"Curador"** (la marca Intellecta es el producto; Curador es la función de
  curaduría). `description` de la skill actualizada.
- **El idioma es la primera pregunta.** Al crear/adoptar una base, el protocolo ahora
  exige preguntar el idioma (`pt-BR` o `en-US`) antes de escribir nada (paso 0 de la
  configuración) — salvo cuando el `.kb.yml` ya define `language`/`idioma` o el usuario
  ya lo dijo. El valor fluye al `.kb.yml` y a los scripts vía `--lang`.

## [0.4.0] — 2026-06-18

### Cambiado
- **Rebranding a Intellecta.** El producto ahora se llama **Intellecta** — el curador
  LLM-Wiki — jubilando el nombre provisional anterior. Rebranding de *portada*, no de
  cañerías: títulos de ambos READMEs y de `SKILL.md`, el hero (`media/hero.svg`:
  wordmark, inicial del badge y alt), el badge de CI y el nombre del repo/carpeta de
  clonado (`knowledge-skill` → `intellecta`), además de `references/mcp.json`.
- **Capas de nombre explicitadas** (nota al inicio de `SKILL.md`): **Intellecta** =
  producto/marca; **LLM-Wiki** = método; `knowledge` = disparador funcional (la skill
  sigue invocándose con `/knowledge`); *base de conocimiento*/`.kb.yml`/wiki = el
  sustrato. El `name:` de la skill sigue siendo `knowledge` para preservar el
  descubrimiento por intención — Intellecta es la identidad, no un comando nuevo.
- "Intellecta" deja de designar solo el modo de orden semántico y pasa a ser el nombre
  del conjunto; el orden se convierte en el *movimiento firma* de Intellecta.
  `description`, scripts (`intellecta-kb.py`), comando y `.kb.yml` sin cambios.

## [0.3.0] — 2026-06-18

### Añadido
- **Intellecta** — modo de orden semántico conversado. Nuevo `assets/intellecta-kb.py`
  (solo lectura, stdlib puro): calcula similitud coseno TF-IDF entre las entradas y
  emite un dosier de candidatos en cinco grupos — casi-duplicados, entradas mal
  ubicadas, enlaces sugeridos, cambios de temperatura (por centralidad de enlaces
  entrantes) y deriva del índice. Salida en Markdown o `--json`; umbrales ajustables
  (`--dup/--link/--margin/--top`). Sigue la división de la skill: el script es el
  esqueleto léxico; la IA lee solo las entradas señaladas, descarta falsos positivos y
  confirma cada lote con el usuario antes de fusionar/mover/reenlazar.
- Sección "Intellecta" en `SKILL.md` (protocolo conversado: dosier → juzgar → conversar
  → aplicar con seguridad → cerrar el ciclo) y en ambos READMEs; disparador agregado a
  la `description` de la skill.
- **Mapa para barrido semántico** en el dosier (1 línea/entrada: ruta · título ·
  resumen, por colección) y paso "2b" del protocolo: la IA *es* el motor de embeddings.
  En vez de conectar Ollama/sentence-transformers, el index-first entrega el mapa
  compacto y la propia IA detecta duplicados/agrupaciones de vocabulario distinto que el
  TF-IDF no ve — cero dependencia nueva.

## [0.2.0] — 2026-06-18

### Añadido
- Tests para los scripts (`tests/`): arnés Node de `inlineMd` (negrita+código,
  wikilink, restauración de placeholder junto a dígitos) y smoke test de
  `build-wiki.py` (índice fuera de las entradas, `total`, backlinks, conteo de
  huérfanas). Ambos corren en CI.
- Procedencia de versión en `llms.txt` (línea de detalle) y en cada registro de
  `rag-index.jsonl` (campo `skill_version`), además del pie de página de la wiki.
- Este `CHANGELOG.md`.
- Wiki: tarjeta "Ahorro de tokens" en el hero (index-first vs. dump, con leyenda del
  costo por pregunta) y firma ZEHROM en el pie de las páginas.

### Corregido
- `build-wiki.py` dejó de contar el índice (`README.md` o el configurado en
  `.kb.yml`) como entrada — inflaba el `total` y aparecía como "Readme" en la
  barra lateral/grafo. Ahora alineado con `tokens-kb.py`, que ya lo excluía.
- `inlineMd` reescrito con placeholders de código: negrita/cursiva que contienen
  `código` vuelven a renderizarse, los asteriscos dentro de código ya no se vuelven
  énfasis, y ahora soporta wikilinks `[[id]]`/`[[id|etiqueta]]`.

## [0.1.0]

### Añadido
- Skill `knowledge`: base de conocimiento Markdown-first configurable por `.kb.yml`.
- `build-wiki.py`: wiki HTML estática y buscable (búsqueda, grafo, temas, modo
  oscuro), `llms.txt` y `rag-index.jsonl` derivados de los `.md`.
- `init-kb.py`: adopción de proyecto existente con presets (dev/personal/docs).
- `lint-kb.py`, `frontmatter-kb.py`, `tokens-kb.py`: linter, normalización de
  frontmatter y prueba del ahorro de tokens del index-first.
- `mcp-kb.py`: servidor MCP en stdlib puro que expone la base a cualquier cliente.
- Mermaid incluido para que la wiki funcione 100% offline (`file://`).
- CI (GitHub Actions): sintaxis, sincronía EN↔PT de los READMEs y smokes de build/MCP.
