const entries = window.KNOWLEDGE_INDEX || [];
const stats = window.KB_STATS || {};

const searchInput = document.getElementById("search");
const resultList = document.getElementById("results");
const resultCount = document.getElementById("result-count");
const article = document.getElementById("article");
const empty = document.getElementById("empty");
const filtersEl = document.getElementById("filters");
const statsEl = document.getElementById("stats");

let currentType = "todos";
let currentId = (entries.find((e) => e.favorite) || entries.find((e) => e.temperatura === "quente") || entries[0])?.id || "";

// ── Filtros dinâmicos ────────────────────────────────────────────────────────

const types = ["todos", ...new Set(entries.map((e) => e.type).filter(Boolean))];

filtersEl.innerHTML = types
  .map(
    (t) =>
      `<button class="filter ${t === "todos" ? "active" : ""}" type="button" data-type="${t}">${t === "todos" ? "Todos" : t}</button>`
  )
  .join("");

filtersEl.querySelectorAll(".filter").forEach((btn) => {
  btn.addEventListener("click", () => {
    filtersEl.querySelectorAll(".filter").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentType = btn.dataset.type;
    renderResults();
  });
});

// ── Stats no hero ────────────────────────────────────────────────────────────

if (statsEl && stats.total) {
  statsEl.innerHTML = [
    ["Entradas", stats.total],
    ["Colecoes", stats.collections],
    ["Quentes", stats.quentes ?? "—"],
    ["Atualizada", stats.updated || "—"],
  ]
    .map(([label, val]) => `<div class="stat"><span>${label}</span><strong>${val}</strong></div>`)
    .join("");
}

// ── Utilitários ──────────────────────────────────────────────────────────────

function normalize(str) {
  return String(str)
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function highlight(text, term) {
  if (!term.trim()) return text;
  const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text.replace(new RegExp(`(${escaped})`, "gi"), "<mark>$1</mark>");
}

function entryText(entry) {
  const blockText = (entry.blocks || [])
    .map((b) => {
      const tableText = b.table
        ? [...b.table.headers, ...b.table.rows.flat()].join(" ")
        : "";
      return [b.title, b.text, tableText].filter(Boolean).join(" ");
    })
    .join(" ");
  return normalize(
    [entry.title, entry.type, entry.collection, entry.summary, blockText, ...(entry.tags || [])].join(" ")
  );
}

// ── Filtro e ordenação ───────────────────────────────────────────────────────

function filtered() {
  const term = normalize(searchInput.value.trim());
  return entries
    .filter((e) => {
      const typeOk = currentType === "todos" || e.type === currentType;
      const searchOk = !term || entryText(e).includes(term);
      return typeOk && searchOk;
    })
    .sort((a, b) => {
      // Entradas quentes sobem ao topo
      if (a.temperatura === "quente" && b.temperatura !== "quente") return -1;
      if (b.temperatura === "quente" && a.temperatura !== "quente") return 1;
      return 0;
    });
}

// ── Lista de resultados ──────────────────────────────────────────────────────

function renderResults() {
  const matches = filtered();
  resultCount.textContent = `${matches.length} entrada${matches.length !== 1 ? "s" : ""}`;
  empty.classList.toggle("visible", matches.length === 0);
  article.classList.toggle("active", matches.length > 0);

  if (!matches.find((e) => e.id === currentId) && matches[0]) {
    currentId = matches[0].id;
  }

  const term = searchInput.value.trim();
  resultList.innerHTML = matches
    .map((e) => {
      const hotDot = e.temperatura === "quente" ? '<span class="hot-dot" title="Entrada quente"></span>' : "";
      return `<button class="result ${e.id === currentId ? "active" : ""}" type="button" data-id="${e.id}">
        <strong>${highlight(escapeHtml(e.title), term)}${hotDot}</strong>
        <span>${escapeHtml(e.type || "")} · ${escapeHtml(e.updated || "")}</span>
      </button>`;
    })
    .join("");

  resultList.querySelectorAll(".result").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentId = btn.dataset.id;
      renderResults();
      renderArticle();
    });
  });

  renderArticle();
}

// ── Artigo ───────────────────────────────────────────────────────────────────

function tagClass(entry) {
  const s = (entry.status || "").toLowerCase();
  if (s.includes("aprovado") || s.includes("confirmado")) return "good";
  if (s.includes("validar") || s.includes("obsoleto")) return "warn";
  return "info";
}

