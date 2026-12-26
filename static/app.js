const CHANNEL_COLORS = [
  "#2563eb", "#16a34a", "#d97706", "#9333ea",
  "#0891b2", "#db2777", "#65a30d", "#ea580c",
  "#4f46e5", "#0d9488", "#b91c1c", "#7c3aed"
];

const state = {
  nodes: [],
  edges: [],
  k: 3,
  mode: "move",
  selectedNodeId: null,
  dragNodeId: null,
  comparison: null,
  activeAlgo: "none",
  slSteps: [],
  slIndex: 0,
  slTimer: null,
  treeNodes: [],
  treeOrderLabels: [],
  treeFinalColors: {},
  treeIndex: 0,
  treeTimer: null,
};

const $ = (id) => document.getElementById(id);

function setActivePreset(name) {
  document.querySelectorAll(".preset-btn").forEach((btn) => {
    const isActive = btn.dataset.preset === name;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-pressed", isActive ? "true" : "false");
  });
}

function showAlert(msg, type = "info") {
  const banner = $("alertBanner");
  if (!msg) {
    banner.className = "alert hidden";
    banner.textContent = "";
    return;
  }
  banner.className = `alert ${type}`;
  banner.textContent = msg;
}

function getSvgPoint(svg, evt) {
  const rect = svg.getBoundingClientRect();
  return {
    x: Math.round(((evt.clientX - rect.left) / rect.width) * 800),
    y: Math.round(((evt.clientY - rect.top) / rect.height) * 500),
  };
}

function getNodeById(id) {
  return state.nodes.find((n) => n.id === id);
}

function hasEdge(a, b) {
  return state.edges.some(([u, v]) => (u === a && v === b) || (u === b && v === a));
}

function toggleEdge(a, b) {
  if (a === b) return;
  const idx = state.edges.findIndex(([u, v]) => (u === a && v === b) || (u === b && v === a));
  if (idx >= 0) {
    state.edges.splice(idx, 1);
  } else {
    state.edges.push([a, b]);
  }
  clearSolutions();
  refreshEditorUI();
}

function addNode(label, x, y) {
  let num = state.nodes.length + 1;
  while (getNodeById(`PA${num}`)) num += 1;
  const id = `PA${num}`;
  const cleanLabel = (label || "").trim() || id;
  state.nodes.push({
    id,
    label: cleanLabel,
    x: Math.max(35, Math.min(765, x ?? 120 + ((num - 1) % 6) * 110)),
    y: Math.max(35, Math.min(465, y ?? 110 + Math.floor((num - 1) / 6) * 100)),
  });
  clearSolutions();
  refreshEditorUI();
}

function deleteNode(id) {
  state.nodes = state.nodes.filter((n) => n.id !== id);
  state.edges = state.edges.filter(([u, v]) => u !== id && v !== id);
  if (state.selectedNodeId === id) state.selectedNodeId = null;
  clearSolutions();
  refreshEditorUI();
}

