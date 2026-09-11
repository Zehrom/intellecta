// ── Globals ───────────────────────────────────────────────────────────────────

const entries   = window.KNOWLEDGE_INDEX || [];
const kbStats   = window.KB_STATS || {};

const searchInput = document.getElementById("search");
const resultList  = document.getElementById("results");
const resultCount = document.getElementById("result-count");
const article     = document.getElementById("article");
const emptyEl     = document.getElementById("empty");
const filtersEl   = document.getElementById("filters");
const statsEl     = document.getElementById("stats");

let currentType = "todos";
let currentId   = (entries.find(e => e.favorite) || entries.find(e => e.temperatura === "quente") || entries[0])?.id || "";
let currentView = "list";

// ── Dark mode ─────────────────────────────────────────────────────────────────

const themeBtn = document.getElementById("theme-toggle");

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeBtn.textContent = theme === "dark" ? "◑" : "◐";
  localStorage.setItem("kb-theme", theme);
}

applyTheme(localStorage.getItem("kb-theme") || "light");

themeBtn.addEventListener("click", () => {
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  if (currentView === "graph") drawGraph();
  runMermaid();
});

// ── Mermaid ───────────────────────────────────────────────────────────────────

function mermaidTheme() {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "default";
}

function runMermaid() {
  if (typeof mermaid === "undefined") return;
  const nodes = article.querySelectorAll(".mermaid");
  if (!nodes.length) return;
  // Reset processed flag so mermaid re-renders on theme switch
  nodes.forEach(el => { el.removeAttribute("data-processed"); el.innerHTML = el.textContent; });
  mermaid.initialize({ startOnLoad: false, theme: mermaidTheme() });
  const ready = () => article.querySelectorAll(".mermaid").forEach(armMermaidZoom);
  const run = mermaid.run({ nodes });
  if (run && typeof run.then === "function") run.then(ready).catch(ready);
  else ready();
}

if (typeof mermaid !== "undefined") {
  mermaid.initialize({ startOnLoad: false, theme: mermaidTheme() });
}

// ── Zoom dos diagramas Mermaid (modal/lightbox) ─────────────────────────────────
// Em repouso o diagrama renderiza normal; clicar abre um visor grande com a mesma
// sensação do grafo: scroll = zoom para o cursor, arrastar = mover, duplo-clique = reset.

function armMermaidZoom(el) {
  const svg = el.querySelector("svg");
  if (!svg || el.dataset.zoomable) return;
  el.dataset.zoomable = "1";
  el.classList.add("mermaid-clickable");
  el.addEventListener("click", () => openMermaidModal(el.querySelector("svg")));
}

// Estado do modal
let mmModal = null;                       // { overlay, viewport, svg } construído sob demanda
const mmT   = { x: 0, y: 0, scale: 1 };   // transform corrente do visor
let mmDrag  = null;                        // { sx, sy, tx, ty }

function ensureMermaidModal() {
  if (mmModal) return mmModal;
  const overlay = document.createElement("div");
  overlay.className = "mm-modal";
  overlay.innerHTML =
    '<div class="mm-modal-backdrop"></div>' +
    '<div class="mm-modal-viewport"></div>' +
    '<button class="mm-modal-close" aria-label="Fechar">&times;</button>' +
    '<div class="mm-modal-hint">scroll = zoom · arraste = mover · duplo-clique = reset</div>';
  document.body.appendChild(overlay);
  const viewport = overlay.querySelector(".mm-modal-viewport");

  overlay.querySelector(".mm-modal-backdrop").addEventListener("click", closeMermaidModal);
  overlay.querySelector(".mm-modal-close").addEventListener("click", closeMermaidModal);

  viewport.addEventListener("wheel", e => {
    e.preventDefault();
    const r = viewport.getBoundingClientRect();
    const sx = e.clientX - r.left, sy = e.clientY - r.top;
    const factor   = e.deltaY < 0 ? 1.15 : 0.87;
    const newScale = Math.max(0.2, Math.min(8, mmT.scale * factor));
    mmT.x = sx - (sx - mmT.x) * (newScale / mmT.scale);
    mmT.y = sy - (sy - mmT.y) * (newScale / mmT.scale);
    mmT.scale = newScale;
    mmApplyModal();
  }, { passive: false });

  viewport.addEventListener("mousedown", e => {
    mmDrag = { sx: e.clientX, sy: e.clientY, tx: mmT.x, ty: mmT.y };
    viewport.classList.add("grabbing");
    e.preventDefault();
  });
  window.addEventListener("mousemove", e => {
    if (!mmDrag) return;
    mmT.x = mmDrag.tx + (e.clientX - mmDrag.sx);
    mmT.y = mmDrag.ty + (e.clientY - mmDrag.sy);
    mmApplyModal();
  });
  window.addEventListener("mouseup", () => {
    if (mmModal) mmModal.viewport.classList.remove("grabbing");
    mmDrag = null;
  });
  viewport.addEventListener("dblclick", fitMermaidModal);

  mmModal = { overlay, viewport };
  return mmModal;
}

