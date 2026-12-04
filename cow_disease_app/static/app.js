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
let calibrationReport = null;
let selectedImageDataUrl = null;
let predictChartInstance = null;
let compareChartInstance = null;
let compareCalChartInstance = null;
let m4SizeChartInstance = null;
let evalChartInstance = null;
let lastPredictionData = null;

// --- Theme (Light / Dark) ---
function getChartTheme() {
  const isLight = document.documentElement.dataset.theme === "light";
  return {
    text: isLight ? "#1e293b" : "#e2e8f0",
    tick: isLight ? "#475569" : "#cbd5e1",
    grid: isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(148, 163, 184, 0.12)",
  };
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("cow_ai_theme", theme);
  const icon = document.getElementById("themeToggleIcon");
  const txt = document.getElementById("themeToggleText");
  if (icon && txt) {
    icon.textContent = theme === "light" ? "🌙" : "☀️";
    txt.textContent = theme === "light" ? "Dark Mode" : "Light Mode";
  }
  if (modelsData.length) renderComparePage();
  if (lastPredictionData) renderPredictionResults(lastPredictionData);
  const activeEval = document.querySelector(".nav-item.active[data-model]");
  if (activeEval) renderModelEvalPage(activeEval.dataset.model);
  if (document.getElementById("page-admin")?.classList.contains("active")) renderAdminPortal();
  if (document.getElementById("page-governance")?.classList.contains("active")) renderGovernancePage();
  if (document.getElementById("page-m4")?.classList.contains("active")) renderM4Page();
}

document.getElementById("themeToggleBtn")?.addEventListener("click", () => {
  const cur = document.documentElement.dataset.theme === "light" ? "dark" : "light";
  applyTheme(cur);
});
applyTheme(localStorage.getItem("cow_ai_theme") || "dark");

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
    if (pageId === "admin") renderAdminPortal();
    if (pageId === "governance") renderGovernancePage();
    if (pageId === "m4") renderM4Page();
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
  calibrationReport = data.calibration_report || null;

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
const qualityBadge = document.getElementById("qualityBadge");
const detectionBadge = document.getElementById("detectionBadge");
const metadataBadge = document.getElementById("metadataBadge");
const lineageBadge = document.getElementById("lineageBadge");
let selectedFilename = "uploaded_image";

function handleFile(file) {
  if (!file || !file.type.startsWith("image/")) return;
  selectedFilename = file.name || "uploaded_image";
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
    qualityBadge.classList.add("hidden");
    detectionBadge.classList.add("hidden");
    metadataBadge.classList.add("hidden");
    lineageBadge.classList.add("hidden");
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
  qualityBadge.classList.add("hidden");
  detectionBadge.classList.add("hidden");
  metadataBadge.classList.add("hidden");
  lineageBadge.classList.add("hidden");
});