function normalizeImportedGraph(data) {
  const rawNodes = Array.isArray(data.nodes) ? data.nodes : [];
  const rawEdges = Array.isArray(data.edges) ? data.edges : [];
  const total = Math.max(1, rawNodes.length);

  const nodes = rawNodes.map((raw, idx) => {
    const angle = (2 * Math.PI * idx) / total;
    const defaultX = Math.round(400 + 225 * Math.cos(angle));
    const defaultY = Math.round(250 + 165 * Math.sin(angle));

    if (typeof raw === "string" || typeof raw === "number") {
      const id = String(raw).trim();
      return { id, label: id, x: defaultX, y: defaultY };
    }
    const id = String(raw.id ?? `PA${idx + 1}`).trim();
    const label = String(raw.label ?? id).trim() || id;
    const xNum = Number(raw.x);
    const yNum = Number(raw.y);
    return {
      id,
      label,
      x: Number.isFinite(xNum) ? xNum : defaultX,
      y: Number.isFinite(yNum) ? yNum : defaultY,
    };
  });

  if (nodes.length > 0) {
    const xs = nodes.map((n) => n.x);
    const ys = nodes.map((n) => n.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const outOfBounds = minX < 15 || maxX > 785 || minY < 15 || maxY > 485;
    const tooTiny = nodes.length > 1 && maxX - minX < 5 && maxY - minY < 5;

    if (tooTiny) {
      nodes.forEach((n, idx) => {
        const angle = (2 * Math.PI * idx) / nodes.length;
        n.x = Math.round(400 + 220 * Math.cos(angle));
        n.y = Math.round(250 + 165 * Math.sin(angle));
      });
    } else if (outOfBounds) {
      const spanX = maxX - minX || 1;
      const spanY = maxY - minY || 1;
      nodes.forEach((n) => {
        n.x = Math.round(60 + ((n.x - minX) / spanX) * 680);
        n.y = Math.round(50 + ((n.y - minY) / spanY) * 400);
      });
    }
  }

  const edges = rawEdges
    .map((e) => {
      if (Array.isArray(e) && e.length >= 2) return [String(e[0]).trim(), String(e[1]).trim()];
      if (e && typeof e === "object" && e.source !== undefined && e.target !== undefined) {
        return [String(e.source).trim(), String(e.target).trim()];
      }
      return null;
    })
    .filter(Boolean);

  return { nodes, edges };
}

function clearSolutions() {
  state.comparison = null;
  state.activeAlgo = "none";
  $("activeAlgoSelect").value = "none";
  state.slSteps = [];
  state.treeNodes = [];
  state.treeFinalColors = {};
  stopSlPlayer();
  stopTreePlayer();
  $("solutionStatus").textContent = "Graphe modifié — cliquez sur « Résoudre et comparer ».";
}

function updateSelects() {
  const fromSel = $("edgeFromSelect");
  const toSel = $("edgeToSelect");
  const prevFrom = fromSel.value;
  const prevTo = toSel.value;
  const options = state.nodes.map((n) => `<option value="${n.id}">${n.label}</option>`).join("");
  fromSel.innerHTML = options;
  toSel.innerHTML = options;
  if (getNodeById(prevFrom)) fromSel.value = prevFrom;
  if (getNodeById(prevTo)) toSel.value = prevTo;
  else if (state.nodes.length > 1) toSel.value = state.nodes[1].id;
}

function renderLegend() {
  const legend = $("channelLegend");
  let html = "";
  for (let c = 0; c < state.k; c++) {
    const color = CHANNEL_COLORS[c % CHANNEL_COLORS.length];
    html += `<span class="legend-item"><i class="legend-swatch" style="background:${color}"></i>Canal ${c + 1}</span>`;
  }
  html += `<span class="legend-item"><i class="legend-swatch" style="background:#dc2626"></i>Conflit</span>`;
  legend.innerHTML = html;
}

function drawGraph(svg, colorsMap = {}, options = {}) {
  const {
    removedIds = new Set(),
    highlightId = null,
    selectedId = null,
    interactive = false,
  } = options;

  const compact = state.nodes.length > 22;
  const radius = compact ? 13 : 20;
  svg.innerHTML = "";

  state.edges.forEach(([uId, vId]) => {
    const u = getNodeById(uId);
    const v = getNodeById(vId);
    if (!u || !v) return;
    const faded = removedIds.has(uId) || removedIds.has(vId);
    const cu = colorsMap[uId];
    const cv = colorsMap[vId];
    const isConflict = cu !== undefined && cv !== undefined && cu === cv && !faded;

    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", u.x);
    line.setAttribute("y1", u.y);
    line.setAttribute("x2", v.x);
    line.setAttribute("y2", v.y);
    line.setAttribute("stroke", isConflict ? "#dc2626" : faded ? "#e2e8f0" : "#94a3b8");
    line.setAttribute("stroke-width", isConflict ? "4" : "1.8");
    if (isConflict) line.setAttribute("stroke-dasharray", "6 3");
    svg.appendChild(line);
  });

  state.nodes.forEach((node) => {
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    g.style.cursor = interactive ? "pointer" : "default";
    g.dataset.nodeId = node.id;

    const ch = colorsMap[node.id];
    const isRemoved = removedIds.has(node.id);
    const isHighlighted = highlightId === node.id;
    const isSelected = selectedId === node.id;

    const fill = isRemoved
      ? "#e2e8f0"
      : ch !== undefined
      ? CHANNEL_COLORS[ch % CHANNEL_COLORS.length]
      : "#ffffff";
    const stroke = isHighlighted
      ? "#d97706"
      : isSelected
      ? "#2563eb"
      : ch !== undefined
      ? "#0f172a"
      : "#475569";

    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", node.x);
    circle.setAttribute("cy", node.y);
    circle.setAttribute("r", radius);
    circle.setAttribute("fill", fill);
    circle.setAttribute("stroke", stroke);
    circle.setAttribute("stroke-width", isHighlighted || isSelected ? "4" : "2");
    g.appendChild(circle);

    if (ch !== undefined && !isRemoved) {
      const chText = document.createElementNS("http://www.w3.org/2000/svg", "text");
      chText.setAttribute("x", node.x);
      chText.setAttribute("y", node.y + (compact ? 4 : 5));
      chText.setAttribute("text-anchor", "middle");
      chText.setAttribute("fill", "#ffffff");
      chText.setAttribute("font-size", compact ? "10" : "13");
      chText.setAttribute("font-weight", "700");
      chText.textContent = `${ch + 1}`;
      g.appendChild(chText);
    }

    const labelText = document.createElementNS("http://www.w3.org/2000/svg", "text");
    labelText.setAttribute("x", node.x);
    labelText.setAttribute("y", node.y + radius + (compact ? 11 : 14));
    labelText.setAttribute("text-anchor", "middle");
    labelText.setAttribute("fill", isRemoved ? "#94a3b8" : "#0f172a");
    labelText.setAttribute("font-size", compact ? "9" : "11");
    labelText.setAttribute("font-weight", "600");
    labelText.textContent = node.label;
    g.appendChild(labelText);

    svg.appendChild(g);
  });
}

function getDisplayedResult() {
  if (!state.comparison || state.activeAlgo === "none") return null;
  return state.comparison.results.find((r) => r.algorithm === state.activeAlgo && !r.skipped);
}

function renderMainGraph() {
  const res = getDisplayedResult();
  const colors = res ? res.colors : {};
  drawGraph($("mainGraphSvg"), colors, {
    selectedId: state.selectedNodeId,
    interactive: true,
  });

  if (!res) {
    $("solutionStatus").textContent = "Problème initial (non coloré).";
  } else if (res.timed_out) {
    $("solutionStatus").textContent = `${res.label} : ${res.conflicts} conflit(s) — Arrêt anticipé (limite de temps), optimum non prouvé.`;
  } else if (res.is_optimal) {
    $("solutionStatus").textContent = `${res.label} : ${res.conflicts} conflit(s) — Optimum prouvé.`;
  } else {
    const gapTxt = res.gap !== null && res.gap !== undefined ? ` (écart : +${res.gap})` : "";
    $("solutionStatus").textContent = `${res.label} : ${res.conflicts} conflit(s)${gapTxt}.`;
  }
}

function refreshEditorUI() {
  $("nodeCountBadge").textContent = state.nodes.length;
  $("edgeCountBadge").textContent = state.edges.length;
  updateSelects();
  renderLegend();
  renderMainGraph();
}

function setupGraphInteractions() {
  const svg = $("mainGraphSvg");

  svg.addEventListener("mousedown", (evt) => {
    const targetGroup = evt.target.closest("g[data-node-id]");
    const pt = getSvgPoint(svg, evt);

    if (state.mode === "addNode") {
      if (!targetGroup) addNode("", pt.x, pt.y);
      return;
    }

    if (!targetGroup) {
      state.selectedNodeId = null;
      renderMainGraph();
      return;
    }

    const nid = targetGroup.dataset.nodeId;
    if (state.mode === "deleteNode") {
      deleteNode(nid);
      return;
    }
    if (state.mode === "toggleEdge") {
      if (!state.selectedNodeId) {
        state.selectedNodeId = nid;
        renderMainGraph();
      } else if (state.selectedNodeId === nid) {
        state.selectedNodeId = null;
        renderMainGraph();
      } else {
        toggleEdge(state.selectedNodeId, nid);
        state.selectedNodeId = null;
        renderMainGraph();
      }
      return;
    }
    if (state.mode === "move") {
      state.dragNodeId = nid;
    }
  });

  window.addEventListener("mousemove", (evt) => {
    if (!state.dragNodeId) return;
    const node = getNodeById(state.dragNodeId);
    if (!node) return;
    const pt = getSvgPoint(svg, evt);
    node.x = Math.max(25, Math.min(775, pt.x));
    node.y = Math.max(25, Math.min(475, pt.y));
    renderMainGraph();
  });

  window.addEventListener("mouseup", () => {
    state.dragNodeId = null;
  });
}

async function loadPreset(name) {
  showAlert("");
  try {
    const resp = await fetch(`/api/presets/${name}`);
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || "Erreur de chargement");
    state.nodes = data.nodes.map((n) => ({ ...n }));
    state.edges = data.edges.map((e) => [...e]);
    state.k = data.k;
    $("kInput").value = data.k;
    $("graphTitle").textContent = data.name;
    state.selectedNodeId = null;
    setActivePreset(name);
    clearSolutions();
    refreshEditorUI();
  } catch (err) {
    showAlert(err.message, "error");
  }
}