function mmApplyModal() {
  if (!mmModal || !mmModal.svg) return;
  // Escala redimensionando o SVG (repaint vetorial = sempre nítido, mesmo ampliando
  // um diagrama pequeno) em vez de transform:scale (que rasteriza 1x e estica o bitmap).
  // O transform fica só com o translate (pan), que é leve e não borra.
  const svg = mmModal.svg;
  svg.style.width  = (mmModal.contentW * mmT.scale) + "px";
  svg.style.height = (mmModal.contentH * mmT.scale) + "px";
  svg.style.transform = `translate(${mmT.x}px, ${mmT.y}px)`;
}

// Escala inicial: cabe e centraliza no visor (resolve o "cagado" de diagramas pequenos/grandes).
function fitMermaidModal() {
  if (!mmModal || !mmModal.svg) return;
  const vp = mmModal.viewport.getBoundingClientRect();
  const cw = mmModal.contentW, ch = mmModal.contentH;
  const fit = Math.min((vp.width * 0.92) / cw, (vp.height * 0.92) / ch);
  mmT.scale = Math.max(0.2, Math.min(8, fit));
  mmT.x = (vp.width  - cw * mmT.scale) / 2;
  mmT.y = (vp.height - ch * mmT.scale) / 2;
  mmApplyModal();
}

function openMermaidModal(sourceSvg) {
  if (!sourceSvg) return;
  const m = ensureMermaidModal();
  const svg = sourceSvg.cloneNode(true);          // clona (mantém os estilos inline do mermaid)
  svg.removeAttribute("style");                   // tira o max-width que o mermaid injeta
  // Tamanho intrínseco do conteúdo a partir do viewBox (fallback: bbox aparente).
  const vb = (sourceSvg.getAttribute("viewBox") || "").split(/\s+/).map(Number);
  m.contentW = vb.length === 4 && vb[2] ? vb[2] : sourceSvg.getBoundingClientRect().width  || 800;
  m.contentH = vb.length === 4 && vb[3] ? vb[3] : sourceSvg.getBoundingClientRect().height || 600;
  m.viewport.innerHTML = "";
  m.viewport.appendChild(svg);
  m.svg = svg;
  m.overlay.classList.add("open");
  document.body.classList.add("mm-modal-lock");
  fitMermaidModal();
}

function closeMermaidModal() {
  if (!mmModal) return;
  mmModal.overlay.classList.remove("open");
  mmModal.viewport.innerHTML = "";
  mmModal.svg = null;
  document.body.classList.remove("mm-modal-lock");
}

// ── View tabs ─────────────────────────────────────────────────────────────────

document.querySelectorAll(".view-tab").forEach(btn => {
  btn.addEventListener("click", () => setView(btn.dataset.view));
});

function setView(view) {
  currentView = view;
  document.querySelectorAll(".view-tab").forEach(t => {
    t.classList.toggle("active", t.dataset.view === view);
    t.setAttribute("aria-selected", t.dataset.view === view);
  });

  const graphEl = document.getElementById("graph-view");
  if (view === "graph") {
    graphEl.classList.add("visible");
    article.style.display = "none";
    emptyEl.style.display = "none";
    initGraph();
  } else {
    graphEl.classList.remove("visible");
    if (graphAnimId) { cancelAnimationFrame(graphAnimId); graphAnimId = null; }
    article.style.display = "";
    emptyEl.style.display = "";
    renderResults();
  }
}

// ── Filtros dinâmicos ─────────────────────────────────────────────────────────

const types = ["todos", ...new Set(entries.map(e => e.type).filter(Boolean))];

filtersEl.innerHTML = types
  .map(t => `<button class="filter ${t === "todos" ? "active" : ""}" type="button" data-type="${t}">${t === "todos" ? "Todos" : t}</button>`)
  .join("");

filtersEl.querySelectorAll(".filter").forEach(btn => {
  btn.addEventListener("click", () => {
    filtersEl.querySelectorAll(".filter").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentType = btn.dataset.type;
    renderResults();
  });
});

// ── Stats no hero ─────────────────────────────────────────────────────────────

if (statsEl && kbStats.total) {
  const fmtK = n => (n >= 1000 ? `~${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k` : `${n}`);
  const cards = [
    ["Entradas",   kbStats.total],
    ["Colecoes",   kbStats.collections],
    ["Quentes",    kbStats.quentes ?? "—"],
    ["Atualizada", kbStats.updated || "—"],
  ];
  if (kbStats.saving_pct != null) {
    cards.push(["Economia de tokens", `${kbStats.saving_pct}% ↓`]);
  }
  statsEl.innerHTML = cards
    .map(([l, v]) => `<div class="stat"><span>${l}</span><strong>${v}</strong></div>`)
    .join("");

  // Legenda: custo por pergunta no fluxo index-first vs dump da base inteira.
  if (kbStats.saving_pct != null && kbStats.dump_tokens) {
    const note = document.createElement("p");
    note.className = "stats-note";
    note.title = `Estimativa via ${kbStats.tokenizer || "heuristica"} (pior caso: maior entrada fria).`;
    note.textContent =
      `Index-first: ${fmtK(kbStats.index_first_tokens)} tok/pergunta vs ` +
      `${fmtK(kbStats.dump_tokens)} no dump — ${kbStats.saving_pct}% menos.`;
    statsEl.insertAdjacentElement("afterend", note);
  }
}