function renderArticle() {
  const entry = entries.find((e) => e.id === currentId);
  if (!entry) return;
  const term = searchInput.value.trim();

  const hotBadge = entry.temperatura === "quente"
    ? `<span class="tag hot" title="Carregada em toda sessao">Quente</span>`
    : "";
  const statusTag = entry.status
    ? `<span class="tag ${tagClass(entry)}">${escapeHtml(entry.status)}</span>`
    : "";
  const ownerTag = entry.owner
    ? `<span class="tag">${escapeHtml(entry.owner)}</span>`
    : "";
  const entryTags = (entry.tags || [])
    .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
    .join("");

  const summaryBlock = entry.summary
    ? `<section class="block"><h3>Sintese</h3><p>${highlight(escapeHtml(entry.summary), term)}</p></section>`
    : "";

  const blocks = (entry.blocks || []).map((b) => renderBlock(b, term)).join("");

  // Citado por — backlinks reversos
  const citedByEntries = (entry.cited_by || [])
    .map((id) => entries.find((e) => e.id === id))
    .filter(Boolean);
  const citedByBlock = citedByEntries.length
    ? `<section class="block cited-by">
        <h3>Citado por</h3>
        <div class="cited-list">
          ${citedByEntries.map((e) => `<button class="cited-link" data-id="${e.id}">${escapeHtml(e.title)}</button>`).join("")}
        </div>
      </section>`
    : "";

  article.innerHTML = `
    <div class="article-head">
      <div>
        <h2>${highlight(escapeHtml(entry.title), term)}</h2>
        <div class="meta">
          <span class="tag info">${escapeHtml(entry.type || "")}</span>
          ${hotBadge}
          ${statusTag}
          <span class="tag">Atualizado em ${escapeHtml(entry.updated || "")}</span>
          ${ownerTag}
        </div>
        ${entryTags ? `<div class="entry-tags">${entryTags}</div>` : ""}
      </div>
      <div class="source-path">${escapeHtml(entry.source || "")}</div>
    </div>
    <div class="section-grid">
      ${summaryBlock}
      ${blocks}
      ${citedByBlock}
    </div>
  `;

  article.querySelectorAll(".cited-link").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentId = btn.dataset.id;
      renderResults();
      renderArticle();
    });
  });
}

// ── Blocos ───────────────────────────────────────────────────────────────────

function renderBlock(block, term) {
  const heading = block.title ? `<h3>${escapeHtml(block.title)}</h3>` : "";

  if (block.table) {
    const hdrs = block.table.headers.map((h) => `<th>${escapeHtml(h)}</th>`).join("");
    const rows = block.table.rows
      .map((row) => `<tr>${row.map((c) => `<td>${highlight(escapeHtml(c), term)}</td>`).join("")}</tr>`)
      .join("");
    return `<section class="block">${heading}<div class="table-wrap"><table><thead><tr>${hdrs}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
  }

  return `<section class="block">${heading}${renderMarkdown(block.text || "", term)}</section>`;
}

// ── Parser Markdown ──────────────────────────────────────────────────────────

function renderMarkdown(md, term) {
  const lines = md.split(/\r?\n/);
  const out = [];
  let list = "";
  let inTable = false;

  function close() {
    if (list) out.push(`</${list}>`);
    if (inTable) out.push("</tbody></table>");
    list = "";
    inTable = false;
  }

  lines.forEach((line, i) => {
    const t = line.trim();
    const next = (lines[i + 1] || "").trim();
    if (!t) { close(); return; }

    if (/^\|.*\|$/.test(t)) {
      if (/^\|(?:\s*:?-+:?\s*\|)+$/.test(t)) return;
      const cells = t.slice(1, -1).split("|").map((c) => highlight(escapeHtml(c.trim()), term));
      if (!inTable) {
        close();
        const isHeader = /^\|(?:\s*:?-+:?\s*\|)+$/.test(next);
        out.push(`<table><${isHeader ? "thead" : "tbody"}><tr>`);
        out.push(cells.map((c) => `<${isHeader ? "th" : "td"}>${c}</${isHeader ? "th" : "td"}>`).join(""));
        out.push(`</tr></${isHeader ? "thead" : "tbody"}>${isHeader ? "<tbody>" : ""}`);
        inTable = true;
      } else {
        out.push(`<tr>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`);
      }
      return;
    }

    if (t.startsWith("### ")) { close(); out.push(`<h3>${highlight(escapeHtml(t.slice(4)), term)}</h3>`); return; }
    if (t.startsWith("## "))  { close(); out.push(`<h2>${highlight(escapeHtml(t.slice(3)), term)}</h2>`); return; }
    if (t.startsWith("# "))   { close(); out.push(`<h1>${highlight(escapeHtml(t.slice(2)), term)}</h1>`); return; }

    const ol = t.match(/^\d+\.\s+(.+)/);
    const ul = t.match(/^[-*]\s+(.+)/);
    if (ol || ul) {
      const dt = ol ? "ol" : "ul";
      if (list !== dt) { close(); out.push(`<${dt}>`); list = dt; }
      out.push(`<li>${highlight(escapeHtml((ol || ul)[1]), term)}</li>`);
      return;
    }

    close();
    out.push(`<p>${highlight(escapeHtml(t), term)}</p>`);
  });

  close();
  return out.join("");
}

// ── Eventos ──────────────────────────────────────────────────────────────────

searchInput.addEventListener("input", renderResults);

document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== searchInput) {
    e.preventDefault();
    searchInput.focus();
  }
});

renderResults();