async function runSolveAndCompare() {
  showAlert("");
  state.k = Math.max(1, Math.min(12, parseInt($("kInput").value, 10) || 3));
  $("kInput").value = state.k;
  const timeLimit = parseFloat($("timeLimitInput").value) || 3.0;
  const forceExact = $("forceExactCheckbox").checked;

  if (state.nodes.length === 0) {
    showAlert("Ajoutez au moins un point d'accès avant de résoudre.", "error");
    return;
  }

  const solveBtn = $("solveCompareBtn");
  const loadingBanner = $("loadingBanner");
  const loadingText = $("loadingText");
  const startedAt = performance.now();
  solveBtn.disabled = true;
  solveBtn.textContent = "Calcul en cours…";
  loadingBanner.classList.remove("hidden");
  loadingText.textContent = "Résolution en cours… (0.0 s)";
  const loadingTimer = setInterval(() => {
    const elapsed = ((performance.now() - startedAt) / 1000).toFixed(1);
    loadingText.textContent = `Résolution en cours… (${elapsed} s / max ${timeLimit} s)`;
  }, 100);

  try {
    const resp = await fetch("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        k: state.k,
        time_limit: timeLimit,
        include_exact: forceExact ? true : "auto",
        nodes: state.nodes,
        edges: state.edges,
      }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || "Erreur lors de la résolution");

    state.comparison = data;
    const defaultAlgo = data.results.find((r) => !r.skipped);
    state.activeAlgo = defaultAlgo ? defaultAlgo.algorithm : "none";
    $("activeAlgoSelect").value = state.activeAlgo;

    if (data.is_large && !forceExact) {
      showAlert("Grande instance (> 20 PA) : seules les heuristiques ont été exécutées par défaut.", "info");
    } else if (data.exact_detail && data.exact_detail.timed_out) {
      showAlert("Limite de temps atteinte pour Branch & Bound : optimum non prouvé.", "error");
    }

    renderMainGraph();
    prepareSlPlayback(data.sl_detail);
    prepareTreePlayback(data.exact_detail);
    renderComparison(data);
  } catch (err) {
    showAlert(err.message, "error");
  } finally {
    clearInterval(loadingTimer);
    loadingBanner.classList.add("hidden");
    solveBtn.disabled = false;
    solveBtn.textContent = "Résoudre et comparer";
  }
}