testBtn.addEventListener("click", async () => {
  if (!selectedImageDataUrl) return;
  testBtn.disabled = true;
  document.getElementById("testBtnText").textContent = "Testing...";
  document.getElementById("testSpinner").classList.remove("hidden");
  predictError.classList.add("hidden");
  predictWarning.classList.add("hidden");
  qualityBadge.classList.add("hidden");
  detectionBadge.classList.add("hidden");
  metadataBadge.classList.add("hidden");
  lineageBadge.classList.add("hidden");

  try {
    const userMeta = {
      filename: selectedFilename,
      animal_id: document.getElementById("metaAnimalId").value.trim(),
      farm_id: document.getElementById("metaFarmId").value.trim(),
      camera_source: document.getElementById("metaCamera").value.trim(),
    };
    const simulateTamper = Boolean(document.getElementById("simulateTamperToggle")?.checked);
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: selectedImageDataUrl, metadata: userMeta, simulate_tamper: simulateTamper }),
    });
    const data = await res.json();
    if (data.quality) {
      const q = data.quality;
      const calTxt = data.image_calibration ? ` | Contrast: ${data.image_calibration.contrast_std}` : "";
      qualityBadge.textContent = `Quality Gate (${q.quality_pass ? "PASS" : "FAIL"}): ${q.resolution} | Blur: ${q.blur_score} | Brightness: ${q.brightness_score}${calTxt}`;
      qualityBadge.classList.toggle("fail", !q.quality_pass);
      qualityBadge.classList.remove("hidden");
    }
    if (data.metadata) {
      const md = data.metadata;
      const parts = [`ID: ${md.request_id}`, `SHA256: ${md.image_sha256}`, `Size: ${(md.file_size_bytes / 1024).toFixed(1)} KB`];
      if (md.animal_id) parts.push(`Animal: ${md.animal_id}`);
      if (md.farm_id) parts.push(`Farm: ${md.farm_id}`);
      if (md.exif && Object.keys(md.exif).length) parts.push(`EXIF: ${Object.keys(md.exif).join(", ")}`);
      metadataBadge.textContent = `Metadata Attached: ${parts.join(" | ")}`;
      metadataBadge.classList.remove("hidden");
    }
    if (data.model_lineage) {
      const lin = data.model_lineage;
      const cnt = (lin.models || []).length;
      lineageBadge.textContent = `Model Lineage Stamped: Ed25519 PubKey ${lin.pub_key_fingerprint || "—"} | ${cnt} FP32 + ${cnt} INT8 SHA-256 hashes logged`;
      lineageBadge.classList.remove("hidden");
    }
    if (!res.ok) {
      document.getElementById("consensusEmpty").classList.remove("hidden");
      document.getElementById("consensusBody").classList.add("hidden");
      document.getElementById("resultsSection").classList.add("hidden");
      if (data.security_block && data.tamper_demo) {
        const casesTxt = (data.tamper_demo.cases || [])
          .map((c) => `${c.case}: ${c.trusted ? "TRUSTED" : "BLOCKED"} (${c.error})`)
          .join(" | ");
        predictWarning.textContent = `Tamper Audit Details (${data.tamper_demo.filename}): ${casesTxt}`;
        predictWarning.classList.remove("hidden");
      }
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
    if (data.warning || data.hitl_required) {
      const msgs = [];
      if (data.warning) msgs.push(data.warning);
      if (data.hitl_required) {
        msgs.push(`Human-in-the-Loop Review Flagged (${(data.hitl_reasons || []).join(", ")}) — CAIO can approve or override in Admin Portal.`);
      }
      predictWarning.textContent = msgs.join(" | ");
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
  lastPredictionData = data;
  const { ensemble, models, classes } = data;
  const ct = getChartTheme();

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
      plugins: { legend: { labels: { color: ct.text } } },
      scales: {
        x: { ticks: { color: ct.tick }, grid: { color: ct.grid } },
        y: {
          min: 0,
          max: 100,
          ticks: { color: ct.tick, callback: (v) => v + "%" },
          grid: { color: ct.grid },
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

  // Live FP32 vs. Signed INT8 Edge Comparison
  const liveEdgeCard = document.getElementById("liveEdgeCard");
  const edgeRows = data.fp32_vs_int8 || [];
  if (liveEdgeCard && edgeRows.length) {
    liveEdgeCard.classList.remove("hidden");
    const badge = document.getElementById("liveSignedBadge");
    badge.className = `status-pill ${data.boot_trusted ? "pass" : "fail"}`;
    badge.textContent = data.boot_trusted ? "Signed Weights Verified (Ed25519 ✓)" : "Untrusted Weights";

    const ensMatch = data.int8_ensemble && data.int8_ensemble.predicted_class === ensemble.predicted_class;
    const ensRow = data.int8_ensemble
      ? `
        <tr style="border-top:2px solid var(--border);background:rgba(16,185,129,0.06);">
          <td><strong>4-Model Ensemble</strong></td>
          <td><strong>${CLASS_LABELS[ensemble.predicted_class] || ensemble.predicted_class}</strong> (${(ensemble.confidence * 100).toFixed(2)}%)</td>
          <td>—</td>
          <td><strong>${CLASS_LABELS[data.int8_ensemble.predicted_class] || data.int8_ensemble.predicted_class}</strong> (${(data.int8_ensemble.confidence * 100).toFixed(2)}%)</td>
          <td>—</td>
          <td>—</td>
          <td><span class="status-pill ${ensMatch ? "pass" : "warn"}">${ensMatch ? "✓ Match" : "≠ Diff"}</span></td>
        </tr>
      `
      : "";

    document.getElementById("liveEdgeCompareTable").innerHTML = `
      <thead>
        <tr>
          <th>Model</th><th>FP32 Prediction</th><th>FP32 ms</th>
          <th>INT8 Edge Prediction</th><th>INT8 ms</th><th>Max Prob &Delta;</th><th>Agreement</th>
        </tr>
      </thead>
      <tbody>
        ${edgeRows
          .map(
            (r) => `
          <tr>
            <td><strong>${r.name}</strong></td>
            <td>${CLASS_LABELS[r.fp32_pred] || r.fp32_pred} (${(r.fp32_conf * 100).toFixed(2)}%)</td>
            <td>${r.fp32_ms}</td>
            <td>${CLASS_LABELS[r.int8_pred] || r.int8_pred} (${(r.int8_conf * 100).toFixed(2)}%)</td>
            <td>${r.int8_ms}</td>
            <td>${(r.max_prob_diff * 100).toFixed(2)}%</td>
            <td><span class="status-pill ${r.match ? "pass" : "warn"}">${r.match ? "✓ Match" : "≠ Diff"}</span></td>
          </tr>
        `
          )
          .join("")}
        ${ensRow}
      </tbody>
    `;
  } else if (liveEdgeCard) {
    liveEdgeCard.classList.add("hidden");
  }

  // Live M1 Explainability & Shortcut Card
  const liveM1Card = document.getElementById("liveM1Card");
  if (data.m1 && liveM1Card) {
    const out = data.m1;
    liveM1Card.classList.remove("hidden");
    const banner = document.getElementById("liveM1Banner");
    banner.className = out.verdict === "PASS" ? "detection-badge" : out.verdict === "BLOCK_SHORTCUT" ? "error-box" : "warning-box";
    banner.textContent = `${out.verdict_label} — ${out.recommended_action} (Animal Heatmap Focus: ${out.foreground_focus_pct}%)`;
    const panels = [
      { title: "Original", src: out.images.original, desc: `${CLASS_LABELS[out.original.predicted_class] || out.original.predicted_class} (${(out.original.confidence * 100).toFixed(1)}%)` },
      { title: "Grad-CAM Heatmap", src: out.images.gradcam, desc: `Animal Focus: ${out.foreground_focus_pct}%` },
      { title: "Animal-Only (BG Masked)", src: out.images.animal_only, desc: `${CLASS_LABELS[out.animal_only.predicted_class] || out.animal_only.predicted_class} (${(out.animal_only.confidence * 100).toFixed(1)}%)` },
      { title: "Background-Only", src: out.images.background_only, desc: `${CLASS_LABELS[out.background_only.predicted_class] || out.background_only.predicted_class} (${(out.background_only.confidence * 100).toFixed(1)}%)` },
    ];
    document.getElementById("liveM1Grid").innerHTML = panels
      .map(
        (p) => `
        <div class="m1-panel">
          <img src="${p.src}" alt="${p.title}" onclick="openLightbox('${p.src}','M1 Auto-Audit — ${p.title}')" />
          <div class="m1-panel-body">
            <div class="m1-panel-title">${p.title}</div>
            <div style="color:var(--muted)">${p.desc}</div>
          </div>
        </div>
      `
      )
      .join("");
  } else if (liveM1Card) {
    liveM1Card.classList.add("hidden");
  }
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

  const ct = getChartTheme();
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
      plugins: { legend: { labels: { color: ct.text } } },
      scales: {
        x: { ticks: { color: ct.tick }, grid: { color: ct.grid } },
        y: { min: 0.7, max: 1.0, ticks: { color: ct.tick }, grid: { color: ct.grid } },
      },
    },
  });

  // Fitted Temperature Scaling & Top-K Calibration Table
  const calRows = calibrationReport?.models || [];
  const calTable = document.getElementById("compareCalTable");
  if (calTable) {
    if (!calRows.length) {
      calTable.innerHTML = `<tbody><tr><td style="color:var(--muted)">No calibration_report.json available.</td></tr></tbody>`;
    } else {
      calTable.innerHTML = `
        <thead>
          <tr>
            <th>Model</th>
            <th>Optimal T*</th>
            <th>Top-1 Acc</th>
            <th>Top-2 Acc</th>
            <th>Top-3 Acc</th>
            <th>Log Loss (Before &rarr; After)</th>
            <th>ECE (Before &rarr; After)</th>
          </tr>
        </thead>
        <tbody>
          ${calRows
            .map((r) => {
              const meta = modelsData.find((m) => m.id === r.model);
              const displayName = meta ? meta.name : r.model;
              return `
                <tr>
                  <td><button class="toggle-btn" onclick="switchPage('model-eval','${r.model}')">${displayName}</button></td>
                  <td><strong>${Number(r.applied_T).toFixed(3)}</strong></td>
                  <td>${Number(r.top1_acc).toFixed(4)}</td>
                  <td>${Number(r.top2_acc).toFixed(4)}</td>
                  <td>${Number(r.top3_acc).toFixed(4)}</td>
                  <td>${Number(r.nll_before).toFixed(4)} &rarr; <strong class="cell-best">${Number(r.nll_after).toFixed(4)}</strong></td>
                  <td>${Number(r.ece_before).toFixed(4)} &rarr; <strong class="cell-best">${Number(r.ece_after).toFixed(4)}</strong></td>
                </tr>
              `;
            })
            .join("")}
        </tbody>
      `;
    }
  }

  // Calibration Impact Chart: Log Loss & ECE (Before vs After)
  const calCanvas = document.getElementById("compareCalChart");
  if (calCanvas && calRows.length) {
    const calCtx = calCanvas.getContext("2d");
    if (compareCalChartInstance) compareCalChartInstance.destroy();
    const labels = calRows.map((r) => modelsData.find((m) => m.id === r.model)?.name || r.model);
    compareCalChartInstance = new Chart(calCtx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          { label: "Log Loss Before", data: calRows.map((r) => r.nll_before), backgroundColor: "#f97316", borderRadius: 5 },
          { label: "Log Loss After", data: calRows.map((r) => r.nll_after), backgroundColor: "#10b981", borderRadius: 5 },
          { label: "ECE Before", data: calRows.map((r) => r.ece_before), backgroundColor: "#a855f7", borderRadius: 5 },
          { label: "ECE After", data: calRows.map((r) => r.ece_after), backgroundColor: "#38bdf8", borderRadius: 5 },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: ct.text } } },
        scales: {
          x: { ticks: { color: ct.tick }, grid: { color: ct.grid } },
          y: { min: 0, ticks: { color: ct.tick }, grid: { color: ct.grid } },
        },
      },
    });
  }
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
        plugins: { legend: { labels: { color: getChartTheme().text } } },
        scales:
          type === "bar"
            ? {
                x: { ticks: { color: getChartTheme().tick }, grid: { color: getChartTheme().grid } },
                y: { min: 0.6, max: 1.0, ticks: { color: getChartTheme().tick }, grid: { color: getChartTheme().grid } },
              }
            : {
                r: {
                  min: 0.6,
                  max: 1.0,
                  ticks: { color: getChartTheme().tick, backdropColor: "transparent" },
                  pointLabels: { color: getChartTheme().text },
                  grid: { color: getChartTheme().grid },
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

// --- CAIO Admin Portal ---
let adminChartInstance = null;

async function renderAdminPortal() {
  const container = document.getElementById("adminPortalContent");
  container.innerHTML = `<div class="empty-state">Loading Chief AI Officer Governance Portal...</div>`;

  const res = await fetch("/api/admin/status");
  const data = await res.json();
  const s = data.summary || {};
  const registry = data.registry || [];
  const lineage = data.lineage || {};
  const lineageModels = lineage.models || [];
  const logs = data.logs || [];

  container.innerHTML = `
    <header class="page-header">
      <div>
        <h1>Chief AI Officer (CAIO) Admin Portal</h1>
        <p>Live governance view: DVC model integrity, probability calibration, pipeline gate funnel, and inference audit metadata.</p>
      </div>
      <button class="btn btn-secondary" onclick="renderAdminPortal()">↻ Refresh Status</button>
    </header>

    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Total Inferences</div><div class="kpi-value">${s.total_requests ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Passed All Gates</div><div class="kpi-value" style="color:#6ee7b7">${s.passed ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Quality Rejected</div><div class="kpi-value" style="color:#fca5a5">${s.rejected_quality ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">No-Cow Rejected</div><div class="kpi-value" style="color:#fca5a5">${s.rejected_no_cow ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Security Blocked</div><div class="kpi-value" style="color:#ef4444">${s.blocked_tamper ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Warnings Issued</div><div class="kpi-value" style="color:#fde68a">${s.warnings_count ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Pending HITL Review</div><div class="kpi-value" style="color:#f59e0b">${s.pending_review ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">CAIO Reviewed</div><div class="kpi-value" style="color:#38bdf8">${s.reviewed_count ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Avg Latency</div><div class="kpi-value">${s.avg_latency_ms ?? 0} ms</div></div>
      <div class="kpi-card"><div class="kpi-label">DVC Verified Models</div><div class="kpi-value">${s.dvc_verified_count ?? 0}/${s.active_models ?? 4}</div></div>
      <div class="kpi-card"><div class="kpi-label">Boot Signed (M4)</div><div class="kpi-value" style="color:#10b981">${s.boot_signed_trusted ?? 0}/${s.boot_signed_total ?? 8}</div></div>
    </div>

    <div class="eval-two-col">
      <div class="card">
        <h3>Pipeline Gate Funnel</h3>
        <div class="chart-wrap"><canvas id="adminFunnelChart"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head-row">
          <h3>Temperature Calibration Control</h3>
          <button id="saveCalBtn" class="btn btn-primary">Save Calibration</button>
        </div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:0;">Adjust temperature scaling (T &gt; 1 softens overconfident logits; T &lt; 1 sharpens).</p>
        <div class="cal-grid">
          ${registry
            .map(
              (m) => `
            <div class="cal-item">
              <div style="display:flex;justify-content:space-between;font-size:13px;">
                <strong>${m.name}</strong>
                <span id="calVal-${m.id}">T = ${Number(m.temperature).toFixed(2)}</span>
              </div>
              <input type="range" min="0.5" max="3.0" step="0.05" value="${m.temperature}" data-cal-id="${m.id}"
                oninput="document.getElementById('calVal-${m.id}').textContent='T = '+Number(this.value).toFixed(2)" />
            </div>
          `
            )
            .join("")}
        </div>
        <div id="calSaveMsg" class="detection-badge hidden"></div>
      </div>
    </div>

    <div class="card">
      <h3>Model Registry &amp; DVC Versioning Status</h3>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Model</th><th>DVC Status</th><th>Boot Signature (Ed25519)</th><th>Size</th><th>MD5 Checksum</th>
              <th>Top-1 Acc</th><th>Log Loss</th><th>Temp (T)</th><th>DVC Pointer</th>
            </tr>
          </thead>
          <tbody>
            ${registry
              .map(
                (m) => `
              <tr>
                <td><strong>${m.name}</strong></td>
                <td><span class="status-pill ${m.dvc_verified ? "pass" : "fail"}">${m.dvc_verified ? "DVC Verified" : "Unverified"}</span></td>
                <td>
                  <span class="status-pill ${m.fp32_signed_verified ? "pass" : "fail"}">FP32 ${m.fp32_signed_verified ? "✓" : "✗"}</span>
                  <span class="status-pill ${m.int8_signed_verified ? "pass" : "fail"}">INT8 ${m.int8_signed_verified ? "✓" : "✗"}</span>
                </td>
                <td>${m.size_mb} MB</td>
                <td><code>${(m.md5 || "").slice(0, 12)}...</code></td>
                <td>${m.top1_accuracy != null ? m.top1_accuracy.toFixed(4) : "—"}</td>
                <td>${m.log_loss != null ? m.log_loss.toFixed(4) : "—"}</td>
                <td>${Number(m.temperature).toFixed(2)}</td>
                <td><code>${m.dvc_file || "—"}</code></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-head-row">
        <h3>Model Lineage &amp; Provenance Chain (Dataset &rarr; Backbone &rarr; FP32 &rarr; Calibration &rarr; INT8 &rarr; Ed25519)</h3>
        <button class="toggle-btn" id="toggleLineageJsonBtn">View Full Lineage JSON</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Model</th><th>Dataset &amp; Training</th><th>FP32 Checkpoint (DVC + SHA-256)</th>
              <th>Calibration (T*)</th><th>INT8 Edge Derivative (Parent Link)</th><th>Trust</th>
            </tr>
          </thead>
          <tbody>
            ${lineageModels
              .map((lm) => {
                const tr = lm.training || {};
                const fp = lm.fp32_artifact || {};
                const cal = lm.calibration || {};
                const i8 = lm.int8_edge_artifact || {};
                return `
                  <tr>
                    <td><strong>${lm.name}</strong><br/><span style="font-size:11.5px;color:var(--muted)">${tr.architecture || ""}</span></td>
                    <td style="font-size:12px;">
                      <code>${lm.dataset?.name || ""}</code> (${lm.dataset?.train_samples}/${lm.dataset?.val_samples})<br/>
                      <span style="color:var(--muted)">${tr.generated || ""} · ${tr.hyperparameters || ""}</span>
                    </td>
                    <td style="font-size:12px;">
                      DVC MD5: <code>${(fp.dvc_md5 || "—").slice(0, 12)}</code><br/>
                      SHA-256: <code>${(fp.sha256 || "—").slice(0, 12)}</code> (${fp.size_mb} MB)
                    </td>
                    <td style="font-size:12px;">
                      <strong>T = ${cal.active_temperature ?? "—"}</strong><br/>
                      ECE: ${cal.ece_before ?? "—"} &rarr; ${cal.ece_after ?? "—"}
                    </td>
                    <td style="font-size:12px;">
                      Parent: <code>${(i8.parent_fp32_sha256 || "—").slice(0, 12)}</code><br/>
                      INT8 SHA: <code>${(i8.sha256 || "—").slice(0, 12)}</code> (-${i8.size_reduction_pct ?? 0}%)
                    </td>
                    <td><span class="status-pill ${fp.signed_trusted && i8.signed_trusted ? "pass" : "fail"}">${fp.signed_trusted && i8.signed_trusted ? "Ed25519 ✓" : "Untrusted"}</span></td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      </div>
      <pre id="lineageJsonBox" class="raw-md hidden" style="margin-top:12px;"></pre>
    </div>

    <div class="card">
      <div class="card-head-row">
        <h3>Human-in-the-Loop (HITL) — CAIO Decision Queue</h3>
      </div>
      <p style="font-size:12.5px;color:var(--muted);margin-top:0;">Cases with low confidence (&lt;75%), model disagreement (&lt;3/4), or warnings are flagged for CAIO / Veterinarian sign-off or override.</p>
      <div class="table-wrap">
        <table id="hitlQueueTable" class="data-table"></table>
      </div>
    </div>

    <div class="card">
      <div class="card-head-row">
        <h3>Inference Audit Log &amp; Metadata (${logs.length})</h3>
        <input id="auditFilterInput" class="filter-input" type="text" placeholder="Filter by status, animal, farm, class..." />
      </div>
      <div class="table-wrap">
        <table id="auditLogTable" class="data-table"></table>
      </div>
      <pre id="auditDetailBox" class="raw-md hidden" style="margin-top:14px;"></pre>
    </div>
  `;

  // Funnel Chart
  const ctx = document.getElementById("adminFunnelChart").getContext("2d");
  if (adminChartInstance) adminChartInstance.destroy();
  adminChartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["Passed All Gates", "Rejected: Quality Gate", "Rejected: No Cow"],
      datasets: [
        {
          data: [s.passed || 0, s.rejected_quality || 0, s.rejected_no_cow || 0],
          backgroundColor: ["#10b981", "#f59e0b", "#ef4444"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: getChartTheme().text } } },
    },
  });

  // Save Calibration handler
  document.getElementById("saveCalBtn").addEventListener("click", async () => {
    const temps = {};
    document.querySelectorAll("input[data-cal-id]").forEach((inp) => {
      temps[inp.dataset.calId] = parseFloat(inp.value);
    });
    const r = await fetch("/api/admin/calibration", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ temperatures: temps }),
    });
    if (r.ok) {
      const msg = document.getElementById("calSaveMsg");
      msg.textContent = "Calibration temperatures saved & active for all live predictions.";
      msg.classList.remove("hidden");
    }
  });

  // Audit Log table
  const renderAuditTable = (q = "") => {
    const ql = q.toLowerCase();
    const filtered = logs.filter((r) => !ql || JSON.stringify(r).toLowerCase().includes(ql));
    const tbl = document.getElementById("auditLogTable");
    if (!filtered.length) {
      tbl.innerHTML = `<tbody><tr><td style="color:var(--muted)">No inference events logged yet. Run a test on Live Image Test.</td></tr></tbody>`;
      return;
    }
    tbl.innerHTML = `
      <thead>
        <tr>
          <th>Timestamp (UTC)</th><th>Status</th><th>Animal / Farm</th>
          <th>Quality</th><th>Prediction</th><th>Latency</th><th>Inspect</th>
        </tr>
      </thead>
      <tbody>
        ${filtered
          .map((r, idx) => {
            const st = r.status || "";
            const pillCls = st === "PASSED" ? "pass" : st === "REJECTED_QUALITY" ? "warn" : "fail";
            const md = r.metadata || {};
            const qual = r.quality || {};
            const ens = r.ensemble;
            const predTxt = ens ? `${CLASS_LABELS[ens.predicted_class] || ens.predicted_class} (${(ens.confidence * 100).toFixed(1)}%)` : "—";
            return `
              <tr>
                <td>${(r.timestamp_utc || "").replace("T", " ").slice(0, 19)}</td>
                <td><span class="status-pill ${pillCls}">${st}</span></td>
                <td>${md.animal_id || "—"} / ${md.farm_id || "—"}</td>
                <td>${qual.resolution || "—"} | Blur ${qual.blur_score ?? "—"}</td>
                <td>${predTxt}</td>
                <td>${r.total_latency_ms ?? "—"} ms</td>
                <td><button class="toggle-btn" onclick="inspectAuditRow(${idx})">JSON</button></td>
              </tr>
            `;
          })
          .join("")}
      </tbody>
    `;
    window._filteredAuditLogs = filtered;
  };
  renderAuditTable();
  document.getElementById("auditFilterInput").addEventListener("input", (e) => renderAuditTable(e.target.value));

  const linBox = document.getElementById("lineageJsonBox");
  if (linBox) linBox.textContent = JSON.stringify(lineage, null, 2);
  document.getElementById("toggleLineageJsonBtn")?.addEventListener("click", () => {
    linBox?.classList.toggle("hidden");
  });

  // HITL Queue
  const passedLogs = logs.filter((r) => r.status === "PASSED");
  const hitlTbl = document.getElementById("hitlQueueTable");
  if (!passedLogs.length) {
    hitlTbl.innerHTML = `<tbody><tr><td style="color:var(--muted)">No passed predictions yet to review.</td></tr></tbody>`;
  } else {
    hitlTbl.innerHTML = `
      <thead>
        <tr>
          <th>Cow Photo</th><th>Request / Animal</th><th>AI Ensemble &amp; Model Votes</th><th>Flag Reason</th>
          <th>CAIO Decision</th><th>Final Label</th><th>Notes &amp; Action</th>
        </tr>
      </thead>
      <tbody>
        ${passedLogs
          .map((r) => {
            const rid = r.request_id;
            const md = r.metadata || {};
            const ens = r.ensemble || {};
            const dec = r.hitl_decision;
            const flagTxt = r.hitl_required ? (r.hitl_reasons || []).join(", ") : "Routine";
            const statusPill = dec
              ? `<span class="status-pill pass">${dec.decision}</span>`
              : r.hitl_required
              ? `<span class="status-pill warn">NEEDS REVIEW</span>`
              : `<span class="status-pill">AUTO-OK</span>`;
            const curLabel = dec?.final_label || ens.predicted_class || "healthy";
            const imgThumb = md.image_url
              ? `<img src="${md.image_url}" alt="Cow" style="width:62px;height:62px;object-fit:cover;border-radius:8px;cursor:zoom-in;border:1px solid var(--border);" onclick="openLightbox('${md.image_url}','${rid} — Cow Photo')" />`
              : "—";
            const camThumb = r.m1_summary?.gradcam_url
              ? `<img src="${r.m1_summary.gradcam_url}" alt="Grad-CAM" title="Grad-CAM (${r.m1_summary.verdict}, Focus ${r.m1_summary.foreground_focus_pct}%)" style="width:62px;height:62px;object-fit:cover;border-radius:8px;cursor:zoom-in;border:1px solid var(--accent);margin-left:6px;" onclick="openLightbox('${r.m1_summary.gradcam_url}','${rid} — Grad-CAM (${r.m1_summary.verdict})')" />`
              : "";
            const votesTxt = (r.models_summary || [])
              .map((mv) => `${mv.name}: ${CLASS_LABELS[mv.predicted_class] || mv.predicted_class} (${(mv.confidence * 100).toFixed(0)}%)`)
              .join("<br/>");
            return `
              <tr>
                <td><div style="display:flex;align-items:center;">${imgThumb}${camThumb}</div></td>
                <td><code>${rid}</code><br/><span style="font-size:12px;color:var(--muted)">${md.animal_id || "—"} / ${md.farm_id || "—"}</span></td>
                <td>
                  <strong>${CLASS_LABELS[ens.predicted_class] || ens.predicted_class}</strong> (${((ens.confidence || 0) * 100).toFixed(1)}%, ${ens.agreement || ""})
                  <div style="font-size:11.5px;color:var(--muted);margin-top:4px;">${votesTxt}</div>
                </td>
                <td style="font-size:12px;color:var(--muted)">${flagTxt}</td>
                <td>${statusPill}</td>
                <td>
                  <select id="hitl-label-${rid}" class="filter-input" style="min-width:130px;padding:4px 8px;">
                    ${Object.entries(CLASS_LABELS)
                      .map(([k, lbl]) => `<option value="${k}" ${k === curLabel ? "selected" : ""}>${lbl}</option>`)
                      .join("")}
                  </select>
                </td>
                <td>
                  <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
                    <input id="hitl-notes-${rid}" class="filter-input" style="min-width:140px;padding:4px 8px;" placeholder="Doctor / CAIO notes..." value="${dec?.reviewer_notes || ""}" />
                    <button class="toggle-btn active" onclick="submitHitlDecision('${rid}','APPROVED')">Approve</button>
                    <button class="toggle-btn" onclick="submitHitlDecision('${rid}','OVERRIDDEN')">Override</button>
                    <button class="toggle-btn" onclick="submitHitlDecision('${rid}','ESCALATED')">Escalate</button>
                  </div>
                </td>
              </tr>
            `;
          })
          .join("")}
      </tbody>
    `;
  }
}

window.submitHitlDecision = async function (requestId, decision) {
  const finalLabel = document.getElementById(`hitl-label-${requestId}`)?.value || "";
  const notes = document.getElementById(`hitl-notes-${requestId}`)?.value || "";
  const res = await fetch("/api/admin/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      request_id: requestId,
      decision,
      final_label: finalLabel,
      reviewer_notes: notes,
    }),
  });
  if (res.ok) renderAdminPortal();
};

window.inspectAuditRow = function (idx) {
  const box = document.getElementById("auditDetailBox");
  const item = (window._filteredAuditLogs || [])[idx];
  if (!item) return;
  box.textContent = JSON.stringify(item, null, 2);
  box.classList.remove("hidden");
};

// --- Model Governance (M1: Explainability & Shortcut Audit) ---
let m1ImageDataUrl = null;
let lastM1Result = null;

async function renderGovernancePage() {
  const container = document.getElementById("governanceContent");
  container.innerHTML = `<div class="empty-state">Loading Model Governance (M1) Audit Suite...</div>`;

  const res = await fetch("/api/m1/status");
  const data = await res.json();
  const s = data.summary || {};
  const records = data.records || [];
  const recentUploads = data.recent_uploads || [];

  const alignTxt = s.vet_alignment_pct != null ? `${s.vet_alignment_pct}%` : "No reviews yet";
  const alignColor = s.vet_alignment_pct == null ? "var(--muted)" : s.target_met ? "#10b981" : "#ef4444";

  container.innerHTML = `
    <header class="page-header">
      <div>
        <h1>Model Governance — M1: Explainability &amp; Shortcut Audit</h1>
        <p>Stage 2 (AI Model) · Verify models flag disease from animal lesions rather than background shortcuts (Grad-CAM + Background Masking + Vet Review).</p>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-secondary" onclick="switchPage('admin')">Open CAIO Admin Portal</button>
        <button class="btn btn-secondary" onclick="renderGovernancePage()">↻ Refresh</button>
      </div>
    </header>

    <div class="meta-strip">
      <div class="meta-tag"><strong>Already Active Governance:</strong> D1 Quality Gate ✓ · Vision LLM Cow Filter ✓ · DVC Model MD5 ✓ · Temperature Calibration ✓ · CAIO HITL Queue ✓</div>
      <div class="meta-tag"><strong>M1 Target:</strong> &ge; 90% Vet Alignment &amp; Animal-Only Accuracy Holds</div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Vet Alignment (Target &ge;90%)</div><div class="kpi-value" style="color:${alignColor}">${alignTxt}</div></div>
      <div class="kpi-card"><div class="kpi-label">M1 Samples Reviewed</div><div class="kpi-value">${s.total_reviewed ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Clinically Sensible</div><div class="kpi-value" style="color:#10b981">${s.clinically_sensible ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Masking Test Passed</div><div class="kpi-value">${s.masking_pass_count ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Shortcut / Block Alerts</div><div class="kpi-value" style="color:#ef4444">${s.shortcut_flags ?? 0}</div></div>
    </div>

    <div class="card">
      <h3>1. Auto-Saved Main Upload Tests (Vet &amp; AI Engineer Review Gallery · ${recentUploads.length})</h3>
      <p style="font-size:12.5px;color:var(--muted);margin-top:0;">Every cow image uploaded on <strong>Live Image Test</strong> automatically runs M1 and saves all 4 test images (Original, Grad-CAM Heatmap, Animal-Only, Background-Only) for later review.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date / ID</th><th>Saved M1 Test Images (Click to Zoom)</th>
              <th>Masking Scores</th><th>Verdict</th><th>Quick Vet Sign-Off</th>
            </tr>
          </thead>
          <tbody>
            ${
              recentUploads.length
                ? recentUploads
                    .map((u) => {
                      const m1 = u.m1_summary || {};
                      const v = m1.verdict || "NOT_RUN";
                      const vCls = v === "PASS" ? "pass" : v === "BLOCK_SHORTCUT" ? "fail" : "warn";
                      const thumbs = [
                        { url: m1.orig_url || u.image_url, lbl: "Original" },
                        { url: m1.gradcam_url, lbl: "Grad-CAM" },
                        { url: m1.animal_only_url, lbl: "Animal-Only" },
                        { url: m1.bg_only_url, lbl: "BG-Only" },
                      ]
                        .filter((t) => t.url)
                        .map(
                          (t) =>
                            `<div style="text-align:center;"><img src="${t.url}" alt="${t.lbl}" style="width:58px;height:58px;object-fit:cover;border-radius:7px;cursor:zoom-in;border:1px solid var(--border);display:block;" onclick="openLightbox('${t.url}','${u.request_id} — ${t.lbl}')" /><span style="font-size:10px;color:var(--muted)">${t.lbl}</span></div>`
                        )
                        .join("");
                      const scoresTxt = m1.orig_conf != null
                        ? `Orig: ${CLASS_LABELS[m1.orig_pred] || m1.orig_pred || u.predicted_class} (${(m1.orig_conf * 100).toFixed(0)}%)<br/>Animal: ${(m1.animal_only_conf * 100).toFixed(0)}% · BG: ${(m1.bg_only_conf * 100).toFixed(0)}%<br/>Focus: ${m1.foreground_focus_pct ?? "—"}%`
                        : "Click Compare Models to run M1";
                      return `
                        <tr>
                          <td><code>${u.request_id}</code><br/><span style="font-size:11.5px;color:var(--muted)">${(u.timestamp_utc || "").replace("T", " ").slice(0, 16)}<br/>${u.animal_id || u.filename || "cow"}</span></td>
                          <td><div style="display:flex;gap:8px;flex-wrap:wrap;">${thumbs}</div></td>
                          <td style="font-size:12px;">${scoresTxt}</td>
                          <td><span class="status-pill ${vCls}">${v}</span></td>
                          <td>
                            <div style="display:flex;flex-direction:column;gap:5px;">
                              <button class="toggle-btn active" onclick="quickM1SignOff('${u.request_id}','CLINICALLY_SENSIBLE')">✓ Sensible</button>
                              <button class="toggle-btn" onclick="quickM1SignOff('${u.request_id}','SHORTCUT_DETECTED')">⚠ Shortcut</button>
                              <button class="toggle-btn" onclick="loadSavedUploadIntoM1('${u.request_id}')">Compare Models</button>
                            </div>
                          </td>
                        </tr>
                      `;
                    })
                    .join("")
                : `<tr><td colspan="5" style="color:var(--muted)">No saved main-upload cow tests yet. Upload a cow photo on Live Image Test!</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3>2. Cross-Model M1 Grad-CAM &amp; Background-Masking Inspector</h3>
      <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;">
        <select id="m1ModelSelect" class="filter-input">
          ${modelsData.map((m) => `<option value="${m.id}">${m.name}</option>`).join("")}
        </select>
        <select id="m1RecentSelect" class="filter-input">
          <option value="">-- Pick a Recent Live Upload --</option>
          ${recentUploads
            .map(
              (u) =>
                `<option value="${u.request_id}">${u.request_id} · ${u.filename || u.animal_id || "cow"} (${CLASS_LABELS[u.predicted_class] || u.predicted_class})</option>`
            )
            .join("")}
        </select>
        <input id="m1FileInput" type="file" accept="image/*" class="filter-input" />
        <button id="m1RunBtn" class="btn btn-primary" disabled>Run M1 Grad-CAM &amp; Masking Test</button>
      </div>
      <div id="m1ErrorBox" class="error-box hidden"></div>

      <div id="m1ResultArea" class="hidden" style="margin-top:16px;">
        <div id="m1VerdictBanner" class="detection-badge"></div>
        <div id="m1QuadGrid" class="m1-quad-grid"></div>

        <div class="table-wrap" style="margin-top:16px;">
          <table id="m1MaskTable" class="data-table"></table>
        </div>

        <div style="margin-top:18px;padding-top:16px;border-top:1px solid var(--border);">
          <h4 style="margin:0 0 8px;">2. Veterinarian &amp; AI Engineer Alignment Sign-Off (Evidence Log)</h4>
          <div class="m1-form-grid">
            <select id="m1VetRating" class="filter-input">
              <option value="CLINICALLY_SENSIBLE">Clinically Sensible (Lesion-Focused)</option>
              <option value="SHORTCUT_DETECTED">Shortcut Detected (Background / Tag / Floor)</option>
              <option value="UNCLEAR">Unclear / Needs More Data</option>
            </select>
            <input id="m1Reviewer" class="filter-input" type="text" placeholder="Reviewer Name (Vet / AI Eng)" />
            <input id="m1Retrain" class="filter-input" type="text" placeholder="Retraining / Fix Action (e.g. None, BG Aug, Block)" />
            <input id="m1Notes" class="filter-input" type="text" placeholder="Clinical notes..." />
          </div>
          <div style="margin-top:10px;display:flex;gap:10px;align-items:center;">
            <button id="m1SaveEvidenceBtn" class="btn btn-primary">Save M1 Audit Evidence</button>
            <span id="m1SaveStatus" style="font-size:12.5px;color:var(--accent);"></span>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>3. M1 Audit Evidence Log (${records.length})</h3>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Date (UTC)</th><th>Grad-CAM</th><th>Model (MD5)</th><th>Predicted</th>
              <th>Orig / Animal / BG Conf</th><th>FG Focus</th><th>Masking Verdict</th>
              <th>Vet Rating</th><th>Reviewer</th><th>Retraining Action</th>
            </tr>
          </thead>
          <tbody>
            ${
              records.length
                ? records
                    .map((r) => {
                      const vCls = r.shortcut_verdict === "PASS" ? "pass" : r.shortcut_verdict === "BLOCK_SHORTCUT" ? "fail" : "warn";
                      const rCls = r.vet_rating === "CLINICALLY_SENSIBLE" ? "pass" : r.vet_rating === "SHORTCUT_DETECTED" ? "fail" : "warn";
                      const gImg = r.gradcam_url
                        ? `<img src="${r.gradcam_url}" alt="Grad-CAM" style="width:46px;height:46px;object-fit:cover;border-radius:6px;cursor:zoom-in;border:1px solid var(--border);" onclick="openLightbox('${r.gradcam_url}','${r.model_id} — Grad-CAM')" />`
                        : "—";
                      return `
                        <tr>
                          <td>${(r.timestamp_utc || "").replace("T", " ").slice(0, 16)}</td>
                          <td>${gImg}</td>
                          <td><strong>${r.model_id}</strong><br/><code>${r.model_version_md5 || "—"}</code></td>
                          <td>${CLASS_LABELS[r.predicted_class] || r.predicted_class}</td>
                          <td>${(r.orig_conf * 100).toFixed(1)}% / ${(r.animal_only_conf * 100).toFixed(1)}% / ${(r.bg_only_conf * 100).toFixed(1)}%</td>
                          <td>${r.foreground_focus_pct}%</td>
                          <td><span class="status-pill ${vCls}">${r.shortcut_verdict}</span></td>
                          <td><span class="status-pill ${rCls}">${r.vet_rating}</span></td>
                          <td>${r.reviewer_name || "—"}</td>
                          <td>${r.retraining_record || "None"}</td>
                        </tr>
                      `;
                    })
                    .join("")
                : `<tr><td colspan="10" style="color:var(--muted)">No M1 audit records yet. Run a Grad-CAM &amp; Masking test above and save vet review.</td></tr>`
            }
          </tbody>
        </table>
      </div>
    </div>
  `;

  const fileInp = document.getElementById("m1FileInput");
  const recentSel = document.getElementById("m1RecentSelect");
  const runBtn = document.getElementById("m1RunBtn");

  window._m1RecentUploads = recentUploads;
  window.quickM1SignOff = async function (requestId, rating) {
    const u = (window._m1RecentUploads || []).find((x) => x.request_id === requestId);
    const m1 = u?.m1_summary || {};
    const reviewer = prompt("Reviewer Name (Vet / AI Engineer):", "Vet / AI Engineer");
    if (reviewer === null) return;
    const action = rating === "SHORTCUT_DETECTED"
      ? (prompt("Retraining / Fix Action:", "Add background augmentation & retrain") || "Retrain")
      : "None";
    await fetch("/api/m1/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        request_id: requestId,
        model_id: m1.model_id || "efficientnet_v2_s",
        model_version_md5: m1.model_version_md5 || "",
        predicted_class: m1.orig_pred || u?.predicted_class || "",
        orig_conf: m1.orig_conf || 0,
        animal_only_conf: m1.animal_only_conf || 0,
        bg_only_conf: m1.bg_only_conf || 0,
        foreground_focus_pct: m1.foreground_focus_pct || 0,
        shortcut_verdict: m1.verdict || "PASS",
        vet_rating: rating,
        reviewer_name: reviewer || "Vet / AI Engineer",
        retraining_record: action,
        gradcam_url: m1.gradcam_url || "",
      }),
    });
    renderGovernancePage();
  };

  window.loadSavedUploadIntoM1 = function (requestId) {
    recentSel.value = requestId;
    m1ImageDataUrl = null;
    fileInp.value = "";
    runBtn.disabled = false;
    runBtn.scrollIntoView({ behavior: "smooth", block: "center" });
    runBtn.click();
  };

  recentSel.addEventListener("change", () => {
    if (recentSel.value) {
      m1ImageDataUrl = null;
      fileInp.value = "";
      runBtn.disabled = false;
    } else if (!m1ImageDataUrl) {
      runBtn.disabled = true;
    }
  });

  fileInp.addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (!f) return;
    recentSel.value = "";
    const reader = new FileReader();
    reader.onload = (ev) => {
      m1ImageDataUrl = ev.target.result;
      runBtn.disabled = false;
    };
    reader.readAsDataURL(f);
  });

  runBtn.addEventListener("click", async () => {
    const reqId = recentSel.value;
    if (!m1ImageDataUrl && !reqId) return;
    runBtn.disabled = true;
    runBtn.textContent = "Running Grad-CAM & Masking...";
    const errBox = document.getElementById("m1ErrorBox");
    errBox.classList.add("hidden");

    try {
      const modelId = document.getElementById("m1ModelSelect").value;
      const bodyPayload = reqId ? { model_id: modelId, request_id: reqId } : { model_id: modelId, image: m1ImageDataUrl };
      const resp = await fetch("/api/m1/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload),
      });
      const out = await resp.json();
      if (!resp.ok) throw new Error(out.error || "M1 analysis failed");
      lastM1Result = out;
      renderM1Result(out);
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      runBtn.disabled = false;
      runBtn.textContent = "Run M1 Grad-CAM & Masking Test";
    }
  });

  document.getElementById("m1SaveEvidenceBtn").addEventListener("click", async () => {
    if (!lastM1Result) return;
    const payload = {
      model_id: lastM1Result.model_id,
      model_version_md5: lastM1Result.model_version_md5,
      predicted_class: lastM1Result.original.predicted_class,
      orig_conf: lastM1Result.original.confidence,
      animal_only_conf: lastM1Result.animal_only.confidence,
      bg_only_conf: lastM1Result.background_only.confidence,
      foreground_focus_pct: lastM1Result.foreground_focus_pct,
      shortcut_verdict: lastM1Result.verdict,
      vet_rating: document.getElementById("m1VetRating").value,
      reviewer_name: document.getElementById("m1Reviewer").value.trim() || "Vet / AI Engineer",
      retraining_record: document.getElementById("m1Retrain").value.trim() || "None",
      notes: document.getElementById("m1Notes").value.trim(),
    };
    const r = await fetch("/api/m1/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (r.ok) {
      renderGovernancePage();
    }
  });
}

function renderM1Result(out) {
  document.getElementById("m1ResultArea").classList.remove("hidden");
  const banner = document.getElementById("m1VerdictBanner");
  banner.className = out.verdict === "PASS" ? "detection-badge" : out.verdict === "BLOCK_SHORTCUT" ? "error-box" : "warning-box";
  banner.textContent = `${out.verdict_label} — ${out.recommended_action} (Heatmap Foreground Focus: ${out.foreground_focus_pct}%)`;

  const panels = [
    {
      title: "1. Original Image",
      src: out.images.original,
      desc: `${CLASS_LABELS[out.original.predicted_class] || out.original.predicted_class} (${(out.original.confidence * 100).toFixed(1)}%)`,
    },
    {
      title: "2. Grad-CAM Heatmap",
      src: out.images.gradcam,
      desc: `Animal Focus: ${out.foreground_focus_pct}% | Target: ${CLASS_LABELS[out.original.predicted_class] || out.original.predicted_class}`,
    },
    {
      title: "3. Animal-Only (BG Masked)",
      src: out.images.animal_only,
      desc: `${CLASS_LABELS[out.animal_only.predicted_class] || out.animal_only.predicted_class} (${(out.animal_only.confidence * 100).toFixed(1)}%)`,
    },
    {
      title: "4. Background-Only (Animal Masked)",
      src: out.images.background_only,
      desc: `${CLASS_LABELS[out.background_only.predicted_class] || out.background_only.predicted_class} (${(out.background_only.confidence * 100).toFixed(1)}%)`,
    },
  ];

  document.getElementById("m1QuadGrid").innerHTML = panels
    .map(
      (p) => `
      <div class="m1-panel">
        <img src="${p.src}" alt="${p.title}" onclick="openLightbox('${p.src}','${out.model_name} — ${p.title}')" />
        <div class="m1-panel-body">
          <div class="m1-panel-title">${p.title}</div>
          <div style="color:var(--muted)">${p.desc}</div>
        </div>
      </div>
    `
    )
    .join("");

  document.getElementById("m1MaskTable").innerHTML = `
    <thead>
      <tr><th>Condition</th><th>Predicted Class</th><th>Confidence</th><th>Foot &amp; Mouth</th><th>Healthy</th><th>Lumpy Skin</th><th>Mastitis</th></tr>
    </thead>
    <tbody>
      ${[
        ["Original", out.original],
        ["Animal-Only (Background Masked)", out.animal_only],
        ["Background-Only (Animal Masked)", out.background_only],
      ]
        .map(
          ([lbl, item]) => `
        <tr>
          <td><strong>${lbl}</strong></td>
          <td>${CLASS_LABELS[item.predicted_class] || item.predicted_class}</td>
          <td class="cell-best">${(item.confidence * 100).toFixed(2)}%</td>
          <td>${((item.probabilities.foot_mouth || 0) * 100).toFixed(1)}%</td>
          <td>${((item.probabilities.healthy || 0) * 100).toFixed(1)}%</td>
          <td>${((item.probabilities.lumpy_skin || 0) * 100).toFixed(1)}%</td>
          <td>${((item.probabilities.mastitis || 0) * 100).toFixed(1)}%</td>
        </tr>
      `
        )
        .join("")}
    </tbody>
  `;
}

// --- Edge Quantization & Signed Models (M4) ---
async function renderM4Page() {
  const container = document.getElementById("m4Content");
  container.innerHTML = `<div class="empty-state">Loading M4 Edge Quantization &amp; Boot Signature Status...</div>`;

  const res = await fetch("/api/m4/status");
  const data = await res.json();
  const boot = data.boot_verification || {};
  const report = data.report || {};
  const m4Models = report.models || [];
  const artifacts = boot.artifacts || [];

  const totalFp32 = m4Models.reduce((a, b) => a + (b.fp32_mb || 0), 0);
  const totalInt8 = m4Models.reduce((a, b) => a + (b.int8_mb || 0), 0);
  const totalSavedPct = totalFp32 > 0 ? ((1 - totalInt8 / totalFp32) * 100).toFixed(1) : "0.0";
  const avgAccDelta = m4Models.length
    ? (m4Models.reduce((a, b) => a + (b.acc_delta || 0), 0) / m4Models.length).toFixed(4)
    : "0.0000";
  const passCount = m4Models.filter((m) => m.verdict === "PASS").length;

  container.innerHTML = `
    <header class="page-header">
      <div>
        <h1>M4 · Edge Quantization &amp; Signed Models</h1>
        <p>Symmetric per-channel INT8 weight compression, FP32 vs. INT8 per-subgroup validation, Ed25519 weight signing, and boot verification.</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button id="m4TamperBtn" class="btn btn-secondary">Simulate Tamper Demo</button>
        <button id="m4ReverifyBtn" class="btn btn-primary">Re-Verify Boot Signatures</button>
        <button class="btn btn-secondary" onclick="switchPage('admin')">Open CAIO Admin Portal</button>
      </div>
    </header>

    <div id="m4BootBanner" class="${boot.all_trusted ? "detection-badge" : "error-box"}" style="margin-bottom:16px;">
      Boot Signature Check (${(boot.verified_at_utc || "").replace("T", " ").slice(0, 19)} UTC):
      <strong>${boot.trusted_count ?? 0}/${boot.total_count ?? 0}</strong> artifacts verified trusted via Ed25519 public key
      (<code>${boot.pub_key_fingerprint || "—"}</code>).
    </div>

    <div id="m4TamperResult" class="card hidden"></div>

    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Boot Signatures Trusted</div><div class="kpi-value" style="color:${boot.all_trusted ? "#10b981" : "#ef4444"}">${boot.trusted_count ?? 0}/${boot.total_count ?? 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Public Key Fingerprint</div><div class="kpi-value" style="font-size:15px;font-family:monospace;">${boot.pub_key_fingerprint || "—"}</div></div>
      <div class="kpi-card"><div class="kpi-label">Total FP32 &rarr; INT8</div><div class="kpi-value" style="font-size:18px;">${totalFp32.toFixed(1)} &rarr; ${totalInt8.toFixed(1)} MB</div></div>
      <div class="kpi-card"><div class="kpi-label">Size Saved</div><div class="kpi-value" style="color:#10b981">-${totalSavedPct}%</div></div>
      <div class="kpi-card"><div class="kpi-label">Avg INT8 Acc Delta</div><div class="kpi-value">${Number(avgAccDelta) >= 0 ? "+" : ""}${avgAccDelta}</div></div>
      <div class="kpi-card"><div class="kpi-label">M4 Gate Passed</div><div class="kpi-value" style="color:#10b981">${passCount}/${m4Models.length}</div></div>
    </div>

    <div class="card">
      <h3>1. FP32 vs. INT8 Compression &amp; Boot Trust Status</h3>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Model</th><th>FP32 &rarr; INT8 Size</th><th>Saved</th>
              <th>FP32 Acc &rarr; INT8 Acc</th><th>Delta</th><th>Agreement</th>
              <th>Max Prob Diff</th><th>FP32 Sig</th><th>INT8 Sig</th><th>Gate</th>
            </tr>
          </thead>
          <tbody>
            ${m4Models
              .map((m) => {
                const fp32Sig = artifacts.find((a) => a.model_id === m.model_id && a.precision === "fp32");
                const int8Sig = artifacts.find((a) => a.model_id === m.model_id && a.precision === "int8");
                return `
                  <tr>
                    <td><strong>${m.name}</strong></td>
                    <td>${m.fp32_mb} MB &rarr; <strong>${m.int8_mb} MB</strong></td>
                    <td class="cell-best">-${m.size_reduction_pct}% (${m.compression_ratio}x)</td>
                    <td>${m.fp32_acc.toFixed(4)} &rarr; <strong>${m.int8_acc.toFixed(4)}</strong></td>
                    <td>${m.acc_delta >= 0 ? "+" : ""}${m.acc_delta.toFixed(4)}</td>
                    <td>${m.prediction_agreement_pct}%</td>
                    <td>${m.max_prob_diff.toFixed(4)}</td>
                    <td><span class="status-pill ${fp32Sig?.trusted ? "pass" : "fail"}">${fp32Sig?.trusted ? "Trusted" : "Untrusted"}</span></td>
                    <td><span class="status-pill ${int8Sig?.trusted ? "pass" : "fail"}">${int8Sig?.trusted ? "Trusted" : "Untrusted"}</span></td>
                    <td><span class="status-pill ${m.verdict === "PASS" ? "pass" : "warn"}">${m.verdict}</span></td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="eval-two-col">
      <div class="card chart-card">
        <h3>2. Model Footprint Compression (FP32 vs. INT8 MB)</h3>
        <div class="chart-wrap"><canvas id="m4SizeChart"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head-row">
          <h3>3. FP32 vs. INT8 Per-Subgroup Comparison</h3>
          <select id="m4SubgroupSelect" class="filter-input" style="min-width:170px;">
            ${m4Models.map((m) => `<option value="${m.model_id}">${m.name}</option>`).join("")}
          </select>
        </div>
        <div class="table-wrap">
          <table id="m4SubgroupTable" class="data-table"></table>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>4. Ed25519 Signed Weight Manifests (Boot Verification Log)</h3>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Model</th><th>Precision</th><th>Weight Filename</th><th>Size</th>
              <th>SHA-256</th><th>Signature Valid</th><th>Hash Match</th><th>Boot Status</th>
            </tr>
          </thead>
          <tbody>
            ${artifacts
              .map(
                (a) => `
              <tr>
                <td><strong>${a.model_id}</strong></td>
                <td>${a.precision.toUpperCase()}</td>
                <td><code>${a.filename}</code></td>
                <td>${a.size_mb} MB</td>
                <td><code>${(a.sha256 || "—").slice(0, 16)}...</code></td>
                <td>${a.sig_valid ? "✓" : "✗"}</td>
                <td>${a.hash_match ? "✓" : "✗"}</td>
                <td><span class="status-pill ${a.trusted ? "pass" : "fail"}">${a.trusted ? "TRUSTED" : a.error || "UNTRUSTED"}</span></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  document.getElementById("m4ReverifyBtn").addEventListener("click", async () => {
    await fetch("/api/m4/verify", { method: "POST" });
    renderM4Page();
  });

  document.getElementById("m4TamperBtn").addEventListener("click", async () => {
    const btn = document.getElementById("m4TamperBtn");
    btn.disabled = true;
    btn.textContent = "Running Tamper Simulation...";
    try {
      const r = await fetch("/api/m4/tamper-demo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model_id: "resnet18", precision: "int8" }),
      });
      const sim = await r.json();
      const box = document.getElementById("m4TamperResult");
      box.classList.remove("hidden");
      box.innerHTML = `
        <div class="card-head-row">
          <h3>Tamper Detection Simulation (${sim.filename} — Safe In-Memory/Temp Copy)</h3>
          <span class="status-pill pass">Real Model Files Untouched</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Test Scenario</th><th>Signature Valid</th><th>SHA-256 Match</th><th>Boot Status</th><th>Result / Error</th></tr>
            </thead>
            <tbody>
              ${(sim.cases || [])
                .map(
                  (c) => `
                <tr>
                  <td><strong>${c.case}</strong></td>
                  <td>${c.sig_valid ? "✓ true" : "✗ false"}</td>
                  <td>${c.hash_match ? "✓ true" : "✗ false"}</td>
                  <td><span class="status-pill ${c.trusted ? "pass" : "fail"}">${c.trusted ? "TRUSTED" : "BLOCKED"}</span></td>
                  <td style="color:${c.trusted ? "var(--accent)" : "#fca5a5"}">${c.error}</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
    } finally {
      btn.disabled = false;
      btn.textContent = "Simulate Tamper Demo";
    }
  });

  const ct = getChartTheme();
  const sizeCtx = document.getElementById("m4SizeChart").getContext("2d");
  if (m4SizeChartInstance) m4SizeChartInstance.destroy();
  m4SizeChartInstance = new Chart(sizeCtx, {
    type: "bar",
    data: {
      labels: m4Models.map((m) => m.name),
      datasets: [
        { label: "FP32 (MB)", data: m4Models.map((m) => m.fp32_mb), backgroundColor: "#6366f1", borderRadius: 6 },
        { label: "INT8 Edge (MB)", data: m4Models.map((m) => m.int8_mb), backgroundColor: "#10b981", borderRadius: 6 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: ct.text } } },
      scales: {
        x: { ticks: { color: ct.tick }, grid: { color: ct.grid } },
        y: { min: 0, ticks: { color: ct.tick, callback: (v) => v + " MB" }, grid: { color: ct.grid } },
      },
    },
  });

  const renderSubgroups = (mid) => {
    const mod = m4Models.find((x) => x.model_id === mid) || m4Models[0];
    if (!mod) return;
    document.getElementById("m4SubgroupTable").innerHTML = `
      <thead>
        <tr>
          <th>Subgroup (Class)</th><th>Support</th>
          <th>FP32 Recall &rarr; INT8</th><th>Recall &Delta;</th>
          <th>FP32 F1 &rarr; INT8</th><th>F1 &Delta;</th>
        </tr>
      </thead>
      <tbody>
        ${(mod.subgroups || [])
          .map(
            (sg) => `
          <tr>
            <td><strong>${CLASS_LABELS[sg.class] || sg.class}</strong></td>
            <td>${sg.support}</td>
            <td>${sg.fp32_recall.toFixed(4)} &rarr; <strong>${sg.int8_recall.toFixed(4)}</strong></td>
            <td>${sg.recall_delta >= 0 ? "+" : ""}${sg.recall_delta.toFixed(4)}</td>
            <td>${sg.fp32_f1.toFixed(4)} &rarr; <strong>${sg.int8_f1.toFixed(4)}</strong></td>
            <td>${sg.f1_delta >= 0 ? "+" : ""}${sg.f1_delta.toFixed(4)}</td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    `;
  };
  const sel = document.getElementById("m4SubgroupSelect");
  if (sel && m4Models.length) {
    renderSubgroups(sel.value);
    sel.addEventListener("change", () => renderSubgroups(sel.value));
  }
}

initApp();
