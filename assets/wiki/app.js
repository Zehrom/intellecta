const entries = window.KNOWLEDGE_INDEX || [];
const searchInput = document.querySelector("#search");
const entryList = document.querySelector("#entry-list");
const entryContent = document.querySelector("#entry-content");
const resultCount = document.querySelector("#result-count");
let activeId = "";

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function inlineMarkdown(value) {
  return escapeHtml(value)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

function renderMarkdown(markdown) {
  const lines = markdown.split(/\r?\n/);
  const output = [];
  let listType = "";
  let inTable = false;

  function closeBlocks() {
    if (listType) output.push(`</${listType}>`);
    if (inTable) output.push("</tbody></table>");
    listType = "";
    inTable = false;
  }

  lines.forEach((line, index) => {
    const trimmed = line.trim();
    const nextLine = (lines[index + 1] || "").trim();

    if (!trimmed) {
      closeBlocks();
      return;
    }

    if (/^\|.*\|$/.test(trimmed)) {
      if (/^\|(?:\s*:?-+:?\s*\|)+$/.test(trimmed)) return;
      const cells = trimmed.slice(1, -1).split("|").map((cell) => inlineMarkdown(cell.trim()));
      if (!inTable) {
        closeBlocks();
        const isHeader = /^\|(?:\s*:?-+:?\s*\|)+$/.test(nextLine);
        output.push(`<table><${isHeader ? "thead" : "tbody"}><tr>`);
        output.push(cells.map((cell) => `<${isHeader ? "th" : "td"}>${cell}</${isHeader ? "th" : "td"}>`).join(""));
        output.push(`</tr></${isHeader ? "thead" : "tbody"}>${isHeader ? "<tbody>" : ""}`);
        inTable = true;
      } else {
        output.push(`<tr>${cells.map((cell) => `<td>${cell}</td>`).join("")}</tr>`);
      }
      return;
    }

    if (trimmed.startsWith("# ")) {
      closeBlocks();
      output.push(`<h1>${inlineMarkdown(trimmed.slice(2))}</h1>`);
      return;
    }

    if (trimmed.startsWith("## ")) {
      closeBlocks();
      output.push(`<h2>${inlineMarkdown(trimmed.slice(3))}</h2>`);
      return;
    }

    const ordered = trimmed.match(/^\d+\.\s+(.+)/);
    const unordered = trimmed.match(/^-\s+(.+)/);
    if (ordered || unordered) {
      const desiredType = ordered ? "ol" : "ul";
      if (listType !== desiredType) {
        closeBlocks();
        output.push(`<${desiredType}>`);
        listType = desiredType;
      }
      output.push(`<li>${inlineMarkdown((ordered || unordered)[1])}</li>`);
      return;
    }

    closeBlocks();
    output.push(`<p>${inlineMarkdown(trimmed)}</p>`);
  });

  closeBlocks();
  return output.join("");
}

function renderEntry(entry) {
  activeId = entry.id;
  entryContent.innerHTML = `
    <div class="meta">
      <span>${escapeHtml(entry.type)}</span>
      <span>·</span>
      <span>${escapeHtml(entry.status)}</span>
      <span>·</span>
      <span>Atualizado em ${escapeHtml(entry.updated)}</span>
    </div>
    <div class="tags">
      ${entry.tags.map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}
    </div>
    ${renderMarkdown(entry.content)}
  `;
  renderList(filterEntries(searchInput.value));
}

function filterEntries(query) {
  const terms = query.toLocaleLowerCase("pt-BR").trim().split(/\s+/).filter(Boolean);
  if (!terms.length) return entries;
  return entries.filter((entry) => {
    const haystack = [
      entry.title,
      entry.type,
      entry.collection,
      entry.summary,
      entry.content,
      ...entry.tags,
    ].join(" ").toLocaleLowerCase("pt-BR");
    return terms.every((term) => haystack.includes(term));
  });
}

function renderList(filteredEntries) {
  resultCount.textContent = filteredEntries.length;
  entryList.innerHTML = filteredEntries.map((entry) => `
    <button class="entry-link ${entry.id === activeId ? "is-active" : ""}" data-id="${entry.id}">
      <strong>${escapeHtml(entry.title)}</strong>
      <span>${escapeHtml(entry.collection)} · ${escapeHtml(entry.updated)}</span>
    </button>
  `).join("");

  entryList.querySelectorAll(".entry-link").forEach((button) => {
    button.addEventListener("click", () => {
      const entry = entries.find((item) => item.id === button.dataset.id);
      if (entry) renderEntry(entry);
    });
  });
}

searchInput.addEventListener("input", () => renderList(filterEntries(searchInput.value)));
document.addEventListener("keydown", (event) => {
  if (event.key === "/" && document.activeElement !== searchInput) {
    event.preventDefault();
    searchInput.focus();
  }
});

renderList(entries);
const initialEntry = entries.find((entry) => entry.favorite) || entries[0];
if (initialEntry) renderEntry(initialEntry);
