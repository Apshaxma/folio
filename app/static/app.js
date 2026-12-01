"use strict";

const byId = (id) => document.getElementById(id);
const modes = {dense: "Dense", hybrid: "Hybrid", reranked: "Reranked"};
const providerNames = {offline: "Offline extractive", ollama: "Ollama", gemini: "Gemini"};
const turns = new Map();
let collection = "";
let generation = 0;
let refreshTimer;
let documentRevision = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function feedback(id, message = "", error = false) {
  const node = byId(id);
  node.textContent = message;
  node.classList.toggle("error", error);
}

async function api(path, init = {}) {
  const response = await fetch(path, {cache: "no-store", ...init});
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || `Request failed (HTTP ${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

function post(path, body) {
  return api(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
}

function chooseTab(tab) {
  for (const name of ["ask", "compare"]) {
    const active = name === tab;
    byId(name + "-tab").setAttribute("aria-selected", String(active));
    byId(name + "-tab").tabIndex = active ? 0 : -1;
    byId(name + "-view").hidden = !active;
  }
}

for (const name of ["ask", "compare"]) {
  const tab = byId(name + "-tab");
  tab.addEventListener("click", () => chooseTab(name));
  tab.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const next = {Home: "ask", End: "compare"}[event.key] || (name === "ask" ? "compare" : "ask");
    chooseTab(next);
    byId(next + "-tab").focus();
  });
}

function evidenceItem(hit, rank, showScore = false) {
  const details = element("details", undefined, "evidence");
  const summary = element("summary", `[${rank}] ${hit.name}`);
  const excerpt = element("div", undefined, "source");
  const where = [];
  if (hit.page != null) where.push(`Page ${hit.page}`);
  if (hit.section) where.push(hit.section);
  where.push(`Characters ${hit.start}–${hit.end}`);
  if (showScore) where.push(`Score ${hit.score.toFixed(4)}`);
  excerpt.append(element("span", where.join(" · "), "location"), element("p", hit.text));
  details.append(summary, excerpt);
  return details;
}

function renderTurn({question, provider, result}) {
  const article = element("article", undefined, "turn");
  const heading = element("div", undefined, "turn-head");
  const statuses = {answered: "Answered", abstained: "Abstained", retrieval_only: "Retrieval only"};
  heading.append(element("h3", question), element("span", statuses[result.status], "status" + (result.status === "answered" ? "" : " warn")));
  article.append(heading);
  const sources = new Map(result.evidence.map((hit, i) => [hit.id, {node: evidenceItem(hit, i + 1), rank: i + 1}]));
  for (const kind of ["facts", "inferences"]) {
    if (kind === "inferences" && result[kind].length) article.append(element("h4", "Inferences"));
    for (const claim of result[kind]) {
      const line = element("p", claim.text, "claim");
      for (const id of claim.citations) {
        const source = sources.get(id);
        if (!source) continue;
        const button = element("button", `[${source.rank}]`, "cite");
        button.setAttribute("aria-label", `Open citation ${source.rank}`);
        button.addEventListener("click", () => {
          source.node.open = true;
          source.node.querySelector("summary").focus();
        });
        line.append(button);
      }
      article.append(line);
    }
  }
  if (result.status !== "answered") {
    article.append(element("p", result.detail || "The available evidence was insufficient to answer this question.", "claim"));
  } else if (!result.facts.length && !result.inferences.length && result.answer) {
    article.append(element("p", result.answer, "claim"));
  }
  const stats = element("div", undefined, "metrics");
  for (const metric of [modes[result.mode], providerNames[provider], `Retrieval ${result.retrieval_ms.toFixed(1)} ms`, `Generation ${result.generation_ms.toFixed(1)} ms`]) {
    stats.append(element("span", metric));
  }
  article.append(stats);
  if (sources.size) {
    article.append(element("span", "Retrieved evidence", "eyebrow"));
    for (const source of sources.values()) article.append(source.node);
  }
  return article;
}

function renderHistory() {
  const history = turns.get(collection) || [];
  byId("history").replaceChildren(...history.map(renderTurn));
  byId("clear").hidden = history.length === 0;
  if (!history.length) byId("history").append(element("p", "Ask a question to see its answer and source passages here.", "empty"));
}

byId("clear").addEventListener("click", () => {
  turns.delete(collection);
  renderHistory();
});

function renderDocs(docs) {
  const list = byId("documents");
  list.replaceChildren();
  byId("doc-count").textContent = String(docs.length);
  if (!docs.length) list.append(element("li", "No documents in this collection.", "empty"));
  for (const doc of docs) {
    const row = element("li", undefined, "doc-row");
    const glyph = element("span", undefined, "doc-glyph");
    glyph.setAttribute("aria-hidden", "true");
    const title = element("div", doc.name, "doc-name");
    const state = {queued: "Queued", running: "Indexing", ready: "Ready", failed: "Failed"}[doc.status] || doc.status;
    const detail = doc.status === "ready" ? `${doc.chunks} ${doc.chunks === 1 ? "chunk" : "chunks"}` : doc.error;
    title.append(element("span", [state, detail].filter(Boolean).join(" · "), "doc-meta " + doc.status));
    const remove = element("button", "×", "icon-btn remove");
    remove.setAttribute("aria-label", "Delete " + doc.name);
    remove.title = "Delete " + doc.name;
    remove.addEventListener("click", async () => {
      const current = collection;
      if (!window.confirm(`Delete “${doc.name}” and its indexed passages from ${current}?`)) return;
      remove.disabled = true;
      try {
        await api(`/documents/${encodeURIComponent(doc.id)}?collection=${encodeURIComponent(current)}`, {method: "DELETE"});
        turns.delete(current);
        if (collection !== current) return;
        activateCollection(current);
        feedback("files-feedback", "Document deleted.");
      } catch (error) {
        if (collection === current) feedback("files-feedback", error.message, true);
      } finally {
        remove.disabled = false;
      }
    });
    row.append(glyph, title, remove);
    list.append(row);
  }
}

async function refreshDocs() {
  const current = collection;
  const revision = ++documentRevision;
  clearTimeout(refreshTimer);
  try {
    const docs = await api("/documents?collection=" + encodeURIComponent(current));
    if (current !== collection || revision !== documentRevision) return;
    renderDocs(docs);
    if (docs.some((doc) => ["queued", "running"].includes(doc.status))) {
      refreshTimer = setTimeout(refreshDocs, 1600);
    }
  } catch (error) {
    if (current === collection && revision === documentRevision) feedback("files-feedback", error.message, true);
  }
}

function activateCollection(name) {
  collection = name;
  ++generation;
  clearTimeout(refreshTimer);
  byId("collection").value = name;
  byId("current-collection").textContent = name;
  byId("doc-count").textContent = "…";
  byId("documents").replaceChildren(element("li", "Loading documents…", "empty"));
  byId("comparison").replaceChildren();
  for (const id of ["files-feedback", "ask-feedback", "compare-feedback"]) feedback(id);
  for (const id of ["ask", "compare"]) {
    byId(id + "-input").value = "";
    byId(id + "-submit").disabled = false;
  }
  renderHistory();
  refreshDocs();
}

async function listCollections(preferred) {
  const collections = await api("/collections");
  const selector = byId("collection");
  selector.replaceChildren(...collections.map(({name}) => new Option(name, name)));
  selector.setAttribute("aria-busy", "false");
  const initial = collections.find(({name}) => name === preferred) || collections[0];
  if (initial) activateCollection(initial.name);
}

byId("collection").addEventListener("change", (event) => activateCollection(event.target.value));
byId("new-collection").addEventListener("click", () => {
  byId("create-panel").hidden = false;
  byId("collection-name").focus();
});
byId("cancel-create").addEventListener("click", () => {
  byId("create-panel").hidden = true;
  byId("new-collection").focus();
});
byId("create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = byId("collection-name");
  try {
    const result = await post("/collections", {name: input.value.trim()});
    await listCollections(result.name);
    input.value = "";
    byId("create-panel").hidden = true;
    byId("collection").focus();
  } catch (error) {
    feedback("files-feedback", error.message, true);
  }
});

async function uploadFiles(files) {
  const current = collection;
  if (!current || !files.length) return;
  const failures = [];
  const successes = [];
  for (const file of files) {
    if (collection === current) feedback("files-feedback", "Uploading " + file.name + "…");
    const body = new FormData();
    body.append("file", file);
    try {
      await api("/upload?collection=" + encodeURIComponent(current), {method: "POST", body});
      successes.push(file.name);
    } catch (error) {
      failures.push(file.name + " · " + error.message);
    }
  }
  if (collection === current) {
    const accepted = successes.length ? [`Accepted ${successes.length} of ${files.length}.`] : [];
    feedback("files-feedback", [...accepted, ...failures].join(" "), Boolean(failures.length));
    await refreshDocs();
  }
}

byId("file").addEventListener("change", (event) => {
  const files = Array.from(event.target.files);
  event.target.value = "";
  uploadFiles(files);
});
const zone = byId("drop-zone");
for (const name of ["dragover", "dragleave", "drop"]) {
  zone.addEventListener(name, (event) => {
    event.preventDefault();
    zone.classList.toggle("drag", name === "dragover");
    if (name === "drop") uploadFiles(Array.from(event.dataTransfer.files));
  });
}

function comparisonColumn(mode, result) {
  const section = element("section", undefined, "pipeline");
  section.append(element("h3", modes[mode]));
  if (result.status === "rejected") {
    section.append(element("p", result.reason.message, "feedback error"));
    return section;
  }
  const {evidence, retrieval_ms} = result.value;
  section.append(element("div", `${evidence.length} passages · ${retrieval_ms.toFixed(1)} ms`, "metrics"));
  if (!evidence.length) section.append(element("p", "No matching passages.", "empty"));
  evidence.forEach((hit, i) => section.append(evidenceItem(hit, i + 1, true)));
  return section;
}

for (const action of ["ask", "compare"]) {
  byId(action + "-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const attempt = generation;
    const input = byId(action + "-input");
    const question = input.value.trim();
    if (!question || !collection) return;
    const button = byId(action + "-submit");
    button.disabled = true;
    feedback(action + "-feedback", action === "ask" ? "Retrieving evidence…" : "Comparing pipelines…");
    const request = {question, collection, provider: byId("provider").value, top_k: 3};
    try {
      if (action === "ask") {
        const result = await post("/ask", {...request, mode: byId("mode").value});
        if (attempt !== generation) return;
        const history = turns.get(collection) || [];
        turns.set(collection, [{question, provider: request.provider, result}, ...history].slice(0, 20));
        renderHistory();
        input.value = "";
      } else {
        const keys = Object.keys(modes);
        const results = await Promise.allSettled(keys.map(mode => post("/retrieve", {...request, mode})));
        if (attempt !== generation) return;
        const grid = element("div", undefined, "compare-grid");
        keys.forEach((mode, i) => grid.append(comparisonColumn(mode, results[i])));
        byId("comparison").replaceChildren(grid);
      }
      feedback(action + "-feedback");
    } catch (error) {
      if (attempt === generation) feedback(action + "-feedback", error.message, true);
    } finally {
      if (attempt === generation) button.disabled = false;
    }
  });
}

async function initialize() {
  try {
    const [health, config] = await Promise.all([api("/health"), api("/config")]);
    if (health.status === "ok") {
      byId("connection").textContent = "API online";
      byId("connection").classList.add("ok");
    }
    byId("provider").replaceChildren(...config.providers.map(name => new Option(providerNames[name] || name, name)));
    byId("mode").value = config.default_mode;
    const dl = byId("system-config");
    for (const [name, value] of [["Embedding model", config.embedding_model], ["Reranker", config.reranker], ["Upload limit", (config.upload_bytes / 1048576).toFixed(1) + " MiB"]]) {
      dl.append(element("dt", name), element("dd", value));
    }
    await listCollections("default");
  } catch (error) {
    byId("connection").classList.remove("ok");
    byId("connection").textContent = "Connection error";
    feedback("files-feedback", error.message, true);
  }
}

initialize();
