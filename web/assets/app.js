"use strict";

const state = { report: null, snapshot: null, visibleAssets: [], toastTimer: null, customData: false };
const $ = (id) => document.getElementById(id);
const svgNS = "http://www.w3.org/2000/svg";
const format = (value) => Number(value).toFixed(1);
const bandClass = (band) => `band-${band}`;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove("visible"), 3000);
}

function svg(tag, attrs = {}) {
  const node = document.createElementNS(svgNS, tag);
  Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, String(value)));
  return node;
}

async function loadData() {
  state.customData = false;
  const [analysisResponse, snapshotResponse] = await Promise.all([
    fetch("/api/v1/analysis", { headers: { Accept: "application/json" } }),
    fetch("/api/v1/snapshot", { headers: { Accept: "application/json" } })
  ]);
  if (!analysisResponse.ok || !snapshotResponse.ok) throw new Error("The analysis service did not respond successfully.");
  state.report = await analysisResponse.json();
  state.snapshot = await snapshotResponse.json();
  render();
  $("model-status").textContent = "Model online · deterministic analysis";
}

function render() {
  renderMetrics();
  renderSignals();
  renderQuality();
  renderGraph();
  populateScenarioAssets();
  renderRegister();
}

function renderMetrics() {
  const summary = state.report.summary;
  $("metric-assets").textContent = summary.asset_count;
  $("metric-links").textContent = summary.dependency_count;
  $("metric-high").textContent = summary.high_risk_count;
  $("metric-resilience").innerHTML = "";
  $("metric-resilience").append(document.createTextNode(format(summary.resilience_index)));
  const suffix = element("em", "", "/100");
  $("metric-resilience").append(suffix);
  $("signal-count").textContent = state.snapshot.signals.length;
}

function renderSignals() {
  const host = $("signal-list");
  host.replaceChildren();
  const assets = new Map(state.report.assets.map((item) => [item.id, item]));
  const statusLabels = { open: "OPEN", monitoring: "MONITORING", mitigated: "MITIGATED" };
  const signals = [...state.snapshot.signals].sort((a, b) => {
    const left = assets.get(a.asset_id)?.score || 0;
    const right = assets.get(b.asset_id)?.score || 0;
    return right - left;
  });
  signals.forEach((signal) => {
    const row = element("button", "signal-row");
    row.type = "button";
    row.addEventListener("click", () => openAsset(signal.asset_id));
    const top = element("span", "signal-top");
    top.append(element("strong", "", signal.title));
    top.append(element("small", "signal-score", format(assets.get(signal.asset_id)?.score || 0)));
    const bottom = element("span", "signal-bottom");
    bottom.append(element("span", "signal-asset", assets.get(signal.asset_id)?.name || signal.asset_id));
    const status = element("span", `signal-status status-${signal.status}`, statusLabels[signal.status] || signal.status);
    bottom.append(status);
    row.append(top, bottom);
    host.append(row);
  });
}


function renderQuality() {
  const quality = state.report.quality;
  if (!quality) {
    $("quality-findings").replaceChildren(element("p", "error-state", "Quality diagnostics are unavailable."));
    return;
  }
  const metrics = quality.metrics;
  $("quality-dependency-coverage").textContent = format(metrics.dependency_coverage_pct) + "%";
  $("quality-signal-coverage").textContent = format(metrics.signal_coverage_pct) + "%";
  $("quality-components").textContent = metrics.weakly_connected_component_count;
  $("quality-concentrated").textContent = metrics.concentrated_provider_count;
  const findings = quality.findings || [];
  $("quality-finding-count").textContent = findings.length;
  const host = $("quality-findings");
  host.replaceChildren();
  if (!findings.length) {
    host.append(element("p", "quality-empty", "No topology or observation-quality findings were raised."));
    return;
  }
  findings.slice(0, 6).forEach((finding) => {
    const row = element("article", "quality-finding severity-" + finding.severity);
    row.append(element("strong", "", finding.code.replaceAll("_", " ")));
    row.append(element("p", "", finding.message));
    const count = finding.affected_asset_ids?.length || 0;
    row.append(element("small", "", count + " affected asset" + (count === 1 ? "" : "s")));
    host.append(row);
  });
  if (findings.length > 6) {
    host.append(element("p", "quality-note", (findings.length - 6) + " additional findings are available from the analysis API."));
  }
}