function prepareSlPlayback(slDetail) {
  stopSlPlayer();
  state.slSteps = [];
  if (!slDetail) {
    $("slStepBanner").textContent = "Aucune trace Smallest-Last disponible.";
    return;
  }

  const removed = new Set();
  slDetail.removal_steps.forEach((step, idx) => {
    removed.add(step.node_id);
    state.slSteps.push({
      phase: "removal",
      stepIndex: idx,
      removedIds: new Set(removed),
      highlightId: step.node_id,
      colors: {},
      banner: `Retrait ${idx + 1}/${slDetail.removal_steps.length} : ${step.node_label} (degré restant = ${step.degree})`,
    });
  });

  const colors = {};
  slDetail.coloring_steps.forEach((step, idx) => {
    colors[step.node_id] = step.channel;
    const detail = step.conflicts_by_channel.map((cnt, c) => `C${c + 1}:${cnt}`).join(", ");
    state.slSteps.push({
      phase: "coloring",
      stepIndex: idx,
      removedIds: new Set(),
      highlightId: step.node_id,
      colors: { ...colors },
      banner: `Coloration ${idx + 1}/${slDetail.coloring_steps.length} : ${step.node_label} → Canal ${step.channel + 1} (${detail})`,
    });
  });

  $("slRemovalList").innerHTML = slDetail.removal_steps
    .map((s, idx) => `<span class="chip" data-sl-rem="${idx}">${idx + 1}. ${s.node_label} (deg ${s.degree})</span>`)
    .join("");

  $("slColoringList").innerHTML = slDetail.coloring_steps
    .map((s, idx) => {
      const countsTxt = s.conflicts_by_channel.map((c, ch) => `C${ch + 1}:${c}`).join(" · ");
      return `<div class="log-item" data-sl-col="${idx}"><strong>${idx + 1}. ${s.node_label}</strong> → Canal ${s.channel + 1} <span class="label-muted">[${countsTxt}]</span></div>`;
    })
    .join("");

  state.slIndex = state.slSteps.length - 1;
  renderSlStep();
}

function renderSlStep() {
  if (state.slSteps.length === 0) return;
  const step = state.slSteps[state.slIndex];
  $("slStepBanner").textContent = step.banner;
  drawGraph($("slGraphSvg"), step.colors, {
    removedIds: step.removedIds,
    highlightId: step.highlightId,
  });

  document.querySelectorAll("[data-sl-rem]").forEach((el) => {
    const idx = parseInt(el.dataset.slRem, 10);
    el.classList.toggle("active", step.phase === "removal" && idx === step.stepIndex);
  });
  document.querySelectorAll("[data-sl-col]").forEach((el) => {
    const idx = parseInt(el.dataset.slCol, 10);
    el.classList.toggle("active", step.phase === "coloring" && idx === step.stepIndex);
  });
}

function stopSlPlayer() {
  if (state.slTimer) {
    clearInterval(state.slTimer);
    state.slTimer = null;
  }
  $("slPlayBtn").textContent = "▶ Lecture";
}