// ── Assinatura no rodapé da página ─────────────────────────────────────────────

const signEl = document.getElementById("page-sign");
if (signEl) {
  const base = kbStats.skill_version ? `${kbStats.nome} v${kbStats.skill_version}` : kbStats.nome;
  const parts = ["ZEHROM", base, kbStats.generated || kbStats.updated].filter(Boolean);
  signEl.textContent = parts.join(" — ");
}

// ── Utilitários ───────────────────────────────────────────────────────────────

function normalize(s) {
  return String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}
function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function highlight(text, term) {
  if (!term.trim()) return text;
  const esc = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text.replace(new RegExp(`(${esc})`, "gi"), "<mark>$1</mark>");
}
// Resolve o alvo de um [[wikilink]] para um id de entrada.
// Aceita id completo (`colecao/slug`), caminho da fonte e slug final — nesta
// ordem. O slug final é a forma dominante: numa base real escreve-se
// `[[fim-de-turno]]`, não `[[questoes-abertas/fim-de-turno]]`. Exigir id exato
// fazia praticamente todo wikilink renderizar como texto morto.
// Slug disputado por duas entradas não resolve: link errado é pior que nenhum.
function resolveWikilink(target) {
  // Índice memoizado na própria função, chaveado pela identidade de `entries`.
  // Em produção `entries` é const, então o mapa é construído uma vez só. Quem
  // trocar o conteúdo do array no lugar precisa trocar o array (ou zerar
  // `resolveWikilink._for`) — mutação in-place não invalida o cache.
  if (resolveWikilink._for !== entries) {
    const index = new Map(), dupes = new Set();
    const put = (key, id) => {
      if (!key) return;
      key = String(key).toLowerCase();
      if (index.has(key) && index.get(key) !== id) dupes.add(key);
      else index.set(key, id);
    };
    for (const e of entries) {
      const src = String(e.source || "");
      put(e.id, e.id);
      put(src, e.id);
      put(src.replace(/\.md$/, ""), e.id);
      put(src.split("/").pop().replace(/\.md$/, ""), e.id);
    }
    for (const key of dupes) index.delete(key);
    resolveWikilink._for = entries;
    resolveWikilink._index = index;
  }
  const key = String(target || "").trim().toLowerCase().replace(/\.md$/, "");
  return resolveWikilink._index.get(key) || null;
}

