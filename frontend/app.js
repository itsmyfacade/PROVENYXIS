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
let projects = [];
let departments = [];
let retrievalCapabilities = {};
let overviewData = null;
let updateChannelExplicit = false;
let workspaceItems = [];
let onboardingStep = 0;
let onboardingTarget = null;
let jobsPoller = null;
const onboardingSteps = [
  { view: "overview", target: null, title: "Welcome to PROVENYXIS", copy: "PROVENYXIS keeps document intelligence local so you can import documents, search across them, inspect the evidence, and make decisions with the source in view. This guide shows the path from a new workspace to useful analysis.", placement: "center" },
  { view: "overview", target: "#workspace-button", title: "Manage your workspace", copy: "A workspace keeps documents, indexes, departments, and settings together. Use the selector to create, switch, rename, or manage a workspace.", placement: "right" },
  { view: "library", target: "#upload-document", title: "Import and classify sources", copy: "Import TXT, PDF, Office, spreadsheet, presentation, CSV, and image sources. Department classification is optional and does not change source identity.", placement: "top" },
  { view: "processing", target: "#processing-panel", title: "Follow processing and extraction", copy: "Processing activity records the document name, extraction stage, OCR information, indexing result, warnings, and errors as work completes.", placement: "bottom" },
  { view: "retrieval", target: "#mode", title: "Search with local retrieval", copy: "Ask a question and choose keyword, dense, semantic, hybrid, or reranking retrieval when its local dependency is ready. The application does not silently substitute another mode.", placement: "bottom" },
  { view: "details", target: "#detail-doc", title: "Inspect evidence and versions", copy: "Select a document to inspect extracted content, source locations, citations, and persisted versions. Import and index a source first when the list is empty.", placement: "right" },
  { view: "finance", target: "#calculate", title: "Analyze and compare documents", copy: "Financial Analysis calculates source-linked budget facts and variances. Document Comparison uses two indexed versions and clearly marks its human-review limits.", placement: "top" },
  { view: "system", target: "#settings-content-boundary", title: "Configure the application", copy: "Settings contains appearance, local model readiness, runtime health, advanced diagnostics, update preferences, and workspace-specific settings.", placement: "left" },
  { view: "about", target: "#about .credits-stage", title: "Get help and replay this guide", copy: "Help & About explains the product, credits, licensing, build identity, and limitations. The credits controls remain available while the guide is open, and Settings lets you replay this guide whenever you need it.", placement: "top" },
];

const viewAliases = { documents: "library", search: "retrieval", analysis: "finance", settings: "system", "help-about": "about", about: "about" };