function renderGraph() {
  const map = $("network-map");
  map.replaceChildren();
  const assets = state.report.assets;
  const edges = state.report.dependencies;
  if (!assets.length) { $("network-empty").hidden = false; return; }
  $("network-empty").hidden = true;
  const positions = new Map();
  const centerX = 380, centerY = 192, rx = 270, ry = 137;
  assets.forEach((asset, index) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * index / assets.length);
    positions.set(asset.id, { x: centerX + rx * Math.cos(angle), y: centerY + ry * Math.sin(angle) });
  });
  const defs = svg("defs");
  const marker = svg("marker", { id: "arrowhead", markerWidth: 7, markerHeight: 7, refX: 5, refY: 3, orient: "auto" });
  marker.append(svg("path", { d: "M0 0 L6 3 L0 6", fill: "none", stroke: "#75819a", "stroke-width": 1 }));
  defs.append(marker); map.append(defs);
  const lines = svg("g", { class: "graph-edges" });
  edges.forEach((edge) => {
    const source = positions.get(edge.source), target = positions.get(edge.target);
    if (!source || !target) return;
    lines.append(svg("line", { x1: target.x, y1: target.y, x2: source.x, y2: source.y,
      "stroke-width": 1 + edge.strength * 1.6, "marker-end": "url(#arrowhead)", opacity: .45 }));
  });
  map.append(lines);
  const nodes = svg("g", { class: "graph-nodes" });
  assets.forEach((asset) => {
    const pos = positions.get(asset.id);
    const group = svg("g", { class: "graph-node", tabindex: 0, role: "button",
      "aria-label": `${asset.name}, risk ${format(asset.score)}` });
    group.append(svg("circle", { cx: pos.x, cy: pos.y, r: 24, class: "node-halo" }));
    group.append(svg("circle", { cx: pos.x, cy: pos.y, r: 17, class: `node-core ${bandClass(asset.band)}` }));
    group.append(svg("text", { x: pos.x, y: pos.y + 4, "text-anchor": "middle", class: "node-score" }));
    group.lastChild.textContent = Math.round(asset.score);
    const label = svg("text", { x: pos.x, y: pos.y + 39, "text-anchor": "middle", class: "node-label" });
    const name = asset.name.length > 19 ? asset.name.slice(0, 18) + "…" : asset.name;
    label.textContent = name;
    group.append(label);
    group.addEventListener("click", () => openAsset(asset.id));
    group.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openAsset(asset.id); }
    });
    nodes.append(group);
  });
  map.append(nodes);
  $("network-node-count").textContent = assets.length;
  $("network-edge-count").textContent = edges.length;
}

function renderRegister() {
  const query = $("asset-search").value.trim().toLowerCase();
  const band = $("band-filter").value;
  const rows = state.report.assets.filter((asset) => {
    const matchesText = `${asset.name} ${asset.sector}`.toLowerCase().includes(query);
    return matchesText && (band === "all" || asset.band === band);
  });
  state.visibleAssets = rows;
  const body = $("asset-rows");
  body.replaceChildren();
  rows.forEach((asset) => {
    const tr = element("tr", "asset-row");
    const identity = element("td");
    const name = element("strong", "asset-name", asset.name);
    const sector = element("small", "asset-sector", asset.sector);
    identity.append(name, sector);
    const score = element("td");
    const scoreWrap = element("div", "score-cell");
    scoreWrap.append(element("strong", "", format(asset.score)));
    const bar = element("span", "score-track");
    const width = Math.max(0, Math.min(100, Math.round(asset.score / 5) * 5));
    const fill = element("i", `${bandClass(asset.band)} width-${width}`);
    bar.append(fill); scoreWrap.append(bar); score.append(scoreWrap);
    const level = element("td");
    level.append(element("span", `band-pill ${bandClass(asset.band)}`, asset.band.toUpperCase()));
    const criticality = element("td", "criticality", `${asset.criticality} / 5`);
    const dependents = element("td", "", asset.dependent_count);
    const radius = element("td", "", asset.blast_radius);
    tr.append(identity, score, level, criticality, dependents, radius);
    tr.tabIndex = 0;
    tr.setAttribute("role", "button");
    tr.setAttribute("aria-label", `Inspect ${asset.name}`);
    tr.addEventListener("click", () => openAsset(asset.id));
    tr.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openAsset(asset.id); }
    });
    body.append(tr);
  });
  if (!rows.length) {
    const tr = element("tr");
    const td = element("td", "loading-row", "No assets match the selected filters.");
    td.colSpan = 6; tr.append(td); body.append(tr);
  }
  $("register-count").textContent = `Showing ${rows.length} of ${state.report.assets.length} assets`;
}