function drawTreeNotice(message) {
  const svg = $("treeSvg");
  svg.setAttribute("viewBox", "0 0 620 220");
  svg.setAttribute("width", 620);
  svg.setAttribute("height", 220);
  svg.innerHTML = "";
  const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
  txt.setAttribute("x", 310);
  txt.setAttribute("y", 110);
  txt.setAttribute("text-anchor", "middle");
  txt.setAttribute("font-size", "14");
  txt.setAttribute("font-weight", "600");
  txt.setAttribute("fill", "#475569");
  txt.textContent = message;
  svg.appendChild(txt);
}

function prepareTreePlayback(exactDetail) {
  stopTreePlayer();
  state.treeNodes = [];
  state.treeOrderLabels = [];
  state.treeFinalColors = exactDetail && exactDetail.colors ? exactDetail.colors : {};

  if (!exactDetail || !exactDetail.tree || exactDetail.tree.length === 0) {
    if (exactDetail && state.nodes.length > 12) {
      $("treeSubtitle").textContent = `Arbre non dessiné pour ${state.nodes.length} PA (réservé aux petites instances ≤ 12 PA).`;
      $("treeStepBanner").textContent = `Branch & Bound a trouvé ${exactDetail.conflicts} conflit(s) — voir la solution à droite et les stats dans l'onglet 4.`;
      drawTreeNotice(`Arbre réservé aux petites instances (≤ 12 PA). Solution affichée à droite.`);
      drawGraph($("treePreviewSvg"), state.treeFinalColors);
    } else {
      drawTreeNotice("Exécutez Branch & Bound sur une petite instance pour voir l'arbre.");
      drawGraph($("treePreviewSvg"), {});
      $("treeStepBanner").textContent = "Exécutez Branch & Bound sur une petite instance pour voir l'arbre.";
    }
    return;
  }

  state.treeNodes = exactDetail.tree;
  state.treeOrderLabels = exactDetail.order_labels || [];
  layoutTree(state.treeNodes);
  state.treeIndex = state.treeNodes.length - 1;

  if (exactDetail.tree_truncated) {
    $("treeSubtitle").textContent = `Arbre tronqué à ${state.treeNodes.length} nœuds pour rester lisible.`;
  } else {
    $("treeSubtitle").textContent = `Arbre complet (${state.treeNodes.length} nœuds). Ordre Smallest-Last : ${state.treeOrderLabels.join(" → ")}`;
  }

  renderTreeStep();
}

function layoutTree(nodes) {
  const children = new Map();
  nodes.forEach((n) => children.set(n.id, []));
  nodes.forEach((n) => {
    if (n.parent_id !== null && children.has(n.parent_id)) {
      children.get(n.parent_id).push(n.id);
    }
  });

  const dx = 60;
  const dy = 70;
  let leafX = 0;

  function assignPos(id) {
    const ch = children.get(id);
    const node = nodes[id];
    node.y = 42 + node.depth * dy;
    if (!ch || ch.length === 0) {
      node.x = 140 + leafX * dx;
      leafX += 1;
    } else {
      ch.forEach(assignPos);
      const firstX = nodes[ch[0]].x;
      const lastX = nodes[ch[ch.length - 1]].x;
      node.x = (firstX + lastX) / 2;
    }
  }

  assignPos(0);
}

function getPartialColorsAtTreeNode(nodeIdx) {
  const map = {};
  let cur = state.treeNodes[nodeIdx];
  while (cur) {
    if (cur.node_id && cur.channel !== null && cur.channel !== undefined) {
      map[cur.node_id] = cur.channel;
    }
    cur = cur.parent_id !== null ? state.treeNodes[cur.parent_id] : null;
  }
  return map;
}