const themeDefaults = { appearance: "system", light: "signature-light", dark: "signature-dark" };
const themeChoices = {
  light: [["signature-light", "Signature Light"], ["cobalt", "Cobalt"], ["editorial", "Editorial"]],
  dark: [["signature-dark", "Signature Dark"], ["midnight-indigo", "Midnight Indigo"], ["ember", "Ember"]],
};
let themePreferences = { ...themeDefaults };
function activeTheme() { return themePreferences.appearance === "system" ? (matchMedia("(prefers-color-scheme: dark)").matches ? themePreferences.dark : themePreferences.light) : (themePreferences.appearance === "dark" ? themePreferences.dark : themePreferences.light); }
function applyTheme() {
  const resolved = activeTheme();
  document.documentElement.dataset.theme = resolved;
  document.documentElement.style.colorScheme = themePreferences.appearance === "dark" || (themePreferences.appearance === "system" && matchMedia("(prefers-color-scheme: dark)").matches) ? "dark" : "light";
  ["appearance-mode", "light-preset", "dark-preset"].forEach((id) => { const control = $(id); if (control) control.value = themePreferences[id === "appearance-mode" ? "appearance" : id.replace("-preset", "")] ; });
  document.querySelectorAll("[data-preview-theme]").forEach((button) => button.classList.toggle("active", button.dataset.previewTheme === resolved));
  try { localStorage.setItem("provenyxis-theme-preferences", JSON.stringify(themePreferences)); } catch { /* visible theme still applies */ }
}
function readThemePreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem("provenyxis-theme-preferences") || "null");
    if (saved && typeof saved === "object") themePreferences = { ...themeDefaults, ...saved };
    else {
      const legacy = localStorage.getItem("provenyxis-theme") || "system";
      const migrated = { system: "system", ivory: "signature-light", graphite: "signature-dark", midnight: "midnight-indigo" }[legacy] || "system";
      themePreferences = { ...themeDefaults, appearance: migrated === "system" ? "system" : (migrated.includes("dark") || migrated === "midnight-indigo" ? "dark" : "light"), ...(migrated === "system" ? {} : (migrated.includes("dark") || migrated === "midnight-indigo" ? { dark: migrated } : { light: migrated })) };
    }
  } catch { themePreferences = { ...themeDefaults }; }
}
function renderThemeControls() {
  const card = document.querySelector("#system .theme-swatches")?.closest(".surface-card");
  if (!card || $("appearance-mode")) return;
  const heading = card.querySelector(".section-heading");
  card.querySelectorAll("label,select,.field-help,.theme-swatches").forEach((element) => element.remove());
  const wrap = node("div", "", "theme-controls");
  const appearanceLabel = node("label", "Appearance behavior"); appearanceLabel.htmlFor = "appearance-mode";
  const appearance = node("select", ""); appearance.id = "appearance-mode"; appearance.setAttribute("aria-label", "Appearance behavior"); [["system", "Follow system"], ["light", "Always light"], ["dark", "Always dark"]].forEach(([value, label]) => { const option = node("option", label); option.value = value; appearance.append(option); });
  const lightLabel = node("label", "Preferred light preset"); lightLabel.htmlFor = "light-preset";
  const light = node("select", ""); light.id = "light-preset"; lightChoices(themeChoices.light, light);
  const darkLabel = node("label", "Preferred dark preset"); darkLabel.htmlFor = "dark-preset";
  const dark = node("select", ""); dark.id = "dark-preset"; lightChoices(themeChoices.dark, dark);
  wrap.append(appearanceLabel, appearance, lightLabel, light, darkLabel, dark, node("p", "Follow system uses the current operating system appearance. Presets remain local to this application.", "field-help"));
  const previews = node("div", "", "theme-previews"); [...themeChoices.light, ...themeChoices.dark].forEach(([value, label]) => { const preview = node("button", label, "theme-preview"); preview.type = "button"; preview.dataset.previewTheme = value; preview.setAttribute("aria-label", `Use ${label} preview`); preview.addEventListener("click", () => { themePreferences[value.includes("dark") || ["signature-dark", "midnight-indigo", "ember"].includes(value) ? "dark" : "light"] = value; themePreferences.appearance = value.includes("dark") || ["signature-dark", "midnight-indigo", "ember"].includes(value) ? "dark" : "light"; applyTheme(); }); previews.append(preview); });
  wrap.append(previews); card.append(wrap);
  appearance.addEventListener("change", (event) => { themePreferences.appearance = event.target.value; applyTheme(); });
  light.addEventListener("change", (event) => { themePreferences.light = event.target.value; applyTheme(); });
  dark.addEventListener("change", (event) => { themePreferences.dark = event.target.value; applyTheme(); });
}
function lightChoices(choices, select) { choices.forEach(([value, label]) => { const option = node("option", label); option.value = value; select.append(option); }); }
function initTheme() { readThemePreferences(); renderThemeControls(); applyTheme(); const media = matchMedia("(prefers-color-scheme: dark)"); const onSystemChange = () => { if (themePreferences.appearance === "system") applyTheme(); }; if (media.addEventListener) media.addEventListener("change", onSystemChange); else if (media.addListener) media.addListener(onSystemChange); }
function showView(name) {
  const requested = name;
  name = viewAliases[name] || name;
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === name));
  document.querySelectorAll("[data-view]").forEach((button) => { const active = button.dataset.view === requested || button.dataset.view === name; button.classList.toggle("active", active); button.setAttribute("aria-selected", String(active)); });
  const active = views.get(requested) || views.get(name) || document.querySelector(`[data-view="${requested}"]`);
  $("current-section").textContent = active ? active.textContent.trim() : name;
  $("sidebar").classList.remove("open"); $("mobile-backdrop").classList.remove("open"); window.scrollTo({ top: 0, behavior: "smooth" }); window.history.replaceState(null, "", `#${name}`);
  if (name === "processing") startJobsPolling(); else stopJobsPolling();
}
function wireNavigation() {
  const labels = { overview: "Overview", documents: "Documents", search: "Search", analysis: "Analysis", settings: "Settings", "help-about": "Help & About" };
  document.querySelectorAll("[data-view]").forEach((button) => { if (labels[button.dataset.view]) button.setAttribute("aria-label", labels[button.dataset.view]); button.addEventListener("click", () => { closeProjectMenu(); showView(button.dataset.view); }); });
  document.querySelectorAll("[data-view-link]").forEach((button) => button.addEventListener("click", () => showView(button.dataset.viewLink)));
  $("mobile-menu").addEventListener("click", () => { $("sidebar").classList.add("open"); $("mobile-backdrop").classList.add("open"); });
  const closeDrawer = () => { $("sidebar").classList.remove("open"); $("mobile-backdrop").classList.remove("open"); };
  $("mobile-backdrop").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeDrawer(); });
  $("collapse-sidebar").addEventListener("click", () => { const collapsed = !$("sidebar").classList.contains("collapsed"); $("sidebar").classList.toggle("collapsed", collapsed); $("main-shell").classList.toggle("sidebar-collapsed", collapsed); localStorage.setItem("provenyxis-sidebar-collapsed", String(collapsed)); });
  if (localStorage.getItem("provenyxis-sidebar-collapsed") === "true") { $("sidebar").classList.add("collapsed"); $("main-shell").classList.add("sidebar-collapsed"); }
  $("quick-search")?.remove();
}
function normalizeDocumentToolbar() {
  const toolbar = document.querySelector("#library .toolbar");
  if (!toolbar || toolbar.dataset.normalized === "true") return;
  toolbar.dataset.normalized = "true";
  const filter = $("doc-filter");
  const department = $("department-filter");
  const sort = $("document-sort");
  const search = filter?.closest(".search-field");
  const wrap = (control, label, className = "toolbar-field") => { if (!control) return null; const field = node("div", "", className); const labelNode = node("label", label); labelNode.htmlFor = control.id; field.append(labelNode, control); return field; };
  if (search && filter) { search.replaceChildren(filter); }
  toolbar.replaceChildren(wrap(filter, "Search files"), wrap(department, "Departments"), wrap(sort, "Sort by"));
  const importStrip = document.querySelector("#library .import-strip");
  if (importStrip && !$("library-count")) { const count = node("p", "Loading...", "result-count library-count"); count.id = "library-count"; importStrip.after(count); }
}
function addWorkbenchLinks() {
  const links = {
    library: [["processing", "Processing activity"], ["details", "Evidence details"], ["extraction", "Extraction inspector"], ["versions", "Versions"]],
    details: [["library", "Back to documents"], ["extraction", "Extraction inspector"], ["versions", "Versions"], ["processing", "Processing activity"]],
    extraction: [["library", "Back to documents"], ["details", "Evidence details"], ["versions", "Versions"], ["processing", "Processing activity"]],
    versions: [["library", "Back to documents"], ["details", "Evidence details"], ["extraction", "Extraction inspector"], ["processing", "Processing activity"]],
    processing: [["library", "Back to documents"], ["details", "Evidence details"]],
    finance: [["legal", "Document comparison"]],
    system: [["benchmark", "Advanced diagnostics"]],
  };
  Object.entries(links).forEach(([view, targets]) => {
    const section = $(view);
    if (!section || section.querySelector(".workbench-subnav")) return;
    const bar = node("div", "", "workbench-subnav");
    bar.setAttribute("aria-label", `${view} tools`);
    targets.forEach(([target, label]) => {
      const button = node("button", label, "secondary-button");
      button.type = "button";
      button.dataset.viewLink = target;
      if (target === "processing") button.id = "processing-link";
      bar.append(button);
    });
    section.querySelector(".page-heading")?.after(bar);
  });
  const headings = { library: ["Documents", "Import, inspect, and follow each source from extraction through version history."], finance: ["Analysis", "Source-linked financial calculations and document comparison, with explicit review boundaries."], system: ["Settings", "Application appearance, local model readiness, runtime diagnostics, and user-controlled updates."] };
  Object.entries(headings).forEach(([view, [title, copy]]) => { const section = $(view); if (!section) return; const heading = section.querySelector(".page-heading h1"); const lede = section.querySelector(".page-heading .lede"); if (heading) heading.textContent = title; if (lede) lede.textContent = copy; });
}
function fillSelect(id, values, placeholder, valueFor = (value) => value, labelFor = (value) => value) {
  const select = $(id); if (!select) return;
  const current = select.value; select.replaceChildren(node("option", placeholder)); select.firstChild.value = "";
  values.forEach((value) => { const option = node("option", labelFor(value)); option.value = valueFor(value); select.append(option); });
  if ([...select.options].some((option) => option.value === current)) select.value = current;
}
async function loadProjects() { const data = await api("/v1/projects"); projects = data.projects || []; departments = data.departments || []; populateSelectors(documents); renderDepartments(); }
async function renderDepartments() {
  const list = $("department-list");
  if (!list) return;
  list.replaceChildren();
  let details = departments.map((name) => ({ name, document_count: 0 }));
  try { details = (await api("/v1/departments/details")).departments || details; } catch { /* the basic list remains usable */ }
  details.forEach((detail) => {
    const department = detail.name;
    const row = node("div", "", "department-row");
    const name = node("span", `${department} (${detail.document_count} document${detail.document_count === 1 ? "" : "s"})`);
    const actions = node("span", "", "department-actions");
    const rename = node("button", "Rename", "text-button");
    rename.type = "button";
    rename.addEventListener("click", async () => {
      const next = await askText("Rename department", "Department name", department);
      if (!next || next === department) return;
      try { await api(`/v1/departments/${encodeURIComponent(department)}`, { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ new_name: next }) }); await loadProjects(); setStatus($("department-status"), `${next} department renamed`); } catch (error) { setStatus($("department-status"), error.message, true); }
    });
    const remove = node("button", "Remove", "danger-link");
    remove.type = "button";
    remove.addEventListener("click", async () => {
      if (detail.document_count) {
        const target = await askText("Reassign department documents", `Move ${detail.document_count} document(s) from ${department} to`, departments.find((name) => name !== department) || "General");
        if (!target || target === department) return;
        if (!window.confirm(`Reassign ${detail.document_count} document(s) to ${target} and remove ${department}?`)) return;
        try { await api(`/v1/departments/${encodeURIComponent(department)}/reassign`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ target_name: target }) }); await api(`/v1/departments/${encodeURIComponent(department)}/archive`, { method: "POST" }); await loadProjects(); setStatus($("department-status"), `${department} removed and documents reassigned to ${target}`); } catch (error) { setStatus($("department-status"), error.message, true); }
        return;
      }
      if (!window.confirm(`Remove ${department}?`)) return;
      try { await api(`/v1/departments/${encodeURIComponent(department)}/archive`, { method: "POST" }); await loadProjects(); setStatus($("department-status"), `${department} department removed`); } catch (error) { setStatus($("department-status"), error.message, true); }
    });
    actions.append(rename, remove); row.append(name, actions); list.append(row);
  });
}
function askText(title, label, initial = "") { return new Promise((resolve) => { const dialog = document.createElement("dialog"); dialog.className = "app-dialog"; dialog.innerHTML = `<form method="dialog" class="app-dialog-panel"><h2>${title}</h2><label>${label}<input name="value" value="${String(initial).replace(/"/g, "&quot;")}" autofocus></label><div class="dialog-actions"><button value="cancel" class="secondary-button" type="submit">Cancel</button><button value="confirm" class="primary-button" type="submit">Continue</button></div></form>`; document.body.append(dialog); dialog.addEventListener("close", () => { const form = dialog.querySelector("form"); resolve(dialog.returnValue === "confirm" ? form.elements.value.value.trim() : null); dialog.remove(); }); dialog.showModal(); }); }
function openWorkspaceSettings(item, navigate = true) {
  if (navigate) showView("system");
  const summary = $("workspace-settings-summary");
  if (!summary) return;
  summary.replaceChildren();
  const facts = node("div", "", "workspace-settings-facts");
  [["Name", item.name], ["Primary", item.primary ? "Yes" : "No"], ["Storage", item.path || "Managed application storage"], ["Documents", item.document_count ?? "Available from the active workspace"]].forEach(([label, value]) => {
    const fact = node("div", "", "workspace-setting-fact"); fact.append(node("span", label), node("strong", value)); facts.append(fact);
  });
  summary.append(facts, node("p", "Switching and primary status are managed from the selector above. Destructive deletion remains available only from the workspace action menu.", "field-help"));
}
function renderWorkspaces(data) {
  workspaceItems = data.workspaces || [];
  const active = data.active || workspaceItems.find((item) => item.active);
  const list = $("workspace-list");
  if (list) {
    list.replaceChildren();
    workspaceItems.forEach((item) => {
      const row = node("div", "", "workspace-menu-row");
      const main = node("div", "", "workspace-menu-main");
      const open = node("button", "", "workspace-menu-item");
      open.type = "button"; open.setAttribute("role", "menuitem");
      const name = node("span", item.name, "workspace-name"); const meta = node("span", "", "workspace-meta"); if (item.primary) meta.append(node("span", "Primary", "workspace-badge")); if (item.active) meta.append(node("span", "Active", "workspace-badge active")); open.append(name, meta);
      open.addEventListener("click", async () => { try { await api(`/v1/workspaces/${encodeURIComponent(item.id)}/activate`, { method: "POST" }); closeWorkspacePopover(); window.location.reload(); } catch (error) { setStatus($("workspace-popover-status"), error.message, true); } });
      main.append(open);
      const actions = node("div", "", "workspace-menu-actions");
      row.append(main);
      const settings = node("button", "Workspace settings", "text-button"); settings.type = "button"; settings.addEventListener("click", () => { closeWorkspacePopover(); openWorkspaceSettings(item); }); actions.append(settings);
      const rename = node("button", "Rename", "text-button"); rename.type = "button"; rename.addEventListener("click", async () => { const name = await askText("Rename workspace", "Workspace name", item.name); if (!name) return; try { await api(`/v1/workspaces/${encodeURIComponent(item.id)}`, { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ name }) }); await loadWorkspaces(); setStatus($("workspace-popover-status"), "Workspace renamed. Its identity and data were preserved."); } catch (error) { setStatus($("workspace-popover-status"), error.message, true); } }); actions.append(rename);
      if (!item.primary) { const primary = node("button", "Set primary", "text-button"); primary.type = "button"; primary.addEventListener("click", async () => { try { await api(`/v1/workspaces/${encodeURIComponent(item.id)}/primary`, { method: "POST" }); await loadWorkspaces(); setStatus($("workspace-popover-status"), "Primary workspace updated."); } catch (error) { setStatus($("workspace-popover-status"), error.message, true); } }); actions.append(primary); const remove = node("button", "Delete", "danger-link"); remove.type = "button"; remove.addEventListener("click", async () => { const confirmation = await askText("Delete workspace", `Type ${item.name} to permanently remove its indexed evidence`, ""); if (confirmation === null) return; try { await api(`/v1/workspaces/${encodeURIComponent(item.id)}`, { method: "DELETE", headers: { "content-type": "application/json" }, body: JSON.stringify({ confirmation }) }); await loadWorkspaces(); setStatus($("workspace-popover-status"), "Workspace deleted. Original external source files were not removed."); } catch (error) { setStatus($("workspace-popover-status"), error.message, true); } }); actions.append(remove); }
      row.append(actions); list.append(row);
    });
  }
  if (active) { $("current-workspace-name").textContent = active.name; openWorkspaceSettings(active, false); }
}
async function loadWorkspaces() { try { renderWorkspaces(await api("/v1/workspaces")); } catch (error) { setStatus($("workspace-status"), error.message, true); } }
function resetGuideScroll() { window.scrollTo({ top: 0, behavior: "auto" }); const content = document.querySelector(".content-wrap"); if (content) content.scrollTop = 0; }
function settleGuideScroll(step = onboardingSteps[onboardingStep]) {
  if (!step || !["processing", "system"].includes(step.view)) return;
  const targets = [document.querySelector(".content-wrap"), document.querySelector(`#${step.view}`), step.view === "system" ? $("settings-content-boundary") : null].filter(Boolean);
  targets.forEach((target) => { target.scrollTop = 0; });
  window.scrollTo({ top: 0, behavior: "auto" });
}
function positionOnboarding() { const popover = $("onboarding-popover"); if (!popover) return; const gap = 16; const width = popover.offsetWidth || 360; const height = popover.offsetHeight || 220; const viewport = { left: 16, top: 16, right: window.innerWidth - 16, bottom: window.innerHeight - 16 }; if (!onboardingTarget) { popover.style.left = `${Math.max(viewport.left, (window.innerWidth - width) / 2)}px`; popover.style.top = `${Math.max(viewport.top, (window.innerHeight - height) / 2)}px`; popover.dataset.placement = "center"; return; } const rect = onboardingTarget.getBoundingClientRect(); const candidates = { right: [rect.right + gap, rect.top], left: [rect.left - width - gap, rect.top], bottom: [rect.left + (rect.width - width) / 2, rect.bottom + gap], top: [rect.left + (rect.width - width) / 2, rect.top - height - gap] }; const preferred = onboardingSteps[onboardingStep]?.placement || "right"; const order = [preferred, ...Object.keys(candidates).filter((placement) => placement !== preferred)]; const overlaps = (left, top) => left < rect.right && left + width > rect.left && top < rect.bottom && top + height > rect.top; const fits = (left, top) => left >= viewport.left && top >= viewport.top && left + width <= viewport.right && top + height <= viewport.bottom && !overlaps(left, top); let selected = order.map((placement) => [placement, ...candidates[placement]]).find(([, left, top]) => fits(left, top)); if (!selected) { const [, rawLeft, rawTop] = order.map((placement) => [placement, ...candidates[placement]]).find(([, left, top]) => !overlaps(left, top)) || [preferred, rect.right + gap, rect.top]; selected = [preferred, Math.max(viewport.left, Math.min(rawLeft, viewport.right - width)), Math.max(viewport.top, Math.min(rawTop, viewport.bottom - height))]; } const [, left, top] = selected; popover.style.left = `${left}px`; popover.style.top = `${top}px`; popover.dataset.placement = selected[0]; }
async function renderOnboarding() { const step = onboardingSteps[onboardingStep]; showView(step.view); resetGuideScroll(); document.querySelectorAll(".tour-target").forEach((element) => element.classList.remove("tour-target")); onboardingTarget = step.target ? document.querySelector(step.target) : null; for (let attempt = 0; step.target && !onboardingTarget && attempt < 20; attempt += 1) { await new Promise((resolve) => setTimeout(resolve, 50)); onboardingTarget = document.querySelector(step.target); } if (step.view === "about") replayCredits(); $("onboarding-title").textContent = step.title; $("onboarding-copy").textContent = step.copy; $("onboarding-progress").textContent = `Step ${onboardingStep + 1} of ${onboardingSteps.length}`; $("onboarding-back").disabled = onboardingStep === 0; $("onboarding-next").textContent = onboardingStep === onboardingSteps.length - 1 ? "Finish" : "Next"; if (onboardingTarget) { onboardingTarget.classList.add("tour-target"); if (!["processing", "system"].includes(step.view)) onboardingTarget.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); } await new Promise((resolve) => requestAnimationFrame(resolve)); settleGuideScroll(step); positionOnboarding(); requestAnimationFrame(() => { settleGuideScroll(step); positionOnboarding(); }); window.setTimeout(() => { settleGuideScroll(step); positionOnboarding(); }, 80); }
function openOnboarding(force = false) { if (!force && localStorage.getItem("provenyxis-onboarding-v1")) return; onboardingStep = 0; const tour = $("onboarding-tour"); if (!tour) return; tour.hidden = false; renderOnboarding(); $("onboarding-next").focus(); }
function finishOnboarding() { localStorage.setItem("provenyxis-onboarding-v1", "completed"); const tour = $("onboarding-tour"); if (tour) tour.hidden = true; document.querySelectorAll(".tour-target").forEach((element) => element.classList.remove("tour-target")); onboardingTarget = null; }
async function updateLegalVersions() {
  const documentId = $("legal-document")?.value;
  if (!documentId) { fillSelect("legal-previous", [], "Select previous version"); fillSelect("legal-current", [], "Select current version"); return; }
  try { const data = await api(`/v1/documents/${encodeURIComponent(documentId)}/versions`); const versions = data.versions || []; fillSelect("legal-previous", versions, "Select previous version", (version) => version.version_id, (version) => `${version.created_at} · ${version.version_id}${version.active ? " · active" : ""}`); fillSelect("legal-current", versions, "Select current version", (version) => version.version_id, (version) => `${version.created_at} · ${version.version_id}${version.active ? " · active" : ""}`); if (versions.length > 1) { $("legal-previous").value = versions[versions.length - 2].version_id; $("legal-current").value = versions[versions.length - 1].version_id; } } catch { fillSelect("legal-previous", [], "Versions unavailable"); fillSelect("legal-current", [], "Versions unavailable"); }
}
function populateSelectors(records) {
  ["detail-doc", "extract-doc", "version-doc"].forEach((id) => fillSelect(id, records.slice(0, 250), "Select a document", (doc) => doc.document_id, (doc) => `${doc.filename} · ${doc.project || "unassigned"}`));
  fillSelect("department-filter", departments, "All departments"); fillSelect("finance-department", departments, "All departments");
  fillSelect("legal-document", records.filter((doc) => /^(legal|legal\s*&\s*compliance)$/i.test(doc.department || "") || doc.document_type === "legislative-research"), "No authorized agreement", (doc) => doc.document_id, (doc) => `${doc.filename} · ${doc.project || "unassigned"}`); updateLegalVersions();
}
function renderDocs(records = documents) {
  const filter = $("doc-filter").value.toLowerCase();
  const department = $("department-filter")?.value || "";
  const sort = $("document-sort").value;
  const filtered = records.filter((doc) => (!filter || String(doc.filename || "").toLowerCase().includes(filter)) && (!department || doc.department === department)).sort((a, b) => String(a[sort === "filename" ? "filename" : sort] || "").localeCompare(String(b[sort === "filename" ? "filename" : sort] || "")));
  $("library-count").textContent = `${filtered.length} of ${records.length} matching source${filtered.length === 1 ? "" : "s"}`;
  const body = $("documents"); body.replaceChildren();
  if (!filtered.length) { const row = node("tr"); const cell = node("td", "No sources match this filter.", "empty-cell"); cell.colSpan = 5; row.append(cell); body.append(row); return; }
  filtered.forEach((doc) => { const row = node("tr"); [doc.filename, doc.department || "Unassigned", doc.active_version_id || "Unavailable", doc.access_policy || "public"].forEach((value) => row.append(node("td", value))); const cell = node("td"); const inspect = node("button", "Inspect", "table-action"); inspect.type = "button"; inspect.addEventListener("click", () => { $("detail-doc").value = doc.document_id; showView("details"); $("load-detail").click(); }); cell.append(inspect); row.append(cell); body.append(row); });
}
function renderRecent(records) { const target = $("recent-documents"); target.replaceChildren(); records.slice(0, 4).forEach((doc) => { const row = node("div", "", "compact-row"); row.append(node("strong", doc.filename)); row.append(node("small", doc.project || "Unassigned")); target.append(row); }); if (!records.length) target.append(node("div", "No documents in this workspace yet.", "empty-state")); }
function renderEmpty(target, icon, title, message) { target.replaceChildren(); const state = node("div", "", "empty-state"); state.append(node("span", icon, "empty-mark"), node("h2", title), node("p", message)); target.append(state); }
function renderEvidence(target, results) { target.replaceChildren(); results.forEach((item, index) => { const card = node("article", "", "evidence-card"); const meta = node("div", "", "evidence-meta"); meta.append(node("span", `Rank ${index + 1} · ${item.source?.filename || item.document_id}`), node("span", `score ${item.score}`, "score")); const title = node("h3", `${item.document_id} · ${item.source?.location || item.source?.page || item.source?.sheet_name || "source reference"}`); const passage = node("p", item.text); const inspect = node("button", "Inspect source", "table-action"); inspect.type = "button"; inspect.addEventListener("click", () => { $("detail-doc").value = item.document_id; showView("details"); $("load-detail").click(); }); card.append(meta, title, passage, inspect); target.append(card); }); }
function ensureMetric(id, label, value, detail) { let card = $(id)?.closest(".metric-card"); if (!card) { card = node("article", "", "metric-card"); card.append(node("span", label, "metric-label"), node("strong", value, "",), node("small", detail)); card.querySelector("strong").id = id; $("overview-health").closest(".metric-card").after(card); } else { $(id).textContent = value; } }
async function loadOverview() { try { const [health, docs, overview] = await Promise.all([api("/health"), api("/v1/documents"), api("/v1/overview")]); documents = docs.documents; overviewData = overview; ensureMetric("version-count", "Active versions", overview.versions, "Persisted document lineage"); ensureMetric("chunk-count", "Evidence chunks", overview.active_chunks, "Authorized active evidence"); ensureMetric("job-count", "Processing jobs", overview.jobs, "Persisted operational jobs"); $("api-state").textContent = "API online"; $("sidebar-status").textContent = "Runtime ready"; $("overview-health").textContent = health.status; $("doc-count").textContent = overview.documents; $("freshness").textContent = `Updated ${new Intl.DateTimeFormat([], { hour: "numeric", minute: "2-digit" }).format(new Date(overview.refreshed_at))}`; renderDocs(); renderRecent(documents); await Promise.all([loadProjects(), loadWorkspaces()]); openOnboarding(); } catch (error) { $("api-state").textContent = "API unavailable"; $("sidebar-status").textContent = "Runtime unavailable"; $("overview-health").textContent = "Unavailable"; setStatus($("library-status"), error.message, true); } }
async function loadSystem() { try { const [ready, build, overview, models] = await Promise.all([api("/readiness"), api("/build-info"), api("/v1/overview"), api("/v1/models")]); const lines = [`Product: ${build.product}`, `Version: ${build.version}`, `Source revision: ${build.commit}`, `API readiness: ${ready.ready ? "ready" : "not ready"}`, `Indexed documents: ${overview.documents}`, `Active evidence chunks: ${overview.active_chunks}`, `Processing jobs: ${overview.processing_jobs}`, `Failed jobs: ${overview.failed_jobs}`, "Write access: server-enforced"]; $("system-result").textContent = lines.join("\n"); let target = $("model-readiness"); if (!target) { target = node("div", "", "model-readiness"); target.id = "model-readiness"; $("system-result").after(target); } target.replaceChildren(node("h3", "Local model readiness")); (models.models || []).forEach((info) => { const row = node("div", "", "model-readiness-row"); row.append(node("strong", info.purpose), node("span", info.available ? `Ready: ${info.model_id}` : `Unavailable: ${info.model_id}`), node("small", info.available ? `${info.size_bytes ? Math.round(info.size_bytes / 1048576) + " MB" : "Installed locally"}; no document leaves this application.` : "Install and verify this model explicitly before enabling the mode.")); target.append(row); }); target.append(node("p", models.installation || "Models are user-managed and are never downloaded automatically.", "field-help")); } catch (error) { $("system-result").textContent = error.message; } }
function initUpdatePreferences() { const channel = $("update-channel"); const automatic = $("update-auto"); const facts = node("div", "", "update-facts"); [["Installed version", "installed-version", "Loading…"], ["Available version", "available-version", "Unavailable"], ["Last successful check", "last-update-check", "Never"], ["Verification", "update-verification", "Not checked"]].forEach(([label, id, value]) => { const item = node("div", "", "update-fact"); item.append(node("span", label), node("strong", value)); item.lastChild.id = id; facts.append(item); }); $("update-status").closest(".update-status-panel").after(facts); let savedChannel = ""; let savedAutomatic = "true"; try { savedChannel = localStorage.getItem("provenyxis-update-channel") || ""; savedAutomatic = localStorage.getItem("provenyxis-update-auto") || "true"; } catch {} updateChannelExplicit = Boolean(savedChannel); channel.value = savedChannel || "preview"; automatic.checked = savedAutomatic !== "false"; channel.addEventListener("change", () => { updateChannelExplicit = true; try { localStorage.setItem("provenyxis-update-channel", channel.value); } catch {} }); automatic.addEventListener("change", () => { try { localStorage.setItem("provenyxis-update-auto", String(automatic.checked)); } catch {} }); $("check-updates").addEventListener("click", checkForUpdates); if (automatic.checked) checkForUpdates(); }
async function checkForUpdates() { const status = $("update-status"); status.textContent = "Checking configured release feed…"; $("update-verification").textContent = "Checking"; try { const data = await api("/v1/updates/check"); $("installed-version").textContent = data.current_version || "See system readiness"; if (!updateChannelExplicit && data.channel) $("update-channel").value = data.channel; if (!data.enabled) { status.textContent = "No update feed is configured for this runtime."; $("update-verification").textContent = "No feed"; return; } if (data.status === "error") { status.textContent = `Update check failed: ${data.detail}`; $("update-verification").textContent = "Failed"; return; } $("available-version").textContent = data.version || "Current"; $("last-update-check").textContent = new Date().toLocaleString(); $("update-verification").textContent = data.signature_verified ? "Verified metadata" : data.signed ? "Unverified signature" : "Unsigned preview metadata"; status.textContent = data.available ? `Version ${data.version} is available; download and install remain manual.` : "You are running the latest release for this channel."; } catch (error) { status.textContent = `Update check failed: ${error.message}`; $("update-verification").textContent = "Failed"; } }
function closeProjectMenu() { const menu = $("project-menu-popover"); if (menu) { menu.hidden = true; $("project-menu-button").setAttribute("aria-expanded", "false"); } }
async function saveProjectSnapshot(saveAs = false) {
  const suggested = `provenyxis-${new Date().toISOString().replace(/[:.]/g, "-")}.pvp`;
  const chosen = saveAs ? await askText("Save project as", "Project filename", suggested) : suggested;
  if (!chosen) return;
  const filename = chosen.toLowerCase().endsWith(".pvp") ? chosen : `${chosen}.pvp`;
  const data = await api("/v1/project/save", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ filename }) });
  $("project-status").textContent = `Saved ${data.filename} inside the local recovery area.`;
}
async function exportProjectSnapshot() {
  const filename = `provenyxis-export-${new Date().toISOString().replace(/[:.]/g, "-")}.pvp`;
  const response = await fetch("/v1/project/export", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ filename }) });
  if (!response.ok) throw Error((await response.text()) || "Project export failed");
  const blob = await response.blob(); const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = filename; link.click(); URL.revokeObjectURL(link.href);
  $("project-status").textContent = `Exported ${filename}.`;
}
async function openProjectFile(file) {
  if (!file) return;
  const response = await fetch("/v1/project/open", { method: "POST", headers: { "content-type": "application/octet-stream", "x-filename": file.name }, body: await file.arrayBuffer() });
  if (!response.ok) throw Error((await response.text()) || "Project file could not be opened");
  window.location.reload();
}
async function recoverDraft() {
  const data = await api("/v1/project/recoveries");
  if (!data.projects.length) { $("project-status").textContent = "No recoverable drafts are available."; return; }
  const choice = await askText("Recover draft", "Enter the recovery filename", data.projects[0].filename);
  if (!choice) return;
  await api(`/v1/project/recover/${encodeURIComponent(choice)}`, { method: "POST" });
  window.location.reload();
}
$("project-menu-button").addEventListener("click", (event) => { event.stopPropagation(); const menu = $("project-menu-popover"); menu.hidden = !menu.hidden; $("project-menu-button").setAttribute("aria-expanded", String(!menu.hidden)); });
$("project-menu-popover").addEventListener("click", (event) => event.stopPropagation());
document.addEventListener("pointerdown", (event) => { if (!event.target.closest(".project-menu")) closeProjectMenu(); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeProjectMenu(); });
document.querySelectorAll("[data-project-action]").forEach((button) => button.addEventListener("click", async () => {
  closeProjectMenu();
  try {
    const action = button.dataset.projectAction;
    if (action === "save") await saveProjectSnapshot(false);
    if (action === "save-as") await saveProjectSnapshot(true);
    if (action === "export") await exportProjectSnapshot();
    if (action === "open") $("project-open-file").click();
    if (action === "recover") await recoverDraft();
    if (action === "rename") { const active = workspaceItems.find((item) => item.active); if (active) { const name = await askText("Rename workspace", "Workspace name", active.name); if (name) { await api(`/v1/workspaces/${encodeURIComponent(active.id)}`, { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ name }) }); await loadWorkspaces(); $("project-status").textContent = "Workspace renamed. Stable identity was preserved."; } } }
  } catch (error) { $("project-status").textContent = error.message; }
}));
$("project-open-file").addEventListener("change", async (event) => { try { await openProjectFile(event.target.files[0]); } catch (error) { $("project-status").textContent = error.message; } finally { event.target.value = ""; } });
$("refresh-docs").addEventListener("click", async () => { try { const data = await api("/v1/documents"); documents = data.documents; await loadProjects(); renderDocs(); setStatus($("library-status"), `${documents.length} source(s) loaded`); } catch (error) { setStatus($("library-status"), error.message, true); } });
function closeWorkspacePopover() { const popover = $("workspace-popover"); if (popover) { popover.hidden = true; $("workspace-button").setAttribute("aria-expanded", "false"); } }
$("workspace-button").addEventListener("click", (event) => { event.stopPropagation(); const popover = $("workspace-popover"); popover.hidden = !popover.hidden; $("workspace-button").setAttribute("aria-expanded", String(!popover.hidden)); if (!popover.hidden) { const first = popover.querySelector(".workspace-menu-item"); first?.focus(); } });
$("close-workspace-popover").addEventListener("click", closeWorkspacePopover);
$("new-workspace-action").addEventListener("click", () => { $("workspace-create-form").hidden = false; $("popover-workspace-name").focus(); });
$("save-popover-workspace").addEventListener("click", async () => { const name = $("popover-workspace-name").value.trim(); if (!name) return setStatus($("workspace-popover-status"), "Enter a workspace name.", true); try { await api("/v1/workspaces", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ name }) }); $("popover-workspace-name").value = ""; $("workspace-create-form").hidden = true; await loadWorkspaces(); setStatus($("workspace-popover-status"), `${name} created. Choose it when ready.`); } catch (error) { setStatus($("workspace-popover-status"), error.message, true); } });
$("replay-onboarding").addEventListener("click", () => openOnboarding(true));
$("onboarding-next").addEventListener("click", async () => { if (onboardingStep === onboardingSteps.length - 1) return finishOnboarding(); onboardingStep += 1; await renderOnboarding(); });
$("onboarding-back").addEventListener("click", () => { onboardingStep = Math.max(0, onboardingStep - 1); renderOnboarding(); });
$("onboarding-skip").addEventListener("click", finishOnboarding);
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !$("onboarding-tour").hidden) finishOnboarding(); });
window.addEventListener("resize", () => { settleGuideScroll(); positionOnboarding(); }); window.addEventListener("scroll", () => { if ($("onboarding-tour") && !$("onboarding-tour").hidden && ["processing", "system"].includes(onboardingSteps[onboardingStep]?.view)) settleGuideScroll(); positionOnboarding(); }, { passive: true });
["doc-filter", "department-filter", "document-sort"].forEach((id) => $(id)?.addEventListener("input", () => renderDocs()));
$("file-upload").multiple = true;
$("upload-document").addEventListener("click", async () => { const files = [...$("file-upload").files]; if (!files.length) return setStatus($("library-status"), "Choose one or more supported documents first.", true); const oversized = files.find((file) => file.size > 10_000_000); if (oversized) return setStatus($("library-status"), `${oversized.name} exceeds the 10 MB upload limit.`, true); $("upload-document").disabled = true; let completed = 0; try { for (const file of files) { setStatus($("library-status"), `Importing ${completed + 1} of ${files.length}: ${file.name}`); await api("/v1/documents", { method: "POST", headers: { "content-type": "application/octet-stream", "x-filename": file.name }, body: await file.arrayBuffer() }); completed += 1; } setStatus($("library-status"), `${completed} source(s) imported into this workspace`); await loadOverview(); } catch (error) { setStatus($("library-status"), `${completed} of ${files.length} imported. ${error.message}`, true); } finally { $("upload-document").disabled = false; } });
$("create-department")?.addEventListener("click", async () => { const name = $("new-department-name").value.trim(); if (!name) return setStatus($("department-status"), "Enter a department name.", true); try { await api("/v1/departments", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ name }) }); $("new-department-name").value = ""; await loadProjects(); setStatus($("department-status"), `${name} department created`); } catch (error) { setStatus($("department-status"), error.message, true); } });
async function loadRetrievalCapabilities() { try { const data = await api("/v1/retrieval-capabilities"); retrievalCapabilities = data.modes || {}; Object.entries(retrievalCapabilities).forEach(([mode, info]) => { const option = $("mode").querySelector(`option[value="${mode}"]`); if (option) { option.disabled = !info.available; if (!info.available) option.textContent += " · unavailable"; option.title = info.description; } }); $("retrieval-scope").textContent = "Scope: all authorized documents in the active workspace."; } catch { $("retrieval-scope").textContent = "Scope and mode availability could not be loaded."; } }
$("search").addEventListener("click", async () => { const query = $("query").value.trim(); const mode = $("mode").value; if (!query) return setStatus($("search-status"), "Enter a question about indexed documents.", true); if (retrievalCapabilities[mode] && !retrievalCapabilities[mode].available) return setStatus($("search-status"), `${mode} is unavailable until its local model is configured.`, true); setStatus($("search-status"), "Searching authorized evidence…"); $("results").replaceChildren(); try { const data = await api("/v1/retrieve", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ query, mode, top_k: 5 }) }); renderEvidence($("results"), data.results); setStatus($("search-status"), `${data.results.length} result(s) · ${data.mode}`); if (!data.results.length) renderEmpty($("results"), "⌕", "No sufficient evidence", "No authorized source supports this question. Try another query or scope."); } catch (error) { setStatus($("search-status"), error.message, true); } });
$("calculate").addEventListener("click", async () => { try { const department = $("finance-department").value || null; const data = await api("/v1/finance/analyze", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ project: null, department }) }); const budget = data.facts?.budget?.[0]?.value || "unavailable"; const actual = data.facts?.actual?.[0]?.value || "unavailable"; const comparison = data.budget_comparisons?.[0]; const comparisonText = comparison ? `FY 2025 enacted: ${comparison.fy2025_enacted}M; FY 2026 requested: ${comparison.fy2026_requested}M; decrease: ${comparison.decrease}M (${comparison.decrease_percent}%).` : "Budget-authority comparison unavailable."; const sourceText = [...Object.values(data.facts || {}).flat(), ...(data.budget_comparisons || [])].map((fact) => fact.source?.filename || fact.document_id).filter(Boolean); setStatus($("finance-result"), `${comparisonText} Budget: ${budget}; Actual expenditure: ${actual}. Sources: ${[...new Set(sourceText)].join(", ") || "none"}. ${data.warnings?.join(" ") || "Human review required."}`, Boolean(data.warnings?.length && !comparison)); } catch (error) { setStatus($("finance-result"), error.message, true); } });
$("legal-document").addEventListener("change", updateLegalVersions);
$("compare").addEventListener("click", async () => { try { const documentId = $("legal-document").value; const previous = $("legal-previous").value; const current = $("legal-current").value; if (!documentId || !previous || !current || previous === current) throw Error("Select an authorized agreement and two different indexed versions."); const data = await api("/v1/legal/analyze", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ document_id: documentId, previous_version_id: previous, current_version_id: current }) }); const added = data.added.map((item) => `${item.text} [${item.source?.filename || item.chunk_id}]`).join(" | ") || "none"; const removed = data.removed.map((item) => `${item.text} [${item.source?.filename || item.chunk_id}]`).join(" | ") || "none"; setStatus($("legal-result"), `Added: ${added}; Removed: ${removed}. ${data.interpretation}`); } catch (error) { setStatus($("legal-result"), error.message, true); } });
$("load-detail").addEventListener("click", async () => { try { const data = await api(`/v1/documents/${encodeURIComponent($("detail-doc").value)}`); const target = $("detail-result"); target.replaceChildren(); const heading = node("h3", data.filename); target.append(heading, node("p", `Document ${data.document_id} · ${data.department} · ${data.project} · access ${data.access_policy}`)); const versions = node("div", "", "evidence-stack"); data.versions.forEach((version) => { const card = node("article", "", "evidence-card"); card.append(node("div", `Version ${version.version_id} · ${version.status}`, "evidence-meta"), node("p", `Hash ${version.content_hash} · ${version.metadata?.metadata?.method || "extraction metadata available"}`)); versions.append(card); }); target.append(node("h4", "Versions"), versions, node("p", `${data.chunks.length} active evidence chunk(s) available for inspection.`)); } catch (error) { $("detail-result").textContent = error.message; } });
$("load-extraction").addEventListener("click", async () => { try { const data = await api(`/v1/documents/${encodeURIComponent($("extract-doc").value)}/extraction`); const target = $("extraction-result"); target.replaceChildren(); if (!data.chunks.length) { renderEmpty(target, "▥", "No active extraction", "This document has no active evidence chunks for the current authorization scope."); return; } data.chunks.forEach((chunk) => { const card = node("article", "", "evidence-card"); const meta = node("div", "", "evidence-meta"); meta.append(node("span", chunk.chunk_id), node("span", `${chunk.version_id} · ${chunk.source?.extraction_method || "extraction method unavailable"}`)); card.append(meta, node("p", chunk.text), node("small", `Source: ${chunk.source?.filename || "unavailable"}`)); target.append(card); }); } catch (error) { $("extraction-result").textContent = error.message; } });
$("load-versions").addEventListener("click", async () => { try { const data = await api(`/v1/documents/${encodeURIComponent($("version-doc").value)}/versions`); const target = $("versions-result"); target.replaceChildren(); [...data.versions].sort((a, b) => a.created_at.localeCompare(b.created_at)).forEach((version) => { const card = node("article", "", "evidence-card"); card.append(node("div", `${version.active ? "Active · " : ""}Version ${version.version_id}`, "evidence-meta"), node("p", `${version.status} · created ${version.created_at} · content hash ${version.content_hash}`)); target.append(card); }); if (!data.versions.length) renderEmpty(target, "↺", "No version history", "This document has no persisted versions in the authorized scope."); } catch (error) { $("versions-result").textContent = error.message; } });
async function loadJobs() {
  try {
    const data = await api("/v1/jobs");
    const target = $("jobs-result");
    target.replaceChildren();
    if (!data.jobs.length) { renderEmpty(target, "✓", "No processing activity", "Import a source document to see extraction and indexing records here."); return; }
    data.jobs.forEach((job) => {
      const row = node("div", "", "job-row");
      const documentName = job.document_name || job.document_id || "Unknown document";
      const duration = job.submitted_at && job.completed_at ? `duration ${Math.max(0, Math.round((Date.parse(job.completed_at) - Date.parse(job.submitted_at)) / 1000))}s` : "duration unavailable";
      const timestamps = [job.submitted_at && `submitted ${job.submitted_at}`, job.started_at && `started ${job.started_at}`, job.completed_at && `completed ${job.completed_at}`].filter(Boolean);
      const detail = [job.document_type, job.stage || job.status, job.extraction_method, duration, ...timestamps, job.error].filter(Boolean).join(" · ");
      row.append(node("strong", documentName), node("span", job.status), node("small", detail));
      target.append(row);
    });
const projectRenameAction = document.querySelector('[data-project-action="rename"]');
if (projectRenameAction) projectRenameAction.textContent = "Rename project or workspace";
  } catch (error) { $("jobs-result").textContent = error.message; }
}
function startJobsPolling() { stopJobsPolling(); loadJobs(); jobsPoller = window.setInterval(loadJobs, 2500); }
function stopJobsPolling() { if (jobsPoller !== null) { window.clearInterval(jobsPoller); jobsPoller = null; } }
$("load-benchmarks").addEventListener("click", async () => { try { const data = await api("/v1/benchmarks"); const target = $("benchmark-result"); target.replaceChildren(); if (!data.artifacts.length) { renderEmpty(target, "↗", "No persisted benchmark artifacts", data.message); return; } data.artifacts.forEach((artifact) => { const card = node("article", "", "benchmark-card"); const meta = node("div", "", "evidence-meta"); meta.append(node("span", artifact.status || "unknown"), node("span", artifact.dataset || artifact.path)); card.append(meta, node("h3", artifact.name)); if (artifact.cases !== undefined && artifact.cases !== null) card.append(node("p", `Cases: ${artifact.cases}${artifact.elapsed_seconds ? ` · ${artifact.elapsed_seconds}s` : ""}`)); const summary = artifact.summary || {}; Object.entries(summary).forEach(([name, values]) => { const metrics = values.metrics || values; card.append(node("p", `${name}: ${metrics.recall ?? "Unavailable"} recall · ${metrics.mrr ?? "Unavailable"} MRR · ${values.completed ?? "Unavailable"} completed`)); }); target.append(card); }); } catch (error) { $("benchmark-result").textContent = error.message; } });
async function loadAboutIdentity() { try { const data = await api("/build-info"); $("about-version").textContent = data.version || "unknown"; const source = $("about-source"); const commit = String(data.commit || ""); if (commit) { source.textContent = commit; if (/^[0-9a-f]{40}$/i.test(commit) && source.tagName === "A") source.setAttribute("href", `https://github.com/itsmyfacade/PROVENYXIS/tree/${commit}`); } else source.textContent = "Unavailable"; } catch { $("about-version").textContent = "Unavailable"; $("about-source").textContent = "Unavailable"; } }
function replayCredits() { const roll = document.querySelector("#about .credits-roll"); if (!roll) return; roll.classList.remove("credits-paused"); roll.style.animation = "none"; void roll.offsetWidth; roll.style.animation = ""; }
function initCredits() { const about = document.querySelector("#about .about-credits"); if (!about || $("credits-pause")) return; const controls = about.querySelector(".credits-controls"); const pause = node("button", "Pause credits", "secondary-button"); pause.id = "credits-pause"; pause.type = "button"; const replay = node("button", "Replay credits", "text-button"); replay.id = "credits-replay"; replay.type = "button"; controls.append(pause, replay); const roll = about.querySelector(".credits-roll"); const setPaused = (paused) => { if (roll) roll.classList.toggle("credits-paused", paused); pause.textContent = paused ? "Resume credits" : "Pause credits"; }; pause.addEventListener("click", () => setPaused(!roll?.classList.contains("credits-paused"))); replay.addEventListener("click", () => { replayCredits(); setPaused(false); }); }
initTheme(); normalizeDocumentToolbar(); initUpdatePreferences(); addWorkbenchLinks(); wireNavigation(); initCredits(); loadOverview(); loadSystem(); loadRetrievalCapabilities(); loadAboutIdentity(); if (window.location.hash.slice(1) && (views.has(window.location.hash.slice(1)) || viewAliases[window.location.hash.slice(1)])) showView(window.location.hash.slice(1));
