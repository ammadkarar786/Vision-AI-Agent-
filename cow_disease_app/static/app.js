const CLASS_LABELS = {
  foot_mouth: "Foot & Mouth",
  healthy: "Healthy",
  lumpy_skin: "Lumpy Skin",
  mastitis: "Mastitis",
};

const CLASS_COLORS = {
  foot_mouth: "#f97316",
  healthy: "#10b981",
  lumpy_skin: "#6366f1",
  mastitis: "#ec4899",
};

let modelsData = [];
let selectedImageDataUrl = null;
let predictChartInstance = null;
let compareChartInstance = null;
let evalChartInstance = null;

// --- Navigation ---
function switchPage(pageId, modelId = null) {
  document.querySelectorAll(".page").forEach((el) => el.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach((el) => el.classList.remove("active"));

  if (pageId === "model-eval" && modelId) {
    document.getElementById("page-model-eval").classList.add("active");
    const btn = document.querySelector(`.nav-item[data-model="${modelId}"]`);
    if (btn) btn.classList.add("active");
    renderModelEvalPage(modelId);
  } else {
    document.getElementById(`page-${pageId}`).classList.add("active");
    const btn = document.querySelector(`.nav-item[data-page="${pageId}"]`);
    if (btn) btn.classList.add("active");
  }
}

document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
  btn.addEventListener("click", () => switchPage(btn.dataset.page));
});

// --- Load Models Metadata & Evaluation Reports ---
async function initApp() {
  const res = await fetch("/api/models");
  const data = await res.json();
  modelsData = data.models || [];

  const navList = document.getElementById("modelNavList");
  navList.innerHTML = "";
  modelsData.forEach((m) => {
    const acc = m.overall_metrics?.Accuracy;
    const accText = acc != null ? `${(acc * 100).toFixed(1)}%` : "";
    const btn = document.createElement("button");
    btn.className = "nav-item";
    btn.dataset.model = m.id;
    btn.innerHTML = `
      <span class="nav-item-left">
        <span class="nav-dot" style="background:${m.color}"></span>
        <span>${m.name}</span>
      </span>
      <span class="nav-acc">${accText}</span>
    `;
    btn.addEventListener("click", () => switchPage("model-eval", m.id));
    navList.appendChild(btn);
  });

  renderComparePage();
}

// --- Image Upload & Test ---
const dropZone = document.getElementById("dropZone");
const imageInput = document.getElementById("imageInput");
const imagePreview = document.getElementById("imagePreview");
const uploadPlaceholder = document.getElementById("uploadPlaceholder");
const testBtn = document.getElementById("testBtn");
const clearBtn = document.getElementById("clearBtn");
const predictError = document.getElementById("predictError");
const predictWarning = document.getElementById("predictWarning");
const detectionBadge = document.getElementById("detectionBadge");

function handleFile(file) {
  if (!file || !file.type.startsWith("image/")) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    selectedImageDataUrl = e.target.result;
    imagePreview.src = selectedImageDataUrl;
    imagePreview.classList.remove("hidden");
    uploadPlaceholder.classList.add("hidden");
    testBtn.disabled = false;
    clearBtn.disabled = false;
    predictError.classList.add("hidden");
    predictWarning.classList.add("hidden");
    detectionBadge.classList.add("hidden");
  };
  reader.readAsDataURL(file);
}

dropZone.addEventListener("click", () => imageInput.click());
imageInput.addEventListener("change", (e) => handleFile(e.target.files[0]));
dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  handleFile(e.dataTransfer.files[0]);
});

clearBtn.addEventListener("click", () => {
  selectedImageDataUrl = null;
  imageInput.value = "";
  imagePreview.src = "";
  imagePreview.classList.add("hidden");
  uploadPlaceholder.classList.remove("hidden");
  testBtn.disabled = true;
  clearBtn.disabled = true;
  document.getElementById("consensusEmpty").classList.remove("hidden");
  document.getElementById("consensusBody").classList.add("hidden");
  document.getElementById("resultsSection").classList.add("hidden");
  predictError.classList.add("hidden");
  predictWarning.classList.add("hidden");
  detectionBadge.classList.add("hidden");
});