function renderTreeStep() {
  const nodes = state.treeNodes;
  if (nodes.length === 0) return;

  const visibleCount = state.treeIndex + 1;
  const current = nodes[state.treeIndex];
  const chTxt = current.channel !== null && current.channel !== undefined ? ` → Canal ${current.channel + 1}` : "";
  $("treeStepBanner").textContent = `Étape ${visibleCount}/${nodes.length} : ${current.node_label}${chTxt} — ${current.reason || current.status}`;

  const svg = $("treeSvg");
  const maxX = Math.max(...nodes.map((n) => n.x)) + 90;
  const maxY = Math.max(...nodes.map((n) => n.y)) + 55;
  const svgW = Math.max(620, maxX);
  const svgH = Math.max(320, maxY);
  svg.setAttribute("viewBox", `0 0 ${svgW} ${svgH}`);
  svg.setAttribute("width", svgW);
  svg.setAttribute("height", svgH);
  svg.innerHTML = "";

  const maxDepth = Math.max(...nodes.map((n) => n.depth));
  for (let d = 0; d <= maxDepth; d++) {
    const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
    label.setAttribute("x", 12);
    label.setAttribute("y", 46 + d * 70);
    label.setAttribute("font-size", "11");
    label.setAttribute("font-weight", "700");
    label.setAttribute("fill", "#475569");
    label.textContent = d === 0 ? "Niv. 0 (Racine)" : `Niv. ${d} : ${state.treeOrderLabels[d - 1] || ""}`;
    svg.appendChild(label);
  }

  for (let i = 1; i < visibleCount; i++) {
    const n = nodes[i];
    const p = nodes[n.parent_id];
    if (!p) continue;
    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", p.x);
    line.setAttribute("y1", p.y);
    line.setAttribute("x2", n.x);
    line.setAttribute("y2", n.y);
    line.setAttribute("stroke", n.status === "pruned" ? "#f59e0b" : "#94a3b8");
    line.setAttribute("stroke-width", "1.8");
    svg.appendChild(line);

    if (n.channel !== null && n.channel !== undefined) {
      const mx = (p.x + n.x) / 2;
      const my = (p.y + n.y) / 2;
      const tag = document.createElementNS("http://www.w3.org/2000/svg", "text");
      tag.setAttribute("x", mx);
      tag.setAttribute("y", my - 4);
      tag.setAttribute("text-anchor", "middle");
      tag.setAttribute("font-size", "10");
      tag.setAttribute("font-weight", "700");
      tag.setAttribute("fill", "#1e293b");
      tag.textContent = `C${n.channel + 1}`;
      svg.appendChild(tag);
    }
  }

  for (let i = 0; i < visibleCount; i++) {
    const n = nodes[i];
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    g.style.cursor = "pointer";
    g.addEventListener("click", () => {
      stopTreePlayer();
      state.treeIndex = i;
      renderTreeStep();
    });

    const colorMap = {
      root: "#475569",
      visited: "#2563eb",
      pruned: "#d97706",
      solution: "#16a34a",
    };
    const fill = n.is_best ? "#15803d" : (colorMap[n.status] || "#2563eb");

    const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    c.setAttribute("cx", n.x);
    c.setAttribute("cy", n.y);
    c.setAttribute("r", n.is_best ? 17 : 14);
    c.setAttribute("fill", fill);
    c.setAttribute("stroke", i === state.treeIndex ? "#0f172a" : n.is_best ? "#bbf7d0" : "#ffffff");
    c.setAttribute("stroke-width", i === state.treeIndex ? "3.5" : "2");
    g.appendChild(c);

    const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
    txt.setAttribute("x", n.x);
    txt.setAttribute("y", n.y + 4);
    txt.setAttribute("text-anchor", "middle");
    txt.setAttribute("fill", "#ffffff");
    txt.setAttribute("font-size", "10");
    txt.setAttribute("font-weight", "700");
    txt.textContent = n.status === "pruned" ? "×" : n.is_best ? "★" : `${n.conflicts}`;
    g.appendChild(txt);

    const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
    title.textContent = `${n.node_label}${n.channel !== null ? ` (Canal ${n.channel + 1})` : ""} — ${n.reason}`;
    g.appendChild(title);

    svg.appendChild(g);
  }

  const scrollBox = svg.parentElement;
  if (scrollBox && scrollBox.clientWidth > 0) {
    scrollBox.scrollLeft = Math.max(0, current.x - scrollBox.clientWidth / 2);
  }

  const partialColors = nodes.length === 1 && current.is_best
    ? state.treeFinalColors
    : getPartialColorsAtTreeNode(state.treeIndex);
  drawGraph($("treePreviewSvg"), partialColors, { highlightId: current.node_id });
}

function stopTreePlayer() {
  if (state.treeTimer) {
    clearInterval(state.treeTimer);
    state.treeTimer = null;
  }
  $("treePlayBtn").textContent = "▶ Lecture";
}

function renderComparison(data) {
  $("compareSummary").textContent = data.optimum_proven
    ? `Instance : ${data.node_count} PA, ${data.edge_count} liens, k = ${data.k}. Optimum prouvé = ${data.optimum} conflit(s).`
    : `Instance : ${data.node_count} PA, ${data.edge_count} liens, k = ${data.k}. Optimum exact non disponible.`;

  const tbody = $("compareTableBody");
  tbody.innerHTML = data.results
    .map((r) => {
      if (r.skipped) {
        return `<tr>
          <td><strong>${r.label}</strong></td>
          <td colspan="6" class="label-muted">${r.skip_reason}</td>
          <td><span class="badge badge-muted">Ignoré</span></td>
        </tr>`;
      }
      const gapTxt = r.gap === null || r.gap === undefined ? "N/D" : r.gap === 0 ? "0 (Opt.)" : `+${r.gap}`;
      const badge = r.timed_out
        ? `<span class="badge badge-warn">Temps dépassé</span>`
        : r.is_optimal
        ? `<span class="badge badge-ok">Optimal</span>`
        : `<span class="badge badge-muted">Heuristique</span>`;
      const explored = r.algorithm === "branch_and_bound" ? r.explored_nodes : "—";
      const pruned = r.algorithm === "branch_and_bound" ? r.pruned_nodes : "—";

      return `<tr data-preview-algo="${r.algorithm}" title="Cliquer pour afficher cette solution sur le graphe">
        <td><strong>${r.label}</strong></td>
        <td>${r.conflicts}</td>
        <td>${gapTxt}</td>
        <td>${r.time_ms}</td>
        <td>${r.memory_kb}</td>
        <td>${explored}</td>
        <td>${pruned}</td>
        <td>${badge}</td>
      </tr>`;
    })
    .join("");

  tbody.querySelectorAll("tr[data-preview-algo]").forEach((row) => {
    row.addEventListener("click", () => {
      state.activeAlgo = row.dataset.previewAlgo;
      $("activeAlgoSelect").value = state.activeAlgo;
      renderMainGraph();
      switchTab("graphTab");
    });
  });

  const activeResults = data.results.filter((r) => !r.skipped);
  drawBarChart($("conflictsChartSvg"), activeResults, (r) => r.conflicts, "#2563eb", "conflits");
  drawBarChart($("timeChartSvg"), activeResults, (r) => r.time_ms, "#0f766e", "ms");
}

