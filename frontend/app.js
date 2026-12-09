const $ = (id) => document.getElementById(id);
const api = async (path, options = {}) => {
  const response = await fetch(path, options);
  const text = await response.text();
  let data;
  try { data = text ? JSON.parse(text) : {}; } catch { data = { detail: text }; }
  if (!response.ok) throw Error(data.detail || "Request failed");
  return data;
};
const setStatus = (node, text, error = false) => { node.textContent = text; node.className = `status ${error ? "error" : "success"}`; };
const node = (tag, text = "", className = "") => { const element = document.createElement(tag); if (className) element.className = className; if (text !== "") element.textContent = String(text); return element; };
const views = new Map([...document.querySelectorAll("[data-view]")].map((button) => [button.dataset.view, button]));
let documents = [];

function applyTheme(preference) {
  const resolved = preference === "system" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "graphite" : "ivory") : preference;
  document.documentElement.dataset.theme = resolved;
  localStorage.setItem("provenyxis-theme", preference);
  const selector = $("theme-select");
  if (selector) selector.value = preference;
}
function initTheme() {
  applyTheme(localStorage.getItem("provenyxis-theme") || "system");
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if ((localStorage.getItem("provenyxis-theme") || "system") === "system") applyTheme("system"); });
  $("theme-select").addEventListener("change", (event) => applyTheme(event.target.value));
}
function showView(name) {
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === name));
  document.querySelectorAll("[data-view]").forEach((button) => { const active = button.dataset.view === name; button.classList.toggle("active", active); button.setAttribute("aria-selected", String(active)); });
  const active = views.get(name);
  $("current-section").textContent = active ? active.textContent.trim() : name;
  $("sidebar").classList.remove("open"); $("mobile-backdrop").classList.remove("open"); window.scrollTo({ top: 0, behavior: "smooth" });
}
function wireNavigation() {
  document.querySelectorAll("[data-view]").forEach((button) => button.addEventListener("click", () => showView(button.dataset.view)));
  document.querySelectorAll("[data-view-link]").forEach((button) => button.addEventListener("click", () => showView(button.dataset.viewLink)));
  $("mobile-menu").addEventListener("click", () => { $("sidebar").classList.add("open"); $("mobile-backdrop").classList.add("open"); });
  const closeDrawer = () => { $("sidebar").classList.remove("open"); $("mobile-backdrop").classList.remove("open"); };
  $("mobile-backdrop").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeDrawer(); });
  $("collapse-sidebar").addEventListener("click", () => { const collapsed = !$("sidebar").classList.contains("collapsed"); $("sidebar").classList.toggle("collapsed", collapsed); $("main-shell").classList.toggle("sidebar-collapsed", collapsed); localStorage.setItem("provenyxis-sidebar-collapsed", String(collapsed)); });
  if (localStorage.getItem("provenyxis-sidebar-collapsed") === "true") { $("sidebar").classList.add("collapsed"); $("main-shell").classList.add("sidebar-collapsed"); }
  $("quick-search").addEventListener("click", () => { showView("retrieval"); $("query").focus(); });
  $("settings-button").addEventListener("click", () => showView("system"));
}
function populateSelectors(records) {
  ["detail-doc", "extract-doc", "version-doc"].forEach((id) => { const select = $(id); select.replaceChildren(); records.slice(0, 250).forEach((doc) => { const option = node("option", `${doc.filename} · ${doc.project || "unassigned"}`); option.value = doc.document_id; select.append(option); }); });
  const fillUnique = (id, values, label) => { const select = $(id); const current = select.value; select.replaceChildren(node("option", label)); select.firstChild.value = ""; [...new Set(values.filter(Boolean))].sort().forEach((value) => { const option = node("option", value); option.value = value; select.append(option); }); if ([...select.options].some((option) => option.value === current)) select.value = current; };
  fillUnique("project-filter", records.map((doc) => doc.project), "All projects");
  fillUnique("department-filter", records.map((doc) => doc.department), "All departments");
}
function renderDocs(records = documents) {
  const filter = $("doc-filter").value.toLowerCase();
  const project = $("project-filter").value;
  const department = $("department-filter").value;
  const sort = $("document-sort").value;
  const filtered = records.filter((doc) => (!filter || JSON.stringify(doc).toLowerCase().includes(filter)) && (!project || doc.project === project) && (!department || doc.department === department)).sort((a, b) => String(a[sort === "filename" ? "filename" : sort] || "").localeCompare(String(b[sort === "filename" ? "filename" : sort] || "")));
  $("library-count").textContent = `${filtered.length} source${filtered.length === 1 ? "" : "s"}`;
  const body = $("documents"); body.replaceChildren();
  if (!filtered.length) { const row = node("tr"); const cell = node("td", "No sources match this filter.", "empty-cell"); cell.colSpan = 6; row.append(cell); body.append(row); return; }
  filtered.forEach((doc) => { const row = node("tr"); [doc.filename, doc.project || "—", doc.department || "—", doc.active_version_id || "—", doc.access_policy || "public"].forEach((value, index) => row.append(node("td", value))); const cell = node("td"); const inspect = node("button", "Inspect", "table-action"); inspect.type = "button"; inspect.addEventListener("click", () => { $("detail-doc").value = doc.document_id; showView("details"); $("load-detail").click(); }); cell.append(inspect); row.append(cell); body.append(row); });
}
function renderRecent(records) { const target = $("recent-documents"); target.replaceChildren(); records.slice(0, 4).forEach((doc) => { const row = node("div", "", "compact-row"); row.append(node("strong", doc.filename)); row.append(node("small", doc.project || "—")); target.append(row); }); if (!records.length) target.append(node("div", "No documents in this workspace yet.", "empty-state")); }
function renderEmpty(target, icon, title, message) { target.replaceChildren(); const state = node("div", "", "empty-state"); state.append(node("span", icon, "empty-mark"), node("h2", title), node("p", message)); target.append(state); }
function renderEvidence(target, results) { target.replaceChildren(); results.forEach((item, index) => { const card = node("article", "", "evidence-card"); const meta = node("div", "", "evidence-meta"); meta.append(node("span", `Rank ${index + 1} · ${item.source?.filename || item.document_id}`), node("span", `score ${item.score}`, "score")); card.append(meta, node("h3", `${item.document_id} · ${item.source?.location || item.source?.page || "source reference"}`), node("p", item.text)); target.append(card); }); }
async function loadOverview() { try { const [health, docs] = await Promise.all([api("/health"), api("/v1/documents")]); documents = docs.documents; $("api-state").textContent = "API online"; $("sidebar-status").textContent = "Runtime ready"; $("overview-health").textContent = health.status; $("doc-count").textContent = documents.length; $("freshness").textContent = `Updated ${new Intl.DateTimeFormat([], { hour: "numeric", minute: "2-digit" }).format(new Date())}`; renderDocs(); renderRecent(documents); populateSelectors(documents); } catch (error) { $("api-state").textContent = "API unavailable"; $("sidebar-status").textContent = "Runtime unavailable"; $("overview-health").textContent = "Unavailable"; setStatus($("library-status"), error.message, true); } }
async function loadSystem() { try { const [ready, build, metrics] = await Promise.all([api("/readiness"), api("/build-info"), fetch("/metrics").then((response) => response.text())]); $("system-result").textContent = `${JSON.stringify({ build, readiness: ready }, null, 2)}\n\n${metrics}`; } catch (error) { $("system-result").textContent = error.message; } }
$("refresh-docs").addEventListener("click", async () => { try { const data = await api("/v1/documents"); documents = data.documents; renderDocs(); populateSelectors(documents); setStatus($("library-status"), `${documents.length} source(s) loaded`); } catch (error) { setStatus($("library-status"), error.message, true); } });
["doc-filter", "project-filter", "department-filter", "document-sort"].forEach((id) => $(id).addEventListener("input", () => renderDocs()));
$("upload-document").addEventListener("click", async () => { const file = $("file-upload").files[0]; if (!file) { setStatus($("library-status"), "Choose a supported document first.", true); return; } if (file.size > 10_000_000) { setStatus($("library-status"), "File exceeds the 10 MB upload limit.", true); return; } setStatus($("library-status"), "Importing source…"); try { await api("/v1/documents", { method: "POST", headers: { "content-type": "application/octet-stream", "x-filename": file.name }, body: await file.arrayBuffer() }); setStatus($("library-status"), `${file.name} imported`); await loadOverview(); } catch (error) { setStatus($("library-status"), error.message, true); } });
$("search").addEventListener("click", async () => { const query = $("query").value.trim(); if (!query) { setStatus($("search-status"), "Enter a question to search.", true); return; } setStatus($("search-status"), "Searching authorized evidence…"); $("results").replaceChildren(); try { const data = await api("/v1/retrieve", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query, mode: $("mode").value, top_k: 5 }) }); renderEvidence($("results"), data.results); setStatus($("search-status"), `${data.results.length} result(s) · ${data.mode}`); if (!data.results.length) renderEmpty($("results"), "⌕", "No sufficient evidence", "Try a broader question or another supported strategy."); } catch (error) { setStatus($("search-status"), error.message, true); } });
$("calculate").addEventListener("click", async () => { try { const data = await api("/v1/finance/analyze", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ project: $("finance-project").value.trim() || null, department: $("finance-department").value.trim() || null }) }); const budget = data.facts?.budget?.[0]?.value || "missing"; const actual = data.facts?.actual?.[0]?.value || "missing"; setStatus($("finance-result"), `Variance: ${data.variance ?? "unavailable"}. Budget: ${budget}; Actual: ${actual}; Sources: ${data.source_count}. Human review required: ${data.requires_human_review}.`); } catch (error) { setStatus($("finance-result"), error.message, true); } });
$("compare").addEventListener("click", async () => { try { const documentId = $("legal-document").value.trim() || documents.find((document) => document.department === "legal")?.document_id; if (!documentId) throw new Error("No authorized legal document is available."); const data = await api("/v1/legal/analyze", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ document_id: documentId }) }); setStatus($("legal-result"), `Added: ${data.added.map((item) => item.text).join(" | ") || "none"}; Removed: ${data.removed.map((item) => item.text).join(" | ") || "none"}. ${data.interpretation}`); } catch (error) { setStatus($("legal-result"), error.message, true); } });
$("load-detail").addEventListener("click", async () => { try { $("detail-result").textContent = JSON.stringify(await api(`/v1/documents/${encodeURIComponent($("detail-doc").value)}`), null, 2); } catch (error) { $("detail-result").textContent = error.message; } });
$("load-extraction").addEventListener("click", async () => { try { const data = await api(`/v1/documents/${encodeURIComponent($("extract-doc").value)}/extraction`); const target = $("extraction-result"); target.replaceChildren(); data.chunks.forEach((chunk) => { const card = node("article", "", "evidence-card"); const meta = node("div", "", "evidence-meta"); meta.append(node("span", chunk.chunk_id), node("span", chunk.version_id)); card.append(meta, node("p", chunk.text)); target.append(card); }); } catch (error) { $("extraction-result").textContent = error.message; } });
$("load-versions").addEventListener("click", async () => { try { $("versions-result").textContent = JSON.stringify(await api(`/v1/documents/${encodeURIComponent($("version-doc").value)}/versions`), null, 2); } catch (error) { $("versions-result").textContent = error.message; } });
$("load-jobs").addEventListener("click", async () => { try { const data = await api("/v1/jobs"); const target = $("jobs-result"); target.replaceChildren(); if (!data.jobs.length) { renderEmpty(target, "✓", "No processing failures", "No persisted jobs are currently available."); return; } data.jobs.forEach((job) => { const row = node("div", "", "job-row"); row.append(node("strong", job.job_id || job.id), node("span", job.status), node("small", job.updated_at || job.created_at || "")); target.append(row); }); } catch (error) { $("jobs-result").textContent = error.message; } });
$("load-benchmarks").addEventListener("click", async () => { try { const data = await api("/v1/benchmarks"); const target = $("benchmark-result"); target.replaceChildren(); if (!data.artifacts.length) { renderEmpty(target, "↗", "No benchmark artifacts available", "Research output will appear here when persisted by the evaluation runner."); return; } data.artifacts.forEach((artifact) => { const card = node("article", "", "benchmark-card"); card.append(node("h3", artifact.name), node("p", JSON.stringify(artifact.summary))); target.append(card); }); } catch (error) { $("benchmark-result").textContent = error.message; } });
initTheme(); wireNavigation(); loadOverview(); loadSystem();