async function openAsset(assetId) {
  const asset = state.report.assets.find((item) => item.id === assetId);
  if (!asset) return;
  const detail = $("asset-detail");
  detail.replaceChildren();
  detail.append(element("p", "eyebrow", "ASSET INTELLIGENCE / PROFILE"));
  detail.append(element("h2", "", asset.name));
  detail.append(element("p", "dialog-copy", asset.description || "No description supplied."));
  const stats = element("div", "detail-stats");
  [["Risk score", format(asset.score)], ["Criticality", `${asset.criticality} / 5`],
   ["Downstream reach", asset.blast_radius], ["Centrality", format(asset.centrality_score)]].forEach(([label, value]) => {
    const tile = element("div", "detail-stat");
    tile.append(element("small", "", label), element("strong", "", value)); stats.append(tile);
  });
  detail.append(stats);
  const profile = state.snapshot.assets.find((item) => item.id === assetId);
  const signals = state.snapshot.signals.filter((item) => item.asset_id === assetId);
  detail.append(element("h3", "detail-heading", "Risk observations"));
  if (signals.length) {
    const list = element("ul", "detail-list");
    signals.forEach((item) => list.append(element("li", "", `${item.title} · ${item.status} · confidence ${Math.round(item.confidence * 100)}%`)));
    detail.append(list);
  } else detail.append(element("p", "muted", "No risk signals recorded."));
  const related = state.report.dependencies.filter((edge) => edge.source === assetId || edge.target === assetId);
  detail.append(element("h3", "detail-heading", "Direct dependency links"));
  const linkList = element("ul", "detail-list");
  related.forEach((edge) => linkList.append(element("li", "", `${edge.source_name} requires ${edge.target_name} · strength ${Math.round(edge.strength * 100)}%`)));
  if (!related.length) linkList.append(element("li", "", "No direct links recorded."));
  detail.append(linkList);
  if (profile?.exposed) detail.append(element("p", "exposure-flag", "Externally exposed in the current dataset"));
  const impactHeading = element("h3", "detail-heading", "Explainable downstream blast radius");
  const impactList = element("div", "blast-path-list", "Calculating dependency paths…");
  detail.append(impactHeading, impactList);
  detail.dataset.assetId = assetId;
  $("asset-dialog").showModal();
  try {
    const response = await fetch("/api/v1/analysis/blast-radius", {
      method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ asset_id: assetId, snapshot: state.snapshot, min_strength: 0.05 })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Blast-radius analysis failed.");
    if (detail.dataset.assetId !== assetId) return;
    impactList.replaceChildren();
    if (!data.impacted_assets.length) {
      impactList.append(element("p", "muted", "No dependent services meet the path-strength threshold."));
    }
    data.impacted_assets.slice(0, 8).forEach((item) => {
      const row = element("div", "blast-path-row");
      const copy = element("div", "blast-path-copy");
      copy.append(element("strong", "", item.name));
      copy.append(element("small", "", item.path.map((step) => step.name).join(" → ")));
      row.append(copy, element("span", "blast-path-score", `${Math.round(item.path_strength * 100)}% path`));
      impactList.append(row);
    });
    if (data.impacted_asset_count > 8) {
      impactList.append(element("p", "muted", `${data.impacted_asset_count - 8} additional dependent services not shown.`));
    }
  } catch (error) {
    impactList.replaceChildren(element("p", "error-state", error.message));
  }
}

async function runScenario(event) {
  event.preventDefault();
  const button = $("scenario-form").querySelector("button[type=submit]");
  const selected = Array.from($("scenario-assets").selectedOptions).map((option) => option.value);
  if (!selected.length) { showToast("Select at least one asset to disrupt."); return; }
  button.disabled = true; button.textContent = "Calculating cascade…";
  try {
    const severity = Number($("scenario-severity").value);
    const response = await fetch("/api/v1/scenarios/combined", {
      method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ snapshot: state.snapshot,
        disruptions: selected.map((asset_id) => ({ asset_id, severity })),
        note: $("scenario-note").value || "User-defined disruption scenario" })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Scenario could not be calculated.");
    renderScenario(data);
  } catch (error) { showToast(error.message); }
  finally { button.disabled = false; button.innerHTML = 'Run propagation model <span aria-hidden="true">→</span>'; }
}