function drawBarChart(svg, items, valueFn, barColor, unit) {
  svg.innerHTML = "";
  if (items.length === 0) return;

  const w = 460;
  const h = 240;
  const padL = 44;
  const padR = 16;
  const padT = 20;
  const padB = 48;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const maxVal = Math.max(1, ...items.map(valueFn));

  const axis = document.createElementNS("http://www.w3.org/2000/svg", "line");
  axis.setAttribute("x1", padL);
  axis.setAttribute("y1", padT + plotH);
  axis.setAttribute("x2", padL + plotW);
  axis.setAttribute("y2", padT + plotH);
  axis.setAttribute("stroke", "#94a3b8");
  svg.appendChild(axis);

  const barStep = plotW / items.length;
  const barW = Math.min(58, barStep * 0.62);

  items.forEach((item, idx) => {
    const val = valueFn(item);
    const barH = (val / maxVal) * plotH;
    const x = padL + idx * barStep + (barStep - barW) / 2;
    const y = padT + plotH - barH;

    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", x);
    rect.setAttribute("y", y);
    rect.setAttribute("width", barW);
    rect.setAttribute("height", Math.max(2, barH));
    rect.setAttribute("rx", "4");
    rect.setAttribute("fill", barColor);
    svg.appendChild(rect);

    const valTxt = document.createElementNS("http://www.w3.org/2000/svg", "text");
    valTxt.setAttribute("x", x + barW / 2);
    valTxt.setAttribute("y", y - 5);
    valTxt.setAttribute("text-anchor", "middle");
    valTxt.setAttribute("font-size", "11");
    valTxt.setAttribute("font-weight", "700");
    valTxt.setAttribute("fill", "#0f172a");
    valTxt.textContent = `${val} ${unit}`;
    svg.appendChild(valTxt);

    const lbl = document.createElementNS("http://www.w3.org/2000/svg", "text");
    lbl.setAttribute("x", x + barW / 2);
    lbl.setAttribute("y", padT + plotH + 18);
    lbl.setAttribute("text-anchor", "middle");
    lbl.setAttribute("font-size", "10");
    lbl.setAttribute("font-weight", "600");
    lbl.setAttribute("fill", "#334155");
    lbl.textContent = item.label.replace(" (Exact)", "");
    svg.appendChild(lbl);
  });
}

function switchTab(tabId) {
  document.querySelectorAll(".tab").forEach((t) => {
    const active = t.dataset.tab === tabId;
    t.classList.toggle("active", active);
    t.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === tabId));
  if (tabId === "treeTab" && state.treeNodes.length > 0) {
    renderTreeStep();
  }
}