// Formatação inline: **negrito**, *itálico*, _itálico_, `código`, [texto](url), [[wikilink]].
// Aplicar sobre texto já escapado/destacado. Links http viram âncora; relativos viram texto.
function inlineMd(s) {
  // 1) Protege spans de `código` com placeholders. Sem isto, dividir por crase
  //    deixava **negrito** que contém código em segmentos separados — os ** nunca
  //    casavam e apareciam literais. Com placeholder, negrito/itálico/wikilink
  //    atravessam o código sem quebrar; o conteúdo do código fica intocado.
  const codes = [], SOH = String.fromCharCode(1);  // sentinela improvável no texto
  s = s.replace(/`([^`]+)`/g, (_, c) => SOH + (codes.push(c) - 1) + SOH);

  // 2) Wikilinks [[id]] / [[id|rótulo]] -> link interno se a entrada existe; senão, texto.
  s = s.replace(/\[\[\s*([^\]|]+?)\s*(?:\|\s*([^\]]+?)\s*)?\]\]/g, (_, target, label) => {
    const text = label || target;
    const id = resolveWikilink(target);
    return id
      ? `<a class="wikilink" data-id="${id}" role="link" tabindex="0">${text}</a>`
      : text;
  });

  // 3) Negrito / itálico / links markdown (código já protegido).
  s = s
    .replace(/~~([^~]+)~~/g, "<del>$1</del>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/__([^_]+)__/g, "<strong>$1</strong>")
    .replace(/\*([^*\n]+)\*/g, "<em>$1</em>")
    .replace(/\b_([^_\n]+)_\b/g, "<em>$1</em>")
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\[([^\]]+)\]\((?!https?:)[^)]*\)/g, "$1");

  // 4) Restaura os spans de código.
  return s.replace(new RegExp(SOH + "([0-9]+)" + SOH, "g"), (_, i) => "<code>" + codes[+i] + "</code>");
}
function fmt(raw, term) { return inlineMd(highlight(escapeHtml(raw), term)); }
function entryText(e) {
  // searchText (achatado no build) ja inclui titulo, sintese, corpo e tags.
  return normalize([e.type, e.collection, e.searchText || e.title].join(" "));
}

// ── Filtro e ordenação ────────────────────────────────────────────────────────

function filtered() {
  const term = normalize(searchInput.value.trim());
  return entries
    .filter(e => {
      const typeOk   = currentType === "todos" || e.type === currentType;
      const searchOk = !term || entryText(e).includes(term);
      return typeOk && searchOk;
    })
    .sort((a, b) => {
      if (a.temperatura === "quente" && b.temperatura !== "quente") return -1;
      if (b.temperatura === "quente" && a.temperatura !== "quente") return 1;
      return 0;
    });
}

// ── Explorer tree (dois níveis: module → collection) ─────────────────────────

function entryButton(e, term) {
  const hotDot = e.temperatura === "quente" ? '<span class="hot-dot" title="Entrada quente"></span>' : "";
  const gapDot = e.gap ? '<span class="gap-dot" title="Lacuna — a investigar"></span>' : "";
  return `<button class="result ${e.id === currentId ? "active" : ""}" type="button" data-id="${e.id}">
    <strong>${highlight(escapeHtml(e.title), term)}${hotDot}${gapDot}</strong>
    <span>${escapeHtml(e.updated || "")}</span>
  </button>`;
}

function treeGroup(label, items, term, indent, modulePrefix) {
  const hasActive = items.some(e => e.id === currentId);
  const key       = "kb-tree-" + (modulePrefix ? normalize(modulePrefix) + "-" : "") + normalize(label);
  const isOpen    = hasActive || localStorage.getItem(key) !== "closed";
  const cls       = indent ? "tree-group tree-group--nested" : "tree-group";
  return `<details class="${cls}" ${isOpen ? "open" : ""} data-col-key="${key}">
    <summary class="tree-summary">
      <span class="tree-chevron" aria-hidden="true"></span>
      <span class="tree-label">${escapeHtml(label)}</span>
      <span class="tree-count">${items.length}</span>
    </summary>
    <div class="tree-items">${items.map(e => entryButton(e, term)).join("")}</div>
  </details>`;
}

function renderResults() {
  if (currentView === "graph") return;

  const matches = filtered();
  resultCount.textContent = `${matches.length} entrada${matches.length !== 1 ? "s" : ""}`;

  if (!matches.find(e => e.id === currentId) && matches[0]) currentId = matches[0].id;

  const showEmpty = matches.length === 0;
  emptyEl.classList.toggle("visible", showEmpty);
  article.classList.toggle("active", !showEmpty);

  const term = searchInput.value.trim();

  // Agrupa: module → collection → entries
  const modMap   = {};
  const modOrder = [];
  matches.forEach(e => {
    const mod = e.module || "";
    const col = e.collection || "Raiz";
    if (!modMap[mod]) { modMap[mod] = {}; modOrder.push(mod); }
    if (!modMap[mod][col]) modMap[mod][col] = [];
    modMap[mod][col].push(e);
  });

  resultList.innerHTML = modOrder.map(mod => {
    const colMap  = modMap[mod];
    const colKeys = Object.keys(colMap);

    // Flat: sem módulo (root) ou módulo com uma única collection de mesmo nome
    const isFlat = mod === "" || (colKeys.length === 1 && colKeys[0] === mod);

    if (isFlat) {
      return colKeys.map(col => treeGroup(col, colMap[col], term, false, "")).join("");
    }

    // Nested: módulo com múltiplas collections ou collection diferente do módulo
    const hasActive = Object.values(colMap).flat().some(e => e.id === currentId);
    const modKey    = "kb-tree-mod-" + normalize(mod);
    const isOpen    = hasActive || localStorage.getItem(modKey) !== "closed";
    const inner     = colKeys.map(col => treeGroup(col, colMap[col], term, true, mod)).join("");

    return `<details class="tree-module" ${isOpen ? "open" : ""} data-mod-key="${modKey}">
      <summary class="tree-module-summary">
        <span class="tree-chevron" aria-hidden="true"></span>
        <span class="tree-label">${escapeHtml(mod)}</span>
        <span class="tree-count">${Object.values(colMap).flat().length}</span>
      </summary>
      <div class="tree-module-inner">${inner}</div>
    </details>`;
  }).join("");

  // Persiste estado
  resultList.querySelectorAll(".tree-group[data-col-key]").forEach(det => {
    det.addEventListener("toggle", () => localStorage.setItem(det.dataset.colKey, det.open ? "open" : "closed"));
  });
  resultList.querySelectorAll(".tree-module[data-mod-key]").forEach(det => {
    det.addEventListener("toggle", () => localStorage.setItem(det.dataset.modKey, det.open ? "open" : "closed"));
  });

  resultList.querySelectorAll(".result").forEach(btn => {
    btn.addEventListener("click", () => { currentId = btn.dataset.id; renderResults(); renderArticle(); });
  });

  renderArticle();
}

// ── Artigo ────────────────────────────────────────────────────────────────────

function tagClass(e) {
  const s = (e.status || "").toLowerCase();
  if (s.includes("aprovado") || s.includes("confirmado")) return "good";
  if (s.includes("validar") || s.includes("obsoleto"))   return "warn";
  return "info";
}

// Carregamento sob demanda do corpo (sharding). Chunk e .js (nao fetch) -> file:// ok.
const __bodyCache = (window.__KB_BODY = window.__KB_BODY || {});
function bodySlug(id) { return String(id).replace(/[^A-Za-z0-9._-]/g, "_"); }
function loadBody(id) {
  if (__bodyCache[id]) return Promise.resolve(__bodyCache[id]);
  return new Promise(resolve => {
    const s = document.createElement("script");
    s.src = `data/entries/${bodySlug(id)}.js`;
    s.onload  = () => resolve(__bodyCache[id] || []);
    s.onerror = () => resolve([]);
    document.head.appendChild(s);
  });
}

async function renderArticle() {
  const entry = entries.find(e => e.id === currentId);
  if (!entry) return;
  if (!entry.blocks) {
    article.innerHTML = `<div style="padding:24px;color:var(--muted)">Carregando…</div>`;
    const body = await loadBody(entry.id);
    if (entry.id !== currentId) return;  // currentId mudou durante o load
    entry.blocks = body;
  }
  const term = searchInput.value.trim();

  const hotBadge  = entry.temperatura === "quente" ? `<span class="tag hot">Quente</span>` : "";
  const statusTag = entry.status ? `<span class="tag ${tagClass(entry)}">${escapeHtml(entry.status)}</span>` : "";
  const lowConf   = ["baixa", "low"].includes((entry.confidence || "").toLowerCase());
  const confBadge = lowConf ? `<span class="tag warn" title="Confiança baixa">⚠ confiança baixa</span>` : "";
  const gapBadge  = entry.gap ? `<span class="tag warn" title="Lacuna — a investigar">lacuna</span>` : "";
  const ownerTag  = entry.owner  ? `<span class="tag">${escapeHtml(entry.owner)}</span>`  : "";
  const entryTags = (entry.tags || []).map(t => `<span class="tag">${escapeHtml(t)}</span>`).join("");

  const blocks = (entry.blocks || []).map(b => renderBlock(b, term)).join("");

  const citedByEntries = (entry.cited_by || []).map(id => entries.find(e => e.id === id)).filter(Boolean);
  const citedByBlock   = citedByEntries.length
    ? `<section class="block cited-by"><h3>Citado por</h3><div class="cited-list">
        ${citedByEntries.map(e => `<button class="cited-link" data-id="${e.id}">${escapeHtml(e.title)}</button>`).join("")}
       </div></section>` : "";

  article.innerHTML = `
    <div class="article-head">
      <div>
        <h2>${highlight(escapeHtml(entry.title), term)}</h2>
        <div class="meta">
          <span class="tag info">${escapeHtml(entry.type || "")}</span>
          ${hotBadge}${statusTag}${confBadge}${gapBadge}
          ${entry.updated ? `<span class="tag">Atualizado em ${escapeHtml(entry.updated)}</span>` : ""}
          ${ownerTag}
        </div>
        ${entryTags ? `<div class="entry-tags">${entryTags}</div>` : ""}
      </div>
      <div class="source-path">${escapeHtml(entry.source || "")}</div>
    </div>
    <div class="section-grid">${blocks}${citedByBlock}</div>`;

  article.querySelectorAll(".cited-link").forEach(btn => {
    btn.addEventListener("click", () => { currentId = btn.dataset.id; renderResults(); renderArticle(); });
  });

  // Wikilinks [[...]] no corpo -> navega para a entrada (mesmo padrão dos cited-link).
  article.querySelectorAll(".wikilink").forEach(link => {
    const go = () => { currentId = link.dataset.id; renderResults(); renderArticle(); window.scrollTo(0, 0); };
    link.addEventListener("click", go);
    link.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
  });

  runMermaid();
}

// ── Blocos e Markdown ─────────────────────────────────────────────────────────

function renderBlock(block, term) {
  const h = block.title ? `<h3>${fmt(block.title, term)}</h3>` : "";
  if (block.table) {
    const hdrs = block.table.headers.map(h => `<th>${fmt(h, term)}</th>`).join("");
    const rows = block.table.rows.map(r => `<tr>${r.map(c => `<td>${fmt(c, term)}</td>`).join("")}</tr>`).join("");
    return `<section class="block">${h}<div class="table-wrap"><table><thead><tr>${hdrs}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
  }
  return `<section class="block">${h}${renderMarkdown(block.text || "", term)}</section>`;
}