testBtn.addEventListener("click", async () => {
  if (!selectedImageDataUrl) return;
  testBtn.disabled = true;
  document.getElementById("testBtnText").textContent = "Testing...";
  document.getElementById("testSpinner").classList.remove("hidden");
  predictError.classList.add("hidden");
  predictWarning.classList.add("hidden");
  detectionBadge.classList.add("hidden");

  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: selectedImageDataUrl }),
    });
    const data = await res.json();
    if (!res.ok) {
      document.getElementById("consensusEmpty").classList.remove("hidden");
      document.getElementById("consensusBody").classList.add("hidden");
      document.getElementById("resultsSection").classList.add("hidden");
      throw new Error(data.error || "Prediction failed");
    }
    if (data.detection) {
      const d = data.detection;
      let partLabel = "Full Cow";
      if (d.OnlyCowNoseDetected) partLabel = "Cow Nose / Muzzle";
      else if (d.OnlyCowFootDetected) partLabel = "Cow Foot / Hoof";
      else if (d.detected_part) partLabel = "Partial Cow Body Part";
      detectionBadge.textContent = `LLM Check: Cow Detected (${partLabel})` + (d.reason ? ` — ${d.reason}` : "");
      detectionBadge.classList.remove("hidden");
    }
    if (data.warning) {
      predictWarning.textContent = data.warning;
      predictWarning.classList.remove("hidden");
    }
    renderPredictionResults(data);
  } catch (err) {
    predictError.textContent = err.message;
    predictError.classList.remove("hidden");
  } finally {
    testBtn.disabled = false;
    document.getElementById("testBtnText").textContent = "Test Image";
    document.getElementById("testSpinner").classList.add("hidden");
  }
});

function renderProbBars(probMap, topClass) {
  return Object.entries(probMap)
    .sort((a, b) => b[1] - a[1])
    .map(([cls, prob]) => {
      const pct = (prob * 100).toFixed(2);
      const isTop = cls === topClass;
      return `
        <div class="prob-row ${isTop ? "top" : ""}">
          <div class="prob-meta">
            <span class="prob-name">${CLASS_LABELS[cls] || cls}</span>
            <span class="prob-pct">${pct}%</span>
          </div>
          <div class="prob-track">
            <div class="prob-fill" style="width:${pct}%;background:${CLASS_COLORS[cls] || "#38bdf8"}"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderPredictionResults(data) {
  const { ensemble, models, classes } = data;

  document.getElementById("consensusEmpty").classList.add("hidden");
  document.getElementById("consensusBody").classList.remove("hidden");
  document.getElementById("resultsSection").classList.remove("hidden");

  document.getElementById("consensusClass").textContent =
    CLASS_LABELS[ensemble.predicted_class] || ensemble.predicted_class;
  document.getElementById("consensusConf").textContent = `${(ensemble.confidence * 100).toFixed(2)}%`;
  document.getElementById("consensusAgree").textContent = `${ensemble.agreement} models`;
  document.getElementById("ensembleBars").innerHTML = renderProbBars(
    ensemble.probabilities,
    ensemble.predicted_class
  );

  // Per-model cards
  const grid = document.getElementById("modelCardsGrid");
  grid.innerHTML = models
    .map(
      (m) => `
      <div class="card">
        <div class="model-card-head">
          <div>
            <div class="model-name">
              <span class="nav-dot" style="background:${m.color}"></span>
              ${m.name}
            </div>
            <div class="model-latency">${m.inference_ms} ms</div>
          </div>
          <span class="pred-badge">${CLASS_LABELS[m.predicted_class] || m.predicted_class} (${(m.confidence * 100).toFixed(1)}%)</span>
        </div>
        <div class="prob-bars">${renderProbBars(m.probabilities, m.predicted_class)}</div>
      </div>
    `
    )
    .join("");

  // Grouped Bar Chart
  const ctx = document.getElementById("predictCompareChart").getContext("2d");
  if (predictChartInstance) predictChartInstance.destroy();
  predictChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: classes.map((c) => CLASS_LABELS[c] || c),
      datasets: models.map((m) => ({
        label: m.name,
        data: classes.map((c) => +(m.probabilities[c] * 100).toFixed(2)),
        backgroundColor: m.color,
        borderRadius: 6,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#e2e8f0" } } },
      scales: {
        x: { ticks: { color: "#cbd5e1" }, grid: { color: "rgba(148,163,184,0.1)" } },
        y: {
          min: 0,
          max: 100,
          ticks: { color: "#cbd5e1", callback: (v) => v + "%" },
          grid: { color: "rgba(148,163,184,0.1)" },
        },
      },
    },
  });

  // Probability Matrix Table
  const table = document.getElementById("probMatrixTable");
  table.innerHTML = `
    <thead>
      <tr>
        <th>Model</th>
        ${classes.map((c) => `<th>${CLASS_LABELS[c] || c}</th>`).join("")}
        <th>Top Prediction</th>
      </tr>
    </thead>
    <tbody>
      ${models
        .map(
          (m) => `
        <tr>
          <td><strong>${m.name}</strong></td>
          ${classes
            .map((c) => {
              const isTop = c === m.predicted_class;
              return `<td class="${isTop ? "cell-best" : ""}">${(m.probabilities[c] * 100).toFixed(2)}%</td>`;
            })
            .join("")}
          <td>${CLASS_LABELS[m.predicted_class] || m.predicted_class}</td>
        </tr>
      `
        )
        .join("")}
    </tbody>
  `;
}

// --- Compare Page ---
function renderComparePage() {
  const metricKeys = [
    "Top-1 Accuracy",
    "Accuracy",
    "Balanced Accuracy",
    "Macro ROC-AUC (OvR)",
    "Weighted ROC-AUC (OvR)",
    "Matthews Corr Coef (MCC)",
    "Cohen's Kappa",
    "Log Loss",
  ];

  const table = document.getElementById("compareTable");
  table.innerHTML = `
    <thead>
      <tr>
        <th>Model</th>
        ${metricKeys.map((k) => `<th>${k}</th>`).join("")}
      </tr>
    </thead>
    <tbody>
      ${modelsData
        .map(
          (m) => `
        <tr>
          <td>
            <button class="toggle-btn" onclick="switchPage('model-eval','${m.id}')">${m.name}</button>
          </td>
          ${metricKeys
            .map((k) => {
              const val = m.overall_metrics?.[k];
              return `<td>${val != null ? val.toFixed(4) : "—"}</td>`;
            })
            .join("")}
        </tr>
      `
        )
        .join("")}
    </tbody>
  `;

  const chartMetrics = ["Top-1 Accuracy", "Balanced Accuracy", "Macro ROC-AUC (OvR)", "Matthews Corr Coef (MCC)", "Cohen's Kappa"];
  const ctx = document.getElementById("compareAllChart").getContext("2d");
  if (compareChartInstance) compareChartInstance.destroy();
  compareChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: chartMetrics,
      datasets: modelsData.map((m) => ({
        label: m.name,
        data: chartMetrics.map((k) => m.overall_metrics?.[k] ?? 0),
        backgroundColor: m.color,
        borderRadius: 6,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#e2e8f0" } } },
      scales: {
        x: { ticks: { color: "#cbd5e1" }, grid: { color: "rgba(148,163,184,0.1)" } },
        y: { min: 0.7, max: 1.0, ticks: { color: "#cbd5e1" }, grid: { color: "rgba(148,163,184,0.1)" } },
      },
    },
  });
}

// --- Individual Model Evaluation Page ---
function renderModelEvalPage(modelId) {
  const m = modelsData.find((x) => x.id === modelId);
  if (!m) return;

  const container = document.getElementById("modelEvalContent");
  const om = m.overall_metrics || {};
  const metaEntries = Object.entries(m.meta || {});
  const cm = m.confusion_matrix || { labels: [], matrix: [] };

  const maxCmVal = Math.max(1, ...cm.matrix.flat());

  container.innerHTML = `
    <header class="page-header">
      <div>
        <h1 style="display:flex;align-items:center;gap:10px;">
          <span class="nav-dot" style="background:${m.color};width:13px;height:13px;"></span>
          ${m.name} — Evaluation &amp; Performance
        </h1>
        <p>${m.subtitle}</p>
      </div>
      <button class="btn btn-secondary" onclick="switchPage('predict')">← Back to Live Test</button>
    </header>

    <div class="kpi-grid">
      ${[
        ["Top-1 Accuracy", om["Top-1 Accuracy"]],
        ["Balanced Acc", om["Balanced Accuracy"]],
        ["Macro ROC-AUC", om["Macro ROC-AUC (OvR)"]],
        ["MCC", om["Matthews Corr Coef (MCC)"]],
        ["Cohen's Kappa", om["Cohen's Kappa"]],
        ["Log Loss", om["Log Loss"]],
      ]
        .map(
          ([lbl, val]) => `
        <div class="kpi-card">
          <div class="kpi-label">${lbl}</div>
          <div class="kpi-value">${val != null ? val.toFixed(4) : "—"}</div>
        </div>
      `
        )
        .join("")}
    </div>

    <div class="meta-strip">
      ${metaEntries.map(([k, v]) => `<div class="meta-tag"><strong>${k}:</strong> ${v}</div>`).join("")}
    </div>

    <div class="eval-two-col">
      <div class="card">
        <div class="card-head-row">
          <h3>Interactive Per-Class Performance</h3>
          <div class="toggle-group">
            <button class="toggle-btn active" id="btnBarChart">Bar</button>
            <button class="toggle-btn" id="btnRadarChart">Radar</button>
          </div>
        </div>
        <div class="chart-wrap">
          <canvas id="evalPerClassChart"></canvas>
        </div>
      </div>

      <div class="card">
        <h3>Interactive Confusion Matrix</h3>
        <div class="table-wrap">
          <table class="cm-table">
            <thead>
              <tr>
                <th></th>
                ${cm.labels.map((l) => `<th>Pred: ${CLASS_LABELS[l] || l}</th>`).join("")}
              </tr>
            </thead>
            <tbody>
              ${cm.matrix
                .map((row, ri) => {
                  const rowSum = row.reduce((a, b) => a + b, 0) || 1;
                  return `
                    <tr>
                      <th class="cm-row-label">Actual: ${CLASS_LABELS[cm.labels[ri]] || cm.labels[ri]}</th>
                      ${row
                        .map((val, ci) => {
                          const intensity = 0.12 + 0.72 * (val / maxCmVal);
                          const bg =
                            ri === ci
                              ? `rgba(16, 185, 129, ${intensity})`
                              : val > 0
                              ? `rgba(239, 68, 68, ${Math.max(0.18, intensity)})`
                              : "rgba(30, 41, 59, 0.7)";
                          const pct = ((val / rowSum) * 100).toFixed(1);
                          return `<td class="cm-cell" style="background:${bg}" title="Actual: ${cm.labels[ri]} | Pred: ${cm.labels[ci]} (${val}/${rowSum} = ${pct}%)">${val}<span class="cm-sub">${pct}%</span></td>`;
                        })
                        .join("")}
                    </tr>
                  `;
                })
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>Per-Class Detailed Metrics</h3>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Class</th><th>Support</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th>
              <th>Precision</th><th>Recall</th><th>Specificity</th><th>F1-Score</th><th>ROC-AUC</th><th>PR-AUC</th>
            </tr>
          </thead>
          <tbody>
            ${(m.per_class || [])
              .map(
                (r) => `
              <tr>
                <td><strong>${CLASS_LABELS[r.class] || r.class}</strong></td>
                <td>${r.Support ?? ""}</td><td>${r.TP ?? ""}</td><td>${r.FP ?? ""}</td><td>${r.FN ?? ""}</td><td>${r.TN ?? ""}</td>
                <td>${r.Precision?.toFixed(4) ?? ""}</td>
                <td>${r["Recall (Sensitivity)"]?.toFixed(4) ?? ""}</td>
                <td>${r.Specificity?.toFixed(4) ?? ""}</td>
                <td class="cell-best">${r["F1-Score"]?.toFixed(4) ?? ""}</td>
                <td>${r["ROC-AUC"]?.toFixed(4) ?? ""}</td>
                <td>${r["PR-AUC"]?.toFixed(4) ?? ""}</td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3>Evaluation Plots &amp; Training Curves (Click to Zoom)</h3>
      <div class="plots-grid">
        ${(m.plots || [])
          .map(
            (p) => `
          <div class="plot-item" onclick="openLightbox('/eval-assets/${m.id}/${encodeURIComponent(p.filename)}', '${m.name} — ${p.label}')">
            <img src="/eval-assets/${m.id}/${encodeURIComponent(p.filename)}" alt="${p.label}" loading="lazy" />
            <div class="plot-caption">${p.label}</div>
          </div>
        `
          )
          .join("")}
      </div>
    </div>

    ${
      m.misclassified && m.misclassified.length
        ? `
      <div class="card">
        <div class="card-head-row">
          <h3>Misclassified Validation Samples (${m.misclassified.length})</h3>
          <input id="misclassFilter" class="filter-input" type="text" placeholder="Filter by class or filename..." />
        </div>
        <div class="table-wrap">
          <table id="misclassTable" class="data-table"></table>
        </div>
      </div>
    `
        : ""
    }

    <div class="card">
      <div class="card-head-row">
        <h3>Original Evaluation Report (Markdown)</h3>
        <button class="toggle-btn" id="toggleRawMdBtn">Show / Hide</button>
      </div>
      <pre id="rawMdBox" class="raw-md hidden"></pre>
    </div>
  `;

  // Render Per-Class Chart (Bar or Radar)
  function drawEvalChart(type) {
    const ctx = document.getElementById("evalPerClassChart").getContext("2d");
    if (evalChartInstance) evalChartInstance.destroy();
    const pc = m.per_class || [];
    const labels = pc.map((r) => CLASS_LABELS[r.class] || r.class);
    const metrics = [
      { key: "Precision", color: "#38bdf8" },
      { key: "Recall (Sensitivity)", color: "#10b981" },
      { key: "F1-Score", color: "#f59e0b" },
      { key: "ROC-AUC", color: "#a855f7" },
    ];
    evalChartInstance = new Chart(ctx, {
      type,
      data: {
        labels,
        datasets: metrics.map((mt) => ({
          label: mt.key,
          data: pc.map((r) => r[mt.key] ?? 0),
          backgroundColor: type === "radar" ? mt.color + "33" : mt.color,
          borderColor: mt.color,
          borderWidth: 2,
          borderRadius: 5,
        })),
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: "#e2e8f0" } } },
        scales:
          type === "bar"
            ? {
                x: { ticks: { color: "#cbd5e1" }, grid: { color: "rgba(148,163,184,0.1)" } },
                y: { min: 0.6, max: 1.0, ticks: { color: "#cbd5e1" }, grid: { color: "rgba(148,163,184,0.1)" } },
              }
            : {
                r: {
                  min: 0.6,
                  max: 1.0,
                  ticks: { color: "#cbd5e1", backdropColor: "transparent" },
                  pointLabels: { color: "#e2e8f0" },
                  grid: { color: "rgba(148,163,184,0.2)" },
                },
              },
      },
    });
  }

  drawEvalChart("bar");
  document.getElementById("btnBarChart").addEventListener("click", (e) => {
    e.target.classList.add("active");
    document.getElementById("btnRadarChart").classList.remove("active");
    drawEvalChart("bar");
  });
  document.getElementById("btnRadarChart").addEventListener("click", (e) => {
    e.target.classList.add("active");
    document.getElementById("btnBarChart").classList.remove("active");
    drawEvalChart("radar");
  });

  // Misclassified table filter
  if (m.misclassified && m.misclassified.length) {
    const renderMisclass = (q = "") => {
      const ql = q.toLowerCase();
      const rows = m.misclassified.filter(
        (r) =>
          !ql ||
          r.true.toLowerCase().includes(ql) ||
          r.pred.toLowerCase().includes(ql) ||
          r.filename.toLowerCase().includes(ql)
      );
      document.getElementById("misclassTable").innerHTML = `
        <thead>
          <tr><th>#</th><th>True Class</th><th>Predicted</th><th>Confidence</th><th>Image Filename</th></tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (r) => `
            <tr>
              <td>${r.rank}</td>
              <td>${CLASS_LABELS[r.true] || r.true}</td>
              <td style="color:#fca5a5">${CLASS_LABELS[r.pred] || r.pred}</td>
              <td>${r.confidence}%</td>
              <td><code>${r.filename}</code></td>
            </tr>
          `
            )
            .join("")}
        </tbody>
      `;
    };
    renderMisclass();
    document.getElementById("misclassFilter").addEventListener("input", (e) => renderMisclass(e.target.value));
  }

  // Raw markdown toggle
  const rawMdBox = document.getElementById("rawMdBox");
  rawMdBox.textContent = m.raw_markdown || "";
  document.getElementById("toggleRawMdBtn").addEventListener("click", () => {
    rawMdBox.classList.toggle("hidden");
  });
}

// --- Lightbox ---
function openLightbox(src, caption) {
  document.getElementById("lightboxImg").src = src;
  document.getElementById("lightboxCaption").textContent = caption;
  document.getElementById("lightbox").classList.remove("hidden");
}
document.getElementById("lightboxClose").addEventListener("click", () => {
  document.getElementById("lightbox").classList.add("hidden");
});
document.getElementById("lightbox").addEventListener("click", (e) => {
  if (e.target.id === "lightbox") document.getElementById("lightbox").classList.add("hidden");
});

initApp();