function renderScenario(data) {
  $("scenario-caption").textContent = `${data.scenario.disruptions.map((item) => item.asset_name).join(" + ")} · multi-event severity`;
  const host = $("scenario-results"); host.replaceChildren();
  const delta = element("div", "scenario-delta");
  delta.append(element("small", "", "CHANGE IN SYSTEMIC RISK"),
    element("strong", data.risk_delta > 0 ? "delta-up" : "delta-flat", `${data.risk_delta > 0 ? "+" : ""}${format(data.risk_delta)} pts`),
    element("span", "", `Resilience ${data.resilience_delta > 0 ? "+" : ""}${format(data.resilience_delta)} pts`));
  host.append(delta);
  const affected = data.changes.filter((item) => item.delta > 0).slice(0, 5);
  host.append(element("h3", "detail-heading", `Most affected services · ${affected.length} shown`));
  if (!affected.length) host.append(element("p", "muted", "No propagated change under this scenario."));
  affected.forEach((item) => {
    const row = element("div", "impact-row");
    row.append(element("span", "", item.name), element("strong", "delta-up", `+${format(item.delta)}`));
    host.append(row);
  });
  showToast("Scenario calculation completed.");
}

function populateScenarioAssets() {
  const select = $("scenario-assets"); select.replaceChildren();
  state.report.assets.forEach((asset, index) => {
    const option = element("option", "", `${asset.name} · ${asset.sector}`);
    option.value = asset.id;
    option.selected = index === 0;
    select.append(option);
  });
}

async function importSnapshot(file) {
  if (!file) return;
  if (file.size > 5 * 1024 * 1024) { showToast("Snapshot file must be 5 MB or smaller."); return; }
  try {
    const parsed = JSON.parse(await file.text());
    const candidate = parsed && parsed.snapshot && parsed.analysis ? parsed.snapshot : parsed;
    const response = await fetch("/api/v1/analysis/custom", {
      method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(candidate)
    });
    const result = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(result.detail) ? result.detail.map((item) => item.msg).join("; ") : result.detail;
      throw new Error(detail || "Snapshot validation failed.");
    }
    state.snapshot = candidate;
    state.report = result;
    state.customData = true;
    render();
    $("environment-label").lastChild.textContent = " CUSTOM SNAPSHOT";
    showToast("Snapshot validated and analysed in memory.");
  } catch (error) {
    showToast(error instanceof SyntaxError ? "The selected file is not valid JSON." : error.message);
  } finally {
    $("snapshot-file").value = "";
  }
}


async function exportCsv() {
  const button = $("csv-export-button");
  button.disabled = true;
  button.textContent = "Preparing CSV…";
  try {
    const options = state.customData
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "text/csv" },
          body: JSON.stringify(state.snapshot)
        }
      : { headers: { Accept: "text/csv" } };
    const response = await fetch("/api/v1/exports/risk-register.csv", options);
    if (!response.ok) throw new Error("The CSV export could not be generated.");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = element("a");
    link.href = url;
    link.download = "cinder-risk-register.csv";
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    showToast("Risk register CSV downloaded.");
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Export CSV";
  }
}

function exportSnapshot() {
  const payload = { exported_at: new Date().toISOString(), model_version: "1.1.0",
    disclaimer: state.customData ? "User-supplied snapshot. Confirm provenance and authorisation before use." : "Synthetic demonstration data. Not an operational assessment.",
    snapshot: state.snapshot, analysis: state.report };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = element("a"); link.href = url; link.download = "cinder-analysis-export.json";
  document.body.append(link); link.click(); link.remove(); URL.revokeObjectURL(url);
  showToast("Analysis export downloaded.");
}

$("asset-search").addEventListener("input", renderRegister);
$("band-filter").addEventListener("change", renderRegister);
$("scenario-severity").addEventListener("input", () => {
  $("severity-value").textContent = `${$("scenario-severity").value} / 100`;
});
$("scenario-form").addEventListener("submit", runScenario);
$("export-button").addEventListener("click", exportSnapshot);
$("csv-export-button").addEventListener("click", exportCsv);
$("import-button").addEventListener("click", () => $("snapshot-file").click());
$("snapshot-file").addEventListener("change", (event) => importSnapshot(event.target.files?.[0]));

loadData().catch((error) => {
  $("model-status").textContent = "Service unavailable";
  $("signal-list").replaceChildren(element("p", "error-state", error.message));
  $("asset-rows").replaceChildren(element("tr", "", ""));
  showToast(error.message);
});