function init() {
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => loadPreset(btn.dataset.preset));
  });

  document.querySelectorAll(".btn-mode").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".btn-mode").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.mode = btn.dataset.mode;
      state.selectedNodeId = null;
      const help = {
        move: "Glissez les points d'accès pour ajuster la disposition.",
        addNode: "Cliquez sur une zone vide du graphe pour ajouter un point d'accès.",
        toggleEdge: "Cliquez sur deux points d'accès successifs pour ajouter ou supprimer un lien.",
        deleteNode: "Cliquez sur un point d'accès pour le supprimer.",
      };
      $("modeHelp").textContent = help[state.mode];
      renderMainGraph();
    });
  });

  $("addNodeBtn").addEventListener("click", () => {
    addNode($("newNodeLabel").value);
    $("newNodeLabel").value = "";
  });

  $("addEdgeBtn").addEventListener("click", () => {
    const u = $("edgeFromSelect").value;
    const v = $("edgeToSelect").value;
    if (u && v && u !== v && !hasEdge(u, v)) toggleEdge(u, v);
  });

  $("removeEdgeBtn").addEventListener("click", () => {
    const u = $("edgeFromSelect").value;
    const v = $("edgeToSelect").value;
    if (u && v && hasEdge(u, v)) toggleEdge(u, v);
  });

  $("clearGraphBtn").addEventListener("click", () => {
    state.nodes = [];
    state.edges = [];
    state.selectedNodeId = null;
    setActivePreset(null);
    $("graphTitle").textContent = "Réseau personnalisé";
    clearSolutions();
    refreshEditorUI();
  });

  $("kInput").addEventListener("change", () => {
    state.k = Math.max(1, Math.min(12, parseInt($("kInput").value, 10) || 3));
    $("kInput").value = state.k;
    clearSolutions();
    refreshEditorUI();
  });

  $("activeAlgoSelect").addEventListener("change", (e) => {
    state.activeAlgo = e.target.value;
    renderMainGraph();
  });

  $("solveCompareBtn").addEventListener("click", runSolveAndCompare);

  $("exportJsonBtn").addEventListener("click", () => {
    const payload = {
      name: $("graphTitle").textContent,
      k: state.k,
      nodes: state.nodes,
      edges: state.edges,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "reseau_wifi_rsd_a3.json";
    a.click();
    URL.revokeObjectURL(url);
  });

  $("importJsonInput").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const text = await file.text();
      const data = JSON.parse(text);
      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
        throw new Error("Le fichier JSON doit contenir « nodes » et « edges ».");
      }
      const normalized = normalizeImportedGraph(data);
      state.nodes = normalized.nodes;
      state.edges = normalized.edges;
      if (data.k) {
        state.k = Math.max(1, Math.min(12, parseInt(data.k, 10) || 3));
        $("kInput").value = state.k;
      }
      setActivePreset(null);
      $("graphTitle").textContent = data.name || "Réseau importé";
      state.selectedNodeId = null;
      clearSolutions();
      refreshEditorUI();
      showAlert("Réseau JSON importé avec succès.", "info");
    } catch (err) {
      showAlert(`Import impossible : ${err.message}`, "error");
    } finally {
      e.target.value = "";
    }
  });

  $("slResetBtn").addEventListener("click", () => { stopSlPlayer(); state.slIndex = 0; renderSlStep(); });
  $("slPrevBtn").addEventListener("click", () => { stopSlPlayer(); if (state.slIndex > 0) { state.slIndex--; renderSlStep(); } });
  $("slNextBtn").addEventListener("click", () => { stopSlPlayer(); if (state.slIndex < state.slSteps.length - 1) { state.slIndex++; renderSlStep(); } });
  $("slEndBtn").addEventListener("click", () => { stopSlPlayer(); if (state.slSteps.length) { state.slIndex = state.slSteps.length - 1; renderSlStep(); } });
  $("slPlayBtn").addEventListener("click", () => {
    if (state.slSteps.length === 0) return;
    if (state.slTimer) { stopSlPlayer(); return; }
    if (state.slIndex >= state.slSteps.length - 1) state.slIndex = 0;
    $("slPlayBtn").textContent = "⏸ Pause";
    const delay = parseInt($("slSpeed").value, 10) || 650;
    state.slTimer = setInterval(() => {
      if (state.slIndex >= state.slSteps.length - 1) {
        stopSlPlayer();
      } else {
        state.slIndex++;
        renderSlStep();
      }
    }, delay);
  });

  $("treeResetBtn").addEventListener("click", () => { stopTreePlayer(); state.treeIndex = 0; renderTreeStep(); });
  $("treePrevBtn").addEventListener("click", () => { stopTreePlayer(); if (state.treeIndex > 0) { state.treeIndex--; renderTreeStep(); } });
  $("treeNextBtn").addEventListener("click", () => { stopTreePlayer(); if (state.treeIndex < state.treeNodes.length - 1) { state.treeIndex++; renderTreeStep(); } });
  $("treeEndBtn").addEventListener("click", () => { stopTreePlayer(); if (state.treeNodes.length) { state.treeIndex = state.treeNodes.length - 1; renderTreeStep(); } });
  $("treePlayBtn").addEventListener("click", () => {
    if (state.treeNodes.length === 0) return;
    if (state.treeTimer) { stopTreePlayer(); return; }
    if (state.treeIndex >= state.treeNodes.length - 1) state.treeIndex = 0;
    $("treePlayBtn").textContent = "⏸ Pause";
    const delay = parseInt($("treeSpeed").value, 10) || 550;
    state.treeTimer = setInterval(() => {
      if (state.treeIndex >= state.treeNodes.length - 1) {
        stopTreePlayer();
      } else {
        state.treeIndex++;
        renderTreeStep();
      }
    }, delay);
  });

  setupGraphInteractions();
  loadPreset("small");
}

document.addEventListener("DOMContentLoaded", init);