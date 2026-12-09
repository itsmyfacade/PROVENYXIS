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
const escapeText = (value) => String(value ?? "");
const views = new Map([...document.querySelectorAll("[data-view]")].map((button) => [button.dataset.view, button]));

function applyTheme(preference) {
  const resolved = preference === "system" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "graphite" : "ivory") : preference;
  document.documentElement.dataset.theme = resolved;
  localStorage.setItem("provenyxis-theme", preference);
  const selector = $("theme-select");
  if (selector) selector.value = preference;
}
function initTheme() {
  const preference = localStorage.getItem("provenyxis-theme") || "system";
  applyTheme(preference);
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
  $("mobile-backdrop").addEventListener("click", () => { $("sidebar").classList.remove("open"); $("mobile-backdrop").classList.remove("open"); });
  $("collapse-sidebar").addEventListener("click", () => { $("sidebar").classList.toggle("collapsed"); $("main-shell").classList.toggle("sidebar-collapsed"); });
  $("quick-search").addEventListener("click", () => { showView("retrieval"); $("query").focus(); });
}
function populateSelectors(documents) { ["detail-doc", "extract-doc", "version-doc"].forEach((id) => { const select = $(id); select.replaceChildren(); documents.slice(0, 250).forEach((doc) => { const option = document.createElement("option"); option.value = doc.document_id; option.textContent = `${doc.filename} · ${doc.project || "unassigned"}`; select.append(option); }); }); }
function renderDocs(documents) {
  const filter = $("doc-filter").value.toLowerCase();
  const filtered = documents.filter((doc) => JSON.stringify(doc).toLowerCase().includes(filter));
  $("library-count").textContent = `${filtered.length} source${filtered.length === 1 ? "" : "s"}`;
  const body = $("documents"); body.replaceChildren();
  if (!filtered.length) { body.innerHTML = '<tr><td colspan="6" class="empty-cell">No sources match this filter.</td></tr>'; return; }
  filtered.forEach((doc) => { const row = document.createElement("tr"); row.innerHTML = `<td>${escapeText(doc.filename)}</td><td>${escapeText(doc.project || "—")}</td><td>${escapeText(doc.department || "—")}</td><td>${escapeText(doc.active_version_id || "—")}</td><td>${escapeText(doc.access_policy || "public")}</td><td><button class="table-action" type="button">Inspect</button></td>`; row.querySelector("button").addEventListener("click", () => { $("detail-doc").value = doc.document_id; showView("details"); $("load-detail").click(); }); body.append(row); });
}
function renderRecent(documents) { const target = $("recent-documents"); target.replaceChildren(); documents.slice(0, 4).forEach((doc) => { const row = document.createElement("div"); row.className = "compact-row"; row.innerHTML = `<strong>${escapeText(doc.filename)}</strong><small>${escapeText(doc.project || "—")}</small>`; target.append(row); }); if (!documents.length) target.innerHTML = '<div class="empty-state"><p>No documents in this workspace yet.</p></div>'; }
async function loadOverview() { try { const [health, docs] = await Promise.all([api("/health"), api("/v1/documents")]); $("api-state").textContent = "API online"; $("sidebar-status").textContent = "Runtime ready"; $("overview-health").textContent = health.status; $("doc-count").textContent = docs.documents.length; renderDocs(docs.documents); renderRecent(docs.documents); populateSelectors(docs.documents); } catch (error) { $("api-state").textContent = "API unavailable"; $("sidebar-status").textContent = "Runtime unavailable"; $("overview-health").textContent = "Unavailable"; setStatus($("library-status"), error.message, true); } }
async function loadSystem() { try { const [ready, metrics] = await Promise.all([api("/readiness"), fetch("/metrics").then((response) => response.text())]); $("system-result").textContent = `${JSON.stringify(ready, null, 2)}\n\n${metrics}`; } catch (error) { $("system-result").textContent = error.message; } }
$("refresh-docs").addEventListener("click", async () => { try { const data = await api("/v1/documents"); renderDocs(data.documents); populateSelectors(data.documents); setStatus($("library-status"), `${data.documents.length} source(s) loaded`); } catch (error) { setStatus($("library-status"), error.message, true); } });
$("doc-filter").addEventListener("input", () => api("/v1/documents").then((data) => renderDocs(data.documents)).catch((error) => setStatus($("library-status"), error.message, true)));
$("upload-document").addEventListener("click", async () => { const file = $("file-upload").files[0]; if (!file) { setStatus($("library-status"), "Choose a supported document first.", true); return; } setStatus($("library-status"), "Importing source…"); try { await api("/v1/documents", { method: "POST", headers: { "content-type": "application/octet-stream", "x-filename": file.name }, body: await file.arrayBuffer() }); setStatus($("library-status"), `${file.name} imported`); await loadOverview(); } catch (error) { setStatus($("library-status"), error.message, true); } });
$("search").addEventListener("click", async () => { const query = $("query").value.trim(); if (!query) { setStatus($("search-status"), "Enter a question to search.", true); return; } setStatus($("search-status"), "Searching authorized evidence…"); $("results").replaceChildren(); try { const data = await api("/v1/retrieve", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query, mode: $("mode").value, top_k: 5 }) }); data.results.forEach((item, index) => { const card = document.createElement("article"); card.className = "evidence-card"; card.innerHTML = `<div class="evidence-meta"><span>Rank ${index + 1} · ${escapeText(item.source?.filename || item.document_id)}</span><span class="score">score ${escapeText(item.score)}</span></div><h3>${escapeText(item.document_id)} · ${escapeText(item.source?.location || item.source?.page || "source reference")}</h3><p>${escapeText(item.text)}</p>`; $("results").append(card); }); setStatus($("search-status"), `${data.results.length} result(s) · ${data.mode}`); if (!data.results.length) $("results").innerHTML = '<div class="empty-state"><span class="empty-mark">⌕</span><h2>No sufficient evidence</h2><p>Try a broader question or another supported strategy.</p></div>'; } catch (error) { setStatus($("search-status"), error.message, true); } });
$("calculate").addEventListener("click", async () => { try { const data = await api("/v1/finance/variance", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ budget: Number($("budget").value), actual: Number($("actual").value) }) }); setStatus($("finance-result"), `Variance: ${data.variance}. Human review required: ${data.requires_human_review}.`); } catch (error) { setStatus($("finance-result"), error.message, true); } });
$("compare").addEventListener("click", async () => { try { const data = await api("/v1/legal/compare", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ previous_text: $("previous").value, current_text: $("current").value }) }); setStatus($("legal-result"), `Added: ${data.added.join(" | ") || "none"}; Removed: ${data.removed.join(" | ") || "none"}. ${data.interpretation}`); } catch (error) { setStatus($("legal-result"), error.message, true); } });
$("load-detail").addEventListener("click", async () => { try { $("detail-result").textContent = JSON.stringify(await api(`/v1/documents/${encodeURIComponent($("detail-doc").value)}`), null, 2); } catch (error) { $("detail-result").textContent = error.message; } });
$("load-extraction").addEventListener("click", async () => { try { const data = await api(`/v1/documents/${encodeURIComponent($("extract-doc").value)}/extraction`); const target = $("extraction-result"); target.replaceChildren(); data.chunks.forEach((chunk) => { const card = document.createElement("article"); card.className = "evidence-card"; card.innerHTML = `<div class="evidence-meta"><span>${escapeText(chunk.chunk_id)}</span><span>${escapeText(chunk.version_id)}</span></div><p>${escapeText(chunk.text)}</p>`; target.append(card); }); } catch (error) { $("extraction-result").textContent = error.message; } });
$("load-versions").addEventListener("click", async () => { try { $("versions-result").textContent = JSON.stringify(await api(`/v1/documents/${encodeURIComponent($("version-doc").value)}/versions`), null, 2); } catch (error) { $("versions-result").textContent = error.message; } });
$("load-jobs").addEventListener("click", async () => { try { const data = await api("/v1/jobs"); const target = $("jobs-result"); target.replaceChildren(); if (!data.jobs.length) { target.innerHTML = '<div class="empty-state"><span class="empty-mark">✓</span><h2>No processing failures</h2><p>No persisted jobs are currently available.</p></div>'; return; } data.jobs.forEach((job) => { const row = document.createElement("div"); row.className = "job-row"; row.innerHTML = `<strong>${escapeText(job.job_id || job.id)}</strong><span>${escapeText(job.status)}</span><small>${escapeText(job.updated_at || job.created_at || "")}</small>`; target.append(row); }); } catch (error) { $("jobs-result").textContent = error.message; } });
$("load-benchmarks").addEventListener("click", async () => { try { const data = await api("/v1/benchmarks"); const target = $("benchmark-result"); target.replaceChildren(); if (!data.artifacts.length) { target.innerHTML = '<div class="empty-state"><span class="empty-mark">↗</span><h2>No benchmark artifacts available</h2><p>Research output will appear here when persisted by the evaluation runner.</p></div>'; return; } data.artifacts.forEach((artifact) => { const card = document.createElement("article"); card.className = "benchmark-card"; card.innerHTML = `<h3>${escapeText(artifact.name)}</h3><p>${escapeText(JSON.stringify(artifact.summary))}</p>`; target.append(card); }); } catch (error) { $("benchmark-result").textContent = error.message; } });
initTheme(); wireNavigation(); loadOverview(); loadSystem();