function renderMarkdown(md, term) {
  const lines = md.split(/\r?\n/);
  const out   = [];
  let list = "", inTable = false, inFence = false, fenceLang = "", fenceLines = [], inQuote = false;

  function close() {
    if (list)    out.push(`</${list}>`);
    if (inTable) out.push("</tbody></table>");
    if (inQuote) out.push("</blockquote>");
    list = ""; inTable = false; inQuote = false;
  }

  lines.forEach((line, i) => {
    const t    = line.trim();
    const next = (lines[i + 1] || "").trim();

    // Fenced code blocks
    if (!inFence && t.startsWith("```")) {
      close();
      inFence = true; fenceLang = t.slice(3).trim().toLowerCase(); fenceLines = [];
      return;
    }
    if (inFence) {
      if (t === "```") {
        const content = fenceLines.join("\n");
        if (fenceLang === "mermaid") {
          out.push(`<div class="mermaid">${escapeHtml(content)}</div>`);
        } else {
          const lang = fenceLang ? ` class="language-${escapeHtml(fenceLang)}"` : "";
          out.push(`<pre><code${lang}>${escapeHtml(content)}</code></pre>`);
        }
        inFence = false; fenceLang = ""; fenceLines = [];
      } else {
        fenceLines.push(line);
      }
      return;
    }

    if (!t) { close(); return; }

    // Régua horizontal: --- *** ___ (sozinhos na linha)
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(t)) { close(); out.push("<hr>"); return; }

    // Blockquote: > texto (linhas consecutivas agrupadas)
    const bq = t.match(/^>\s?(.*)/);
    if (bq) {
      if (!inQuote) { close(); out.push("<blockquote>"); inQuote = true; }
      if (bq[1].trim()) out.push(`<p>${fmt(bq[1], term)}</p>`);
      return;
    }

    if (/^\|.*\|$/.test(t)) {
      if (/^\|(?:\s*:?-+:?\s*\|)+$/.test(t)) return;
      const cells = t.slice(1, -1).split("|").map(c => fmt(c.trim(), term));
      if (!inTable) {
        close();
        const isH = /^\|(?:\s*:?-+:?\s*\|)+$/.test(next);
        out.push(`<table><${isH ? "thead" : "tbody"}><tr>`);
        out.push(cells.map(c => `<${isH ? "th" : "td"}>${c}</${isH ? "th" : "td"}>`).join(""));
        out.push(`</tr></${isH ? "thead" : "tbody"}>${isH ? "<tbody>" : ""}`);
        inTable = true;
      } else {
        out.push(`<tr>${cells.map(c => `<td>${c}</td>`).join("")}</tr>`);
      }
      return;
    }

    if (t.startsWith("### ")) { close(); out.push(`<h3>${fmt(t.slice(4), term)}</h3>`); return; }
    if (t.startsWith("## "))  { close(); out.push(`<h2>${fmt(t.slice(3), term)}</h2>`); return; }
    if (t.startsWith("# "))   { close(); out.push(`<h1>${fmt(t.slice(2), term)}</h1>`); return; }

    const ol = t.match(/^\d+\.\s+(.+)/), ul = t.match(/^[-*]\s+(.+)/);
    if (ol || ul) {
      const dt = ol ? "ol" : "ul";
      if (list !== dt) { close(); out.push(`<${dt}>`); list = dt; }
      out.push(`<li>${fmt((ol || ul)[1], term)}</li>`);
      return;
    }
    close();
    out.push(`<p>${fmt(t, term)}</p>`);
  });

  close();
  return out.join("");
}

// ── Grafo force-directed (vanilla, sem dependências externas) ─────────────────

const TYPE_COLORS = {
  conceito:     "#16745b",
  decisao:      "#275c9d",
  procedimento: "#7c3aed",
  insight:      "#d97706",
  fonte:        "#6b7280",
  pergunta:     "#dc2626",
  entrada:      "#627069",
};

let graphNodes     = [];
let graphEdges     = [];
let graphAnimId    = null;
let dragging       = null;
let hoveredNode    = null;
let settled        = 0;
let graphTransform = { x: 0, y: 0, scale: 1 };
let isPanning      = false;
let panStart       = { x: 0, y: 0, tx: 0, ty: 0 };
let pointerDown    = { x: 0, y: 0 };

function initGraph() {
  const canvas    = document.getElementById("graph-canvas");
  const container = document.getElementById("graph-view");
  canvas.width    = container.clientWidth  || 800;
  canvas.height   = Math.max(480, window.innerHeight - 280);

  const cx = canvas.width / 2, cy = canvas.height / 2;

  graphNodes = entries.map(e => ({
    id:         e.id,
    title:      e.title,
    type:       (e.type || "").toLowerCase(),
    temperatura: e.temperatura,
    x:  (Math.random() - 0.5) * 280,
    y:  (Math.random() - 0.5) * 280,
    vx: 0, vy: 0,
    r:  e.temperatura === "quente" ? 11 : 8,
  }));

  graphEdges = [];
  entries.forEach(e => {
    const si = graphNodes.findIndex(n => n.id === e.id);
    (e.links_to || []).forEach(tid => {
      const ti = graphNodes.findIndex(n => n.id === tid);
      if (si >= 0 && ti >= 0) graphEdges.push({ s: si, t: ti });
    });
  });

  settled = 0;
  renderGraphLegend();

  graphTransform = { x: canvas.width / 2, y: canvas.height / 2, scale: 1 };

  canvas.onmousemove  = onGraphMove;
  canvas.onmousedown  = onGraphDown;
  canvas.onmouseup    = onGraphUp;
  canvas.onclick      = onGraphClick;
  canvas.ondblclick   = onGraphDblClick;
  canvas.onwheel      = onGraphWheel;
  canvas.style.cursor = "default";

  if (graphAnimId) cancelAnimationFrame(graphAnimId);

  function loop() {
    if (settled < 300) { tick(); settled++; }
    else if (settled < 600 && settled % 3 === 0) { tick(); settled++; }
    else settled++;
    drawGraph();
    graphAnimId = requestAnimationFrame(loop);
  }
  loop();
}

function tick() {
  for (let i = 0; i < graphNodes.length; i++) {
    for (let j = i + 1; j < graphNodes.length; j++) {
      const a = graphNodes[i], b = graphNodes[j];
      const dx = b.x - a.x, dy = b.y - a.y;
      const d2 = dx * dx + dy * dy || 0.1;
      const d  = Math.sqrt(d2);
      const f  = 1800 / d2;
      a.vx -= (dx / d) * f; a.vy -= (dy / d) * f;
      b.vx += (dx / d) * f; b.vy += (dy / d) * f;
    }
  }

  graphEdges.forEach(({ s, t }) => {
    const a = graphNodes[s], b = graphNodes[t];
    const dx = b.x - a.x, dy = b.y - a.y;
    const d  = Math.sqrt(dx * dx + dy * dy) || 1;
    const f  = (d - 110) * 0.04;
    a.vx += (dx / d) * f; a.vy += (dy / d) * f;
    b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
  });

  graphNodes.forEach(n => {
    if (n === dragging) return;
    n.vx += -n.x * 0.015;  // gravidade em direção a (0,0)
    n.vy += -n.y * 0.015;
    n.vx *= 0.82; n.vy *= 0.82;
    n.x  += n.vx; n.y  += n.vy;
  });
}

function drawGraph() {
  const canvas = document.getElementById("graph-canvas");
  if (!canvas) return;
  const ctx  = canvas.getContext("2d");
  const dark = document.documentElement.dataset.theme === "dark";

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  ctx.save();
  ctx.translate(graphTransform.x, graphTransform.y);
  ctx.scale(graphTransform.scale, graphTransform.scale);

  // Calcula vizinhos do nó em hover para o efeito de dimming
  let relatedNodes = null, relatedEdges = null;
  if (hoveredNode) {
    const hi = graphNodes.indexOf(hoveredNode);
    relatedEdges = new Set();
    relatedNodes = new Set([hi]);
    graphEdges.forEach((e, i) => {
      if (e.s === hi || e.t === hi) { relatedEdges.add(i); relatedNodes.add(e.s); relatedNodes.add(e.t); }
    });
  }

  // Arestas
  graphEdges.forEach(({ s, t }, i) => {
    const dim = relatedEdges && !relatedEdges.has(i);
    ctx.globalAlpha = dim ? 0.12 : 1;
    const a = graphNodes[s], b = graphNodes[t];
    const dx = b.x - a.x, dy = b.y - a.y;
    const d  = Math.sqrt(dx * dx + dy * dy) || 1;
    const ex = b.x - (dx / d) * (b.r + 3);
    const ey = b.y - (dy / d) * (b.r + 3);

    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(ex, ey);
    ctx.strokeStyle = dark ? "rgba(255,255,255,0.12)" : "rgba(22,32,28,0.1)";
    ctx.lineWidth   = 1.5;
    ctx.stroke();

    const ang = Math.atan2(dy, dx);
    ctx.beginPath();
    ctx.moveTo(ex, ey);
    ctx.lineTo(ex - 9 * Math.cos(ang - 0.4), ey - 9 * Math.sin(ang - 0.4));
    ctx.lineTo(ex - 9 * Math.cos(ang + 0.4), ey - 9 * Math.sin(ang + 0.4));
    ctx.closePath();
    ctx.fillStyle = dark ? "rgba(255,255,255,0.18)" : "rgba(22,32,28,0.13)";
    ctx.fill();
  });
  ctx.globalAlpha = 1;

  // Nós
  graphNodes.forEach((n, i) => {
    const isActive  = n.id === currentId;
    const isHovered = n === hoveredNode;
    const dim       = relatedNodes && !relatedNodes.has(i);
    const color     = TYPE_COLORS[n.type] || "#627069";
    ctx.globalAlpha = dim ? 0.2 : 1;

    if (n.temperatura === "quente") {
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 5, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(224,92,42,0.2)"; ctx.fill();
    }

    ctx.beginPath(); ctx.arc(n.x, n.y, n.r + (isActive || isHovered ? 2 : 0), 0, Math.PI * 2);
    ctx.fillStyle = isActive ? "#16745b" : color;
    ctx.fill();

    if (isActive || isHovered) {
      ctx.strokeStyle = dark ? "#e8f0ec" : "#16201c";
      ctx.lineWidth = 2; ctx.stroke();
    }

    // Label truncado sempre visível (exceto o nó em hover — nome completo sai na segunda passagem)
    if (!dim && !isHovered) {
      const shortLabel = n.title.length > 22 ? n.title.slice(0, 20) + "…" : n.title;
      ctx.font = `${isActive ? "bold " : ""}11px Inter, sans-serif`;
      ctx.textAlign = "center";
      ctx.fillStyle = dark ? "#e8f0ec" : "#16201c";
      ctx.fillText(shortLabel, n.x, n.y - n.r - 8);
    }
  });
  ctx.globalAlpha = 1;

  // Hover: nome completo por cima de tudo, sem fundo
  if (hoveredNode) {
    const n = hoveredNode;
    ctx.font = "bold 12px Inter, sans-serif";
    ctx.textAlign = "center";
    ctx.fillStyle = dark ? "#e8f0ec" : "#16201c";
    ctx.fillText(n.title, n.x, n.y - n.r - 10);
  }

  ctx.restore();

  // Indicador de zoom (fora do transform — em screen space)
  if (Math.abs(graphTransform.scale - 1) > 0.05) {
    const pct = Math.round(graphTransform.scale * 100) + "%";
    ctx.font = "11px Inter, sans-serif";
    ctx.textAlign = "right";
    ctx.fillStyle = dark ? "rgba(255,255,255,0.35)" : "rgba(22,32,28,0.3)";
    ctx.fillText(pct, canvas.width - 14, canvas.height - 14);
  }
}

function renderGraphLegend() {
  const seen = [...new Set(entries.map(e => (e.type || "").toLowerCase()))];
  document.getElementById("graph-legend").innerHTML = seen
    .map(t => `<span class="legend-item"><span class="legend-dot" style="background:${TYPE_COLORS[t] || "#627069"}"></span>${escapeHtml(t)}</span>`)
    .join("");
}

function screenPos(e) {
  const rect = e.target.getBoundingClientRect();
  return { sx: e.clientX - rect.left, sy: e.clientY - rect.top };
}
function toWorld(sx, sy) {
  return {
    x: (sx - graphTransform.x) / graphTransform.scale,
    y: (sy - graphTransform.y) / graphTransform.scale,
  };
}
function nodeAt(sx, sy) {
  const { x, y } = toWorld(sx, sy);
  return graphNodes.find(n => (n.x - x) ** 2 + (n.y - y) ** 2 <= ((n.r + 5) / graphTransform.scale) ** 2);
}
function onGraphWheel(e) {
  e.preventDefault();
  const { sx, sy } = screenPos(e);
  const factor = e.deltaY < 0 ? 1.15 : 0.87;
  const newScale = Math.max(0.15, Math.min(6, graphTransform.scale * factor));
  graphTransform.x = sx - (sx - graphTransform.x) * (newScale / graphTransform.scale);
  graphTransform.y = sy - (sy - graphTransform.y) * (newScale / graphTransform.scale);
  graphTransform.scale = newScale;
}
function onGraphMove(e) {
  const { sx, sy } = screenPos(e);
  if (isPanning) {
    graphTransform.x = panStart.tx + (sx - panStart.x);
    graphTransform.y = panStart.ty + (sy - panStart.y);
    e.target.style.cursor = "grabbing";
    return;
  }
  if (dragging) {
    const w = toWorld(sx, sy);
    dragging.x = w.x; dragging.y = w.y; dragging.vx = 0; dragging.vy = 0;
  }
  hoveredNode = nodeAt(sx, sy);
  e.target.style.cursor = hoveredNode ? "pointer" : dragging ? "grabbing" : "default";
}
function onGraphDown(e) {
  const { sx, sy } = screenPos(e);
  pointerDown = { x: sx, y: sy };
  const node = nodeAt(sx, sy);
  if (node) { dragging = node; }
  else { isPanning = true; panStart = { x: sx, y: sy, tx: graphTransform.x, ty: graphTransform.y }; }
}
function onGraphUp(e) {
  dragging = null; isPanning = false;
  e.target.style.cursor = "default";
}
function onGraphClick(e) {
  const { sx, sy } = screenPos(e);
  const moved = Math.abs(sx - pointerDown.x) + Math.abs(sy - pointerDown.y);
  if (moved > 5) return;  // foi drag, não clique
  const node = nodeAt(sx, sy);
  if (node) { currentId = node.id; setView("list"); }
}
function onGraphDblClick(e) {
  graphTransform = { x: 0, y: 0, scale: 1 };
}

// ── Eventos globais ───────────────────────────────────────────────────────────

searchInput.addEventListener("input", renderResults);

document.addEventListener("keydown", e => {
  if (e.key === "/" && document.activeElement !== searchInput) { e.preventDefault(); searchInput.focus(); }
  if (e.key === "Escape") {
    if (mmModal && mmModal.overlay.classList.contains("open")) { closeMermaidModal(); return; }
    searchInput.blur();
  }
});

window.addEventListener("resize", () => {
  if (currentView === "graph" && graphAnimId) { cancelAnimationFrame(graphAnimId); graphAnimId = null; initGraph(); }
});

renderResults();
