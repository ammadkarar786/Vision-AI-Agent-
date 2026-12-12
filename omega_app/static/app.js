(() => {
  "use strict";

  let STATE = {
    unit: "ALL",
    herdFilter: "ALL",
    vetFilter: "all",
    selectedScanId: null,
    dashboard: null,
    vetQueue: [],
    samples: [],
  };

  function esc(v) {
    return String(v ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.add("hidden"), 3400);
  }

  // Live Asia/Karachi (PKT) Clock + Countdown Refresh
  function updatePktClock() {
    try {
      const now = new Date();
      const fmt = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Asia/Karachi",
        year: "numeric",
        month: "short",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      });
      document.getElementById("pktClock").textContent = fmt.format(now);
    } catch (_) {
      document.getElementById("pktClock").textContent = new Date().toLocaleTimeString();
    }
  }
  setInterval(updatePktClock, 1000);
  updatePktClock();

  function formatCountdown(isoStr) {
    if (!isoStr) return "24h window";
    const diffMs = new Date(isoStr).getTime() - Date.now();
    if (diffMs <= 0) return "EXPIRED";
    const hrs = Math.floor(diffMs / 3600000);
    const mins = Math.floor((diffMs % 3600000) / 60000);
    return `${hrs}h ${String(mins).padStart(2, "0")}m left`;
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || data.reason || data.error || `HTTP ${res.status}`);
    return data;
  }

  function switchTab(tabName) {
    document.querySelectorAll(".rtab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
    document.querySelectorAll(".tab-view").forEach((v) => v.classList.toggle("active", v.id === `view-${tabName}`));
    if (tabName === "vet") loadVetQueue();
  }

  function renderMainMenu(d) {
    const grid = document.getElementById("menuUnitsGrid");
    const cards = [
      { id: "ALL", name: "All Units Consolidated", sub: `${d.kpis.total_cattle.toLocaleString()} Cattle • ${(d.kpis.daily_milk_liters / 1000).toFixed(1)}K L/day` },
      ...d.farms.map((f) => ({
        id: f.farm_id,
        name: f.name,
        sub: `${f.total_cattle.toLocaleString()} cows • ${f.edge_nodes_active} INT8 nodes`,
      })),
    ];
    grid.innerHTML = cards
      .map(
        (c) => `
      <button type="button" class="unit-tile" data-pick-unit="${esc(c.id)}">
        <strong>${esc(c.name)}</strong>
        <span>${esc(c.sub)}</span>
      </button>`
      )
      .join("");

    grid.querySelectorAll("[data-pick-unit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.unit = btn.dataset.pickUnit;
        document.getElementById("unitFilter").value = STATE.unit;
        document.getElementById("mainMenuOverlay").classList.add("hidden");
        refreshAll();
      });
    });
  }

  function renderSimulatorButtons(d) {
    const wrap = document.getElementById("scenarioButtons");
    const popover = document.getElementById("scenarioPopover");
    const activeId = d.simulator.active_scenario;
    const list = Object.values(d.scenarios);

    wrap.innerHTML = list
      .map((s) => {
        let cls = "sbtn";
        if (s.id === activeId) {
          cls += s.posture === "RED" ? " active-red" : s.posture === "AMBER" ? " active-amber" : " active-green";
        }
        return `<button type="button" class="${cls}" data-scen="${esc(s.id)}">${esc(s.short)}</button>`;
      })
      .join("");

    wrap.querySelectorAll(".sbtn").forEach((btn) => {
      const sc = d.scenarios[btn.dataset.scen];
      btn.addEventListener("mouseenter", () => {
        const r = btn.getBoundingClientRect();
        const badgeCls = sc.posture === "RED" ? "bg-RED" : sc.posture === "AMBER" ? "bg-AMBER" : "bg-GREEN";
        popover.innerHTML = `
          <div class="hp-top">
            <span class="hp-title">${esc(sc.label)}</span>
            <span class="hp-badge ${badgeCls}">CRIM ${sc.expected_crim}/100 ${sc.posture}</span>
          </div>
          <div class="hp-row"><strong>Target Unit:</strong> ${esc(sc.target_unit)}</div>
          <div class="hp-row"><strong>A.R.I.S.E. Domain:</strong> ${esc(sc.arise_domain)}</div>
          <div class="hp-row"><strong>Trigger:</strong> ${esc(sc.trigger)}</div>
          <div class="hp-row"><strong>Circuit Breaker:</strong> ${esc(sc.action_preview)}</div>
          <div class="hp-row"><strong>RACCI Owner:</strong> ${esc(sc.racci_ball)}</div>
        `;
        const left = Math.min(window.innerWidth - 355, Math.max(12, r.left));
        popover.style.left = `${left}px`;
        popover.style.top = `${r.bottom + 8}px`;
        popover.classList.remove("hidden");
      });
      btn.addEventListener("mouseleave", () => popover.classList.add("hidden"));
      btn.addEventListener("click", async () => {
        popover.classList.add("hidden");
        const res = await api(`/api/demo/scenario/${sc.id}`, { method: "POST" });
        const regNote = res.auto_registered_risk_id
          ? ` — Auto-registered ${res.auto_registered_risk_id} in AI Risk Registry`
          : " — Cleared auto scenario risks";
        showToast(`Activated ${sc.label} (CRIM ${sc.expected_crim}/100 ${sc.posture})${regNote}`);
        await refreshAll();
      });
    });
  }

  function renderTelemetryStrip(d) {
    const strip = document.getElementById("unitTelemetryStrip");
    const sim = d.simulator;
    let info;
    if (STATE.unit === "ALL") {
      info = {
        name: "All Omega Dairy Units Consolidated",
        gps: "Sahiwal • Okara • Kasur • Karachi HQ",
        env: "25.4°C Avg • 58% Humidity",
        nodes: `${d.kpis.active_edge_nodes} INT8 Edge Nodes Online`,
        vet: "Dr. Tariq Mehmood (Chief Vet ICU)",
        lead: "Imran Qureshi (Shift Lead)",
      };
    } else {
      const f = d.farms.find((x) => x.farm_id === STATE.unit) || d.farms[0];
      info = {
        name: f.name,
        gps: f.gps,
        env: `${f.shed_temp_c}°C Shed • ${f.shed_humidity_pct}% RH`,
        nodes: `${f.edge_nodes_active} INT8 Edge Nodes • ${f.parlour_type}`,
        vet: f.chief_vet,
        lead: f.shift_lead,
      };
    }
    const slaHtml = sim.sla_deadline_pkt
      ? `<div class="ts-sla">Statutory Outbreak SLA: ${esc(formatCountdown(sim.sla_deadline_pkt))} (&lt;2h Target)</div>`
      : "";
    strip.innerHTML = `
      <div class="ts-item"><span>Active Scope</span><strong>${esc(info.name)}</strong></div>
      <div class="ts-item"><span>GPS Coordinates</span><strong>${esc(info.gps)}</strong></div>
      <div class="ts-item"><span>Climate Telemetry</span><strong>${esc(info.env)}</strong></div>
      <div class="ts-item"><span>Edge &amp; Parlour</span><strong>${esc(info.nodes)}</strong></div>
      <div class="ts-item"><span>On-Duty Chief Vet</span><strong>${esc(info.vet)}</strong></div>
      <div class="ts-item"><span>FarmOps Lead</span><strong>${esc(info.lead)}</strong></div>
      ${slaHtml}
    `;
  }

  function renderKpis(d) {
    const s = d.simulator;
    const k = d.kpis;
    const cards = [
      { cls: "", k: "Enterprise Cattle", v: k.total_cattle.toLocaleString(), sub: "5 Herds / Dairy Farm (3 Active)" },
      { cls: "", k: "B2B Milk Tank Purity", v: `${s.milk_purity_pct.toFixed(1)}%`, sub: `${(k.daily_milk_liters / 1000).toFixed(1)}K L/day • ${s.diverted_cows} cows diverted` },
      { cls: s.mttve_minutes < 15 ? "" : "warn", k: "MTTVE (24/7 Vet ICU)", v: `${s.mttve_minutes} min`, sub: "Target <15 min dispatch SLA" },
      { cls: k.pending_vet > 0 ? "crit" : "", k: "Vet Pending Queue", v: `${k.pending_vet} scans`, sub: `${k.vet_verifications} signed • ${k.vet_override_rate_pct}% override rate` },
      { cls: s.suspended_cameras > 0 ? "warn" : "", k: "D1 Blur Kill-Switch", v: `${s.suspended_cameras} cams`, sub: s.suspended_cameras > 0 ? "Mist-fan occlusion paused" : "All RTSP lenses clear" },
      { cls: s.sahiwal_recall_pct < 95 ? "warn" : "", k: "Sahiwal Parity Gate", v: `${s.sahiwal_recall_pct}%`, sub: `Active Gate Threshold: ${s.sahiwal_gate_pct}%` },
    ];
    document.getElementById("caioKpiGrid").innerHTML = cards
      .map(
        (c) => `
      <div class="kpi-box ${c.cls}">
        <div class="kpi-k">${esc(c.k)}</div>
        <div class="kpi-v">${esc(c.v)}</div>
        <div class="kpi-s">${esc(c.sub)}</div>
      </div>`
      )
      .join("");
  }

  function renderCrimAndArise(d) {
    const s = d.simulator;
    const badge = document.getElementById("crimPostureBadge");
    badge.className = `posture-badge bg-${s.crim_posture}`;
    badge.textContent = `${s.crim_posture} (${s.crim_score}/100)`;

    const color = s.crim_posture === "RED" ? "#DC2626" : s.crim_posture === "AMBER" ? "#D97706" : "#14532D";
    const angle = -90 + (Math.min(100, Math.max(0, s.crim_score)) / 100) * 180;
    const rad = (angle * Math.PI) / 180;
    const nx = 110 + 70 * Math.sin(rad);
    const ny = 108 - 70 * Math.cos(rad);
    document.getElementById("crimGaugeWrap").innerHTML = `
      <svg viewBox="0 0 220 128" width="220" height="128">
        <path d="M 24 108 A 86 86 0 0 1 70 32" fill="none" stroke="#16A34A" stroke-width="16" stroke-linecap="round"/>
        <path d="M 74 30 A 86 86 0 0 1 146 30" fill="none" stroke="#F59E0B" stroke-width="16"/>
        <path d="M 150 32 A 86 86 0 0 1 196 108" fill="none" stroke="#DC2626" stroke-width="16" stroke-linecap="round"/>
        <line x1="110" y1="108" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="#0F172A" stroke-width="4" stroke-linecap="round"/>
        <circle cx="110" cy="108" r="7" fill="#0F172A"/>
        <text x="110" y="92" text-anchor="middle" font-size="22" font-weight="800" fill="${color}">${s.crim_score}</text>
        <text x="110" y="124" text-anchor="middle" font-size="10" font-weight="700" fill="#475569">0 GREEN &bull; 30 AMBER &bull; 65+ RED</text>
      </svg>`;
    document.getElementById("crimHeadline").textContent = s.active_headline;

    const bars = Object.entries(s.arise_scores).map(([dom, val]) => {
      const col = val > 65 ? "#DC2626" : val >= 30 ? "#D97706" : "#14532D";
      return `
        <div class="ab-row">
          <div class="ab-top"><span>${esc(dom)} Risk</span><span style="color:${col}">${val}/100</span></div>
          <div class="ab-track"><div class="ab-fill" style="width:${val}%;background:${col}"></div></div>
        </div>`;
    });
    document.getElementById("ariseBars").innerHTML = bars.join("");

    document.getElementById("breedParityList").innerHTML = d.breed_parity
      .map((b) => {
        const ok = b.recall_pct >= 95.0;
        const badgeC = ok ? "bg-GREEN" : "bg-AMBER";
        return `
        <div class="br-row">
          <div><strong>${esc(b.breed)}</strong> (${b.headcount.toLocaleString()})</div>
          <div><span class="posture-badge ${badgeC}">${b.recall_pct}% recall &bull; ${b.gate_pct}% gate</span></div>
        </div>`;
      })
      .join("");

    const up = d.upstream;
    const bv = up.boot_verification || {};
    document.getElementById("upstreamCryptoBox").innerHTML = up.connected
      ? `<strong>Upstream AI Engine (port 8501): CONNECTED</strong><br/>Ed25519 Signed Weights: <strong>${bv.trusted_count || 8}/${bv.total_count || 8} TRUSTED</strong> &bull; Active Backbones: EfficientNetV2-S, ConvNeXt-Tiny, DenseNet-121, ResNet-18 (INT8)`
      : `<strong>Upstream Engine Disconnected:</strong> Start <code>cow_disease_app</code> on port 8501 for live uploads.`;
  }

  function renderHerds(d) {
    let list = d.herds;
    if (STATE.herdFilter === "ACTIVE") list = list.filter((h) => h.is_active_today === 1);
    if (STATE.herdFilter === "EXPIRING") list = list.filter((h) => h.status === "EXPIRING SOON");

    document.getElementById("herdsGrid").innerHTML = list
      .map((h) => {
        const pct = Math.round((h.scanned_count / Math.max(1, h.total_cows)) * 100);
        const cls = h.status === "EXPIRING SOON" ? "expiring" : h.is_active_today ? "" : "standby";
        const badgeCls = h.status === "EXPIRING SOON" ? "bg-AMBER" : h.is_active_today ? "bg-GREEN" : "";
        return `
        <div class="herd-card ${cls}">
          <div class="hc-top">
            <span>${esc(h.farm_id)} &bull; ${esc(h.herd_code)} (${esc(h.herd_name)})</span>
            <span class="posture-badge ${badgeCls}">${esc(h.status)}</span>
          </div>
          <div>Breed: <strong>${esc(h.breed_mix)}</strong> &bull; Zones: ${esc(h.anatomical_zones)}</div>
          <div class="hc-bar"><div style="width:${pct}%"></div></div>
          <div style="display:flex;justify-content:space-between;">
            <span><strong>${h.scanned_count.toLocaleString()} / ${h.total_cows.toLocaleString()}</strong> (${pct}%)</span>
            <span>Window: <strong>${esc(formatCountdown(h.scan_expires_at))}</strong></span>
          </div>
          <div style="margin-top:4px;color:#475569;font-size:10.5px;">Audit: ${esc(h.last_signed_by)}</div>
        </div>`;
      })
      .join("");
  }

  function renderScanTable(d) {
    const tbody = document.getElementById("caioScanTableBody");
    if (!d.scans.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#64748B;padding:20px;">No scans recorded yet. Click <strong>Load Demo Data</strong> above or upload a photo in <strong>Farmer Upload</strong>.</td></tr>`;
      return;
    }
    tbody.innerHTML = d.scans
      .map((s) => {
        const crimCls = `bg-${s.crim_posture}`;
        const flags = [
          s.milk_diverted ? "Milk Diverted" : "",
          s.quarantine_ordered ? "ICU Quarantine" : "",
          s.withdrawal_hours ? `${s.withdrawal_hours}h Withdrawal` : "",
        ]
          .filter(Boolean)
          .join(" • ") || "Standard Line";
        return `
        <tr>
          <td><strong>${esc(s.scan_id)}</strong><br/><code>${esc(s.record_hash.slice(0, 12))}</code></td>
          <td>${esc(s.timestamp_pkt.replace("T", " ").slice(0, 19))}</td>
          <td><strong>${esc(s.farm_id)}</strong> / ${esc(s.herd_uid)}<br/><code>${esc(s.animal_id)}</code></td>
          <td>${esc(s.breed)}<br/><span style="color:#475569">${esc(s.anatomical_zone)}</span></td>
          <td><strong>${esc(s.predicted_class)}</strong><br/>${(s.calibrated_confidence * 100).toFixed(1)}% cal.</td>
          <td>D1: ${s.d1_quality_pass ? "PASS" : "FAIL"} (${s.d1_blur_score})<br/>M1: ${s.m1_verdict} (${s.m1_focus_pct}%)</td>
          <td><span class="posture-badge ${crimCls}">${s.crim_score} ${s.crim_posture}</span></td>
          <td><strong>${esc(s.vet_status)}</strong><br/><span style="font-size:10.5px;color:#475569">${esc(flags)}</span></td>
        </tr>`;
      })
      .join("");
  }

  function populateFarmerHerds(d) {
    const farmSel = document.getElementById("fFarm");
    const herdSel = document.getElementById("fHerd");
    const chosenFarm = farmSel.value;
    const matched = d.herds.filter((h) => h.farm_id === chosenFarm);
    herdSel.innerHTML = matched
      .map((h) => `<option value="${esc(h.herd_uid)}">${esc(h.herd_code)} — ${esc(h.herd_name)} (${h.is_active_today ? "Active Today" : "Standby"})</option>`)
      .join("");
  }

  function renderFarmerSamples() {
    const grid = document.getElementById("farmerSamplesGrid");
    grid.innerHTML = STATE.samples
      .map(
        (sp) => `
      <div class="sample-chip" data-sample-id="${esc(sp.id)}" data-breed="${esc(sp.breed)}" data-zone="${esc(sp.zone)}">
        <img src="${esc(sp.thumb_url)}" alt="${esc(sp.label)}"/>
        <strong>${esc(sp.label)}</strong>
        <div style="color:#475569">${esc(sp.expected)}</div>
      </div>`
      )
      .join("");

    grid.querySelectorAll(".sample-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        grid.querySelectorAll(".sample-chip").forEach((c) => c.classList.remove("selected"));
        chip.classList.add("selected");
        document.getElementById("fSampleId").value = chip.dataset.sampleId;
        document.getElementById("fFile").value = "";
        document.getElementById("uploadStatusText").textContent = `Selected sample: ${chip.dataset.sampleId}`;
      });
    });
  }

  function renderFarmerResult(payload) {
    const box = document.getElementById("farmerResultBody");
    const keySpan = document.getElementById("farmerResKey");
    if (payload.status === "REJECTED") {
      keySpan.textContent = "D1 / Vision LLM Gate Blocked";
      box.className = "";
      box.innerHTML = `
        <div class="card" style="border-left:5px solid #DC2626;background:#FEF2F2;">
          <h4 style="margin:0 0 6px;color:#991B1B;">Upload Blocked by Safety Pre-Filter</h4>
          <p style="margin:0 0 8px;">${esc(payload.reason)}</p>
          <p style="margin:0;font-size:12px;">No disease classifier ran. Wipe camera mist/dust or retake a clear cattle photograph.</p>
        </div>`;
      return;
    }
    const s = payload.scan;
    const up = payload.upstream_detail || {};
    keySpan.textContent = s.operation_key;
    box.className = "";
    const crimCls = `bg-${s.crim_posture}`;
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <div><strong>${esc(s.scan_id)}</strong> &bull; ${esc(s.animal_id)} (${esc(s.breed)})</div>
        <span class="posture-badge ${crimCls}">CRIM ${s.crim_score}/100 ${s.crim_posture}</span>
      </div>
      <div class="xai-pair">
        <div class="xai-img-box"><img src="${esc(s.image_url)}" alt="Input"/><span>Original Farm Photo</span></div>
        <div class="xai-img-box"><img src="${esc(s.gradcam_url)}" alt="Grad-CAM"/><span>M1 Grad-CAM (${s.m1_focus_pct}% Focus • ${esc(s.m1_verdict)})</span></div>
      </div>
      <div class="card" style="background:#F8FAFC;">
        <div><strong>Calibrated Consensus:</strong> ${esc(s.predicted_class)} (${(s.calibrated_confidence * 100).toFixed(1)}%) &bull; Agreement: ${esc((up.ensemble || {}).agreement || "4/4")}</div>
        <div style="margin-top:4px;"><strong>Status:</strong> ${esc(s.vet_status)} &bull; <strong>Chain Hash:</strong> <code>${esc(s.record_hash)}</code></div>
        <div style="margin-top:6px;color:#14532D;"><strong>Immediate Biosecurity Directive:</strong> ${
          s.predicted_class === "healthy"
            ? "Animal passed visual screening. Eligible for standard rotation."
            : "Flagged for 24/7 Vet ICU verification. Hold milk from Okara 4°C bulk chillers until vet sign-off."
        }</div>
      </div>`;
  }

  async function loadVetQueue() {
    const data = await api(`/api/vet/queue?filter=${STATE.vetFilter}`);
    STATE.vetQueue = data.scans || [];
    const listEl = document.getElementById("vetQueueList");
    if (!STATE.vetQueue.length) {
      listEl.innerHTML = `<div class="empty-state">No scans in this queue. Load Demo Data or upload a cattle photo in Farmer Upload.</div>`;
      return;
    }
    if (!STATE.selectedScanId || !STATE.vetQueue.some((x) => x.scan_id === STATE.selectedScanId)) {
      STATE.selectedScanId = STATE.vetQueue[0].scan_id;
    }
    listEl.innerHTML = STATE.vetQueue
      .map((s) => {
        const pend = s.vet_status === "PENDING_VET" ? "pending" : "";
        const act = s.scan_id === STATE.selectedScanId ? "active" : "";
        const crimCls = `bg-${s.crim_posture}`;
        return `
        <div class="vq-item ${pend} ${act}" data-scan-id="${esc(s.scan_id)}">
          <img src="${esc(s.gradcam_url)}" alt="Thumb"/>
          <div class="vq-meta">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>${esc(s.animal_id)} (${esc(s.farm_id)})</strong>
              <span class="posture-badge ${crimCls}">${s.crim_score} ${s.crim_posture}</span>
            </div>
            <div>AI: <strong>${esc(s.predicted_class)}</strong> (${(s.calibrated_confidence * 100).toFixed(1)}%) &bull; M1: ${esc(s.m1_verdict)} (${s.m1_focus_pct}%)</div>
            <div style="color:#475569">Status: <strong>${esc(s.vet_status)}</strong> &bull; ${esc(s.breed)}</div>
          </div>
        </div>`;
      })
      .join("");

    listEl.querySelectorAll(".vq-item").forEach((el) => {
      el.addEventListener("click", () => {
        STATE.selectedScanId = el.dataset.scanId;
        renderVetWorkbench();
        listEl.querySelectorAll(".vq-item").forEach((x) => x.classList.toggle("active", x.dataset.scanId === STATE.selectedScanId));
      });
    });
    renderVetWorkbench();
  }

  function renderVetWorkbench() {
    const scan = STATE.vetQueue.find((x) => x.scan_id === STATE.selectedScanId);
    const body = document.getElementById("vetWorkbenchBody");
    const sub = document.getElementById("vetCaseSub");
    const pdfBtn = document.getElementById("btnGeneratePdf");
    if (!scan) {
      pdfBtn.classList.add("hidden");
      return;
    }
    sub.textContent = `${scan.scan_id} • ${scan.animal_id} • ${scan.operation_key}`;
    pdfBtn.classList.remove("hidden");
    pdfBtn.onclick = async () => {
      try {
        const res = await api(`/api/vet/pdf/${scan.scan_id}`, { method: "POST" });
        window.open(res.pdf_url, "_blank");
      } catch (e) {
        showToast(`PDF error: ${e.message}`);
      }
    };

    body.className = "";
    const ver = scan.verification;
    body.innerHTML = `
      <div class="xai-pair">
        <div class="xai-img-box"><img src="${esc(scan.image_url)}" alt="Orig"/><span>Original Upload (${esc(scan.anatomical_zone)})</span></div>
        <div class="xai-img-box"><img src="${esc(scan.gradcam_url)}" alt="Grad-CAM"/><span>Grad-CAM &amp; GrabCut (${scan.m1_focus_pct}% &bull; ${esc(scan.m1_verdict)})</span></div>
      </div>

      ${ver ? `<div class="card" style="background:#DCFCE7;border-color:#86EFAC;margin-bottom:10px;font-size:12px;">
        <strong>Existing Signed Sign-Off (${esc(ver.ed25519_sig)}):</strong> ${esc(ver.decision)} &rarr; <strong>${esc(ver.confirmed_class)}</strong> by ${esc(ver.vet_name)} at ${esc(ver.signed_at_pkt)}<br/>Notes: ${esc(ver.notes)}
      </div>` : ""}

      <form id="vetSignForm" class="form-grid">
        <div class="fg">
          <label>Attending Veterinarian</label>
          <input name="vet_name" value="Dr. Tariq Mehmood (Chief Vet ICU)" required />
        </div>
        <div class="fg">
          <label>Verification Decision</label>
          <select name="decision">
            <option value="CONFIRMED" ${scan.predicted_class !== "healthy" ? "selected" : ""}>CONFIRMED (Agree with AI)</option>
            <option value="OVERRIDDEN">OVERRIDDEN (Correct AI Diagnosis)</option>
            <option value="QUARANTINED">QUARANTINED (Acute Isolation)</option>
            <option value="CLEARED" ${scan.predicted_class === "healthy" ? "selected" : ""}>CLEARED (Return to Herd / Milking)</option>
          </select>
        </div>
        <div class="fg">
          <label>Ground-Truth Label</label>
          <select name="confirmed_class">
            <option value="lumpy_skin" ${scan.predicted_class === "lumpy_skin" ? "selected" : ""}>Lumpy Skin Disease (LSD)</option>
            <option value="mastitis" ${scan.predicted_class === "mastitis" ? "selected" : ""}>Bovine Mastitis</option>
            <option value="foot_mouth" ${scan.predicted_class === "foot_mouth" ? "selected" : ""}>Foot-and-Mouth Disease (FMD)</option>
            <option value="healthy" ${scan.predicted_class === "healthy" ? "selected" : ""}>Healthy Cattle</option>
          </select>
        </div>
        <div class="fg">
          <label>Antibiotic Withdrawal (Hours)</label>
          <select name="withdrawal_hours">
            <option value="0" ${scan.withdrawal_hours === 0 ? "selected" : ""}>0h (No Drug Withdrawal)</option>
            <option value="48" ${scan.withdrawal_hours === 48 ? "selected" : ""}>48 Hours (Milk Hold)</option>
            <option value="72" ${scan.withdrawal_hours === 72 ? "selected" : ""}>72 Hours (Mastitis Standard)</option>
            <option value="96" ${scan.withdrawal_hours === 96 ? "selected" : ""}>96 Hours (Strict Quarantine)</option>
          </select>
        </div>
        <div class="fg">
          <label>Clinical Q1: Fever / Reduced Appetite?</label>
          <select name="q1"><option value="yes">Yes</option><option value="no" selected>No</option></select>
        </div>
        <div class="fg">
          <label>Clinical Q2: Visible Lesion Discharge / Pain?</label>
          <select name="q2"><option value="yes" selected>Yes</option><option value="no">No</option></select>
        </div>
        <div class="fg fg-full" style="flex-direction:row;gap:18px;align-items:center;">
          <label><input type="checkbox" name="milk_diverted" ${scan.milk_diverted ? "checked" : ""}/> Divert Milk Before 4°C Bulk Chiller</label>
          <label><input type="checkbox" name="quarantine_ordered" ${scan.quarantine_ordered ? "checked" : ""}/> Enforce Shed Quarantine Perimeter</label>
        </div>
        <div class="fg fg-full">
          <label>Clinical Rationale (Logged to Audit &amp; HITL Retraining)</label>
          <input name="notes" required value="Verified Grad-CAM lesion focus and clinical signs." />
        </div>
        <div class="fg fg-full form-actions">
          <button type="submit" class="btn btn-primary">Sign &amp; Enforce Veterinary Disposition</button>
        </div>
      </form>
    `;

    document.getElementById("vetSignForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      try {
        const res = await api("/api/vet/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            scan_id: scan.scan_id,
            vet_name: fd.get("vet_name"),
            decision: fd.get("decision"),
            confirmed_class: fd.get("confirmed_class"),
            withdrawal_hours: Number(fd.get("withdrawal_hours")),
            q1: fd.get("q1"),
            q2: fd.get("q2"),
            q3: "no",
            milk_diverted: fd.get("milk_diverted") === "on",
            quarantine_ordered: fd.get("quarantine_ordered") === "on",
            notes: fd.get("notes"),
          }),
        });
        showToast(`Signed ${res.decision} (${res.ed25519_sig})`);
        await refreshAll();
        await loadVetQueue();
      } catch (err) {
        showToast(`Verification failed: ${err.message}`);
      }
    });
  }

  function renderRisksAndRacci(d) {
    document.getElementById("riskCountBadge").textContent = d.risks.length;

    const presetWrap = document.getElementById("manualPresetBtns");
    if (presetWrap) {
      const presets = d.manual_risk_presets || [];
      presetWrap.innerHTML = presets
        .map(
          (p) =>
            `<button type="button" class="preset-btn" data-preset-id="${esc(p.id)}">${esc(p.label)}</button>`
        )
        .join("");
      presetWrap.querySelectorAll("[data-preset-id]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const p = presets.find((x) => x.id === btn.dataset.presetId);
          if (!p) return;
          const form = document.getElementById("addRiskForm");
          Object.entries(p).forEach(([k, v]) => {
            if (form.elements[k]) form.elements[k].value = v;
          });
          showToast(`Pre-filled ${p.label}. Review fields and click Save to Risk Register.`);
        });
      });
    }

    document.getElementById("riskTableBody").innerHTML = d.risks
      .map((r) => {
        const badgeCls = `bg-${r.monitoring_status}`;
        const numPart = Number(String(r.risk_id).split("-").pop() || 0);
        const srcHtml = r.scenario_tag
          ? '<div class="src-pill src-auto">Auto-CRIM</div>'
          : numPart > 5
            ? '<div class="src-pill src-manual">Manual Entry</div>'
            : '<div class="src-pill src-base">Baseline</div>';
        return `
        <tr data-risk-id="${esc(r.risk_id)}">
          <td><strong>${esc(r.risk_id)}</strong><br/><span style="color:#475569">${esc(r.farm_unit)}</span>${srcHtml}</td>
          <td><strong>${esc(r.system_purpose)}</strong></td>
          <td><strong>A:</strong> ${esc(r.owner_accountable)}<br/><strong>R:</strong> ${esc(r.owner_responsible)}</td>
          <td>${esc(r.data_sensitivity)}</td>
          <td><strong>${esc(r.arise_domain)}</strong></td>
          <td class="tc"><strong>${r.inherent_score}</strong>/25</td>
          <td>${esc(r.controls_in_place)}</td>
          <td>${esc(r.residual_rating)}</td>
          <td><span class="posture-badge ${badgeCls}">${esc(r.monitoring_status)}</span></td>
          <td>${esc(r.incident_history)}<br/><strong>Freq:</strong> ${esc(r.review_frequency)}</td>
        </tr>`;
      })
      .join("");

    document.querySelectorAll("#riskTableBody tr").forEach((tr) => {
      tr.addEventListener("click", () => openRiskDrawer(tr.dataset.riskId));
    });

    document.getElementById("racciTableBody").innerHTML = d.racci_matrix
      .map(
        (m) => `
      <tr>
        <td><strong>${esc(m.activity)}</strong></td>
        <td>${esc(m.domain)}</td>
        <td class="tc"><span class="racci-pill rp-${m.caio.charAt(0)}">${esc(m.caio)}</span></td>
        <td class="tc"><span class="racci-pill rp-${m.ml.charAt(0)}">${esc(m.ml)}</span></td>
        <td class="tc"><span class="racci-pill rp-${m.vet.charAt(0)}">${esc(m.vet)}</span></td>
        <td class="tc"><span class="racci-pill rp-${m.farm.charAt(0)}">${esc(m.farm)}</span></td>
        <td class="tc"><span class="racci-pill rp-${m.ciso.charAt(0)}">${esc(m.ciso)}</span></td>
      </tr>`
      )
      .join("");
  }

  function openRiskDrawer(riskId) {
    const r = STATE.dashboard.risks.find((x) => x.risk_id === riskId);
    if (!r) return;
    document.getElementById("drRiskId").textContent = `${r.risk_id} • ${r.arise_domain}`;
    document.getElementById("drRiskTitle").textContent = r.system_purpose;
    const racci = r.racci || {};
    const histHtml = (r.actions || [])
      .map(
        (a) => `
      <div class="act-item">
        <div style="display:flex;justify-content:space-between;font-weight:700;">
          <span>${esc(a.actor_name)} (${esc(a.actor_role)})</span>
          <span>${esc(a.status_badge)}</span>
        </div>
        <div style="margin:3px 0;">${esc(a.verification_note)}</div>
        <div style="font-size:10px;color:#64748B;">${esc(a.timestamp_pkt)}</div>
      </div>`
      )
      .join("");

    document.getElementById("riskDrawerBody").innerHTML = `
      <div class="card" style="background:#FEF3C7;border-color:#FCD34D;margin-bottom:10px;">
        <strong>Active Action Ball:</strong> ${esc(r.active_action_ball)}
      </div>
      <div class="card" style="margin-bottom:10px;font-size:12px;">
        <div><strong>Accountable (A):</strong> ${esc(racci.A || r.owner_accountable)}</div>
        <div><strong>Responsible (R):</strong> ${esc(racci.R || r.owner_responsible)}</div>
        <div><strong>Consulted (C):</strong> ${esc(racci.C || "Chief Vet / CISO")}</div>
        <div><strong>Informed (I):</strong> ${esc(racci.I || "CAIO / FarmOps")}</div>
      </div>
      <h4 style="margin:10px 0 6px;color:#14532D;">Dispatch CAIO Action Directive</h4>
      <form id="drawerActionForm" class="form-grid" style="margin-bottom:14px;">
        <div class="fg">
          <label>Next Action Ball</label>
          <select name="next_action_ball">
            <option>Chief Vet (ODF-3 24/7 ICU)</option>
            <option>Lead ML / Data Scientist</option>
            <option>FarmOps &amp; Parlour Lead</option>
            <option>CISO / Compliance</option>
          </select>
        </div>
        <div class="fg">
          <label>Status / CRIM Override</label>
          <select name="monitoring_status">
            <option value="">Keep (${esc(r.monitoring_status)})</option>
            <option value="GREEN">GREEN (Mitigated)</option>
            <option value="AMBER">AMBER (Monitoring)</option>
            <option value="RED">RED (Escalated)</option>
          </select>
        </div>
        <div class="fg fg-full">
          <label>Verification / Action Directive</label>
          <input name="verification_note" required placeholder="e.g., Verified lens cleaning; reset shed blur threshold." />
        </div>
        <div class="fg fg-full">
          <button type="submit" class="btn btn-primary btn-sm">Log Signed PKT Action</button>
        </div>
      </form>
      <h4 style="margin:10px 0 6px;color:#14532D;">Chronological PKT Action History</h4>
      ${histHtml || "<div style='color:#64748B;font-size:12px;'>No actions logged yet.</div>"}
    `;
    document.getElementById("riskDrawerBackdrop").classList.remove("hidden");

    document.getElementById("drawerActionForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      await api(`/api/caio/risks/${r.risk_id}/actions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          verification_note: fd.get("verification_note"),
          next_action_ball: fd.get("next_action_ball"),
          monitoring_status: fd.get("monitoring_status") || null,
          status_badge: "CAIO DISPATCH",
        }),
      });
      showToast(`Action dispatched on ${r.risk_id}`);
      await refreshAll();
      openRiskDrawer(r.risk_id);
    });
  }

  async function refreshAll() {
    const d = await api(`/api/dashboard?unit=${encodeURIComponent(STATE.unit)}`);
    STATE.dashboard = d;

    const upPill = document.getElementById("upstreamPill");
    if (d.upstream.connected) {
      const bv = d.upstream.boot_verification || {};
      upPill.className = "upstream-pill";
      upPill.textContent = `8501 Live • ${bv.trusted_count || 8}/${bv.total_count || 8} Signed`;
    } else {
      upPill.className = "upstream-pill offline";
      upPill.textContent = "8501 Offline";
    }
    document.getElementById("vetPendingBadge").textContent = d.kpis.pending_vet;

    renderMainMenu(d);
    renderSimulatorButtons(d);
    renderTelemetryStrip(d);
    renderKpis(d);
    renderCrimAndArise(d);
    renderHerds(d);
    renderScanTable(d);
    populateFarmerHerds(d);
    renderRisksAndRacci(d);
  }

  // Event Wiring
  document.querySelectorAll(".rtab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  document.getElementById("btnMainMenu").addEventListener("click", () => document.getElementById("mainMenuOverlay").classList.remove("hidden"));
  document.getElementById("btnCloseMenu").addEventListener("click", () => document.getElementById("mainMenuOverlay").classList.add("hidden"));
  document.querySelectorAll("[data-jump]").forEach((b) =>
    b.addEventListener("click", () => {
      document.getElementById("mainMenuOverlay").classList.add("hidden");
      switchTab(b.dataset.jump);
    })
  );
  document.getElementById("btnGoFarmerFromAudit").addEventListener("click", () => switchTab("farmer"));

  document.getElementById("unitFilter").addEventListener("change", (e) => {
    STATE.unit = e.target.value;
    refreshAll();
  });

  document.querySelectorAll("[data-herd-filter]").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("[data-herd-filter]").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      STATE.herdFilter = b.dataset.herdFilter;
      if (STATE.dashboard) renderHerds(STATE.dashboard);
    });
  });

  document.querySelectorAll("[data-vet-filter]").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("[data-vet-filter]").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      STATE.vetFilter = b.dataset.vetFilter;
      loadVetQueue();
    });
  });

  document.getElementById("fFarm").addEventListener("change", () => {
    if (STATE.dashboard) populateFarmerHerds(STATE.dashboard);
  });
  document.getElementById("fFile").addEventListener("change", () => {
    document.getElementById("fSampleId").value = "";
    document.querySelectorAll(".sample-chip").forEach((c) => c.classList.remove("selected"));
  });

  document.getElementById("farmerUploadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("btnSubmitScan");
    const statusTxt = document.getElementById("uploadStatusText");
    btn.disabled = true;
    statusTxt.textContent = "Running 4-CNN ensemble + Grad-CAM on port 8501...";
    try {
      const fd = new FormData(e.target);
      const res = await fetch("/api/farmer/upload", { method: "POST", body: fd });
      const data = await res.json();
      renderFarmerResult(data);
      statusTxt.textContent = res.ok ? `Logged ${data.scan.scan_id}` : `Rejected: ${data.reason}`;
      showToast(res.ok ? `Scan ${data.scan.scan_id} logged & routed!` : "Scan blocked by D1 / Cow gate");
      await refreshAll();
    } catch (err) {
      statusTxt.textContent = `Error: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  });

  async function doLoadDemo() {
    const res = await api("/api/demo/load", { method: "POST" });
    showToast(res.message);
    document.getElementById("mainMenuOverlay").classList.add("hidden");
    await refreshAll();
    await loadVetQueue();
  }
  document.getElementById("btnLoadDemo").addEventListener("click", doLoadDemo);
  document.getElementById("btnMenuLoadDemo").addEventListener("click", doLoadDemo);

  document.getElementById("btnResetDemo").addEventListener("click", async () => {
    await api("/api/demo/reset", { method: "POST" });
    showToast("Reset to Baseline Optimal");
    await refreshAll();
    await loadVetQueue();
  });

  document.getElementById("btnCloseDrawer").addEventListener("click", () => document.getElementById("riskDrawerBackdrop").classList.add("hidden"));
  document.getElementById("riskDrawerBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "riskDrawerBackdrop") e.target.classList.add("hidden");
  });

  document.getElementById("btnOpenAddRisk").addEventListener("click", () => document.getElementById("addRiskModal").classList.remove("hidden"));
  document.getElementById("btnCloseAddRisk").addEventListener("click", () => document.getElementById("addRiskModal").classList.add("hidden"));
  document.getElementById("addRiskForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = Object.fromEntries(fd.entries());
    body.inherent_score = Number(body.inherent_score);
    const res = await api("/api/caio/risks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    document.getElementById("addRiskModal").classList.add("hidden");
    e.target.reset();
    showToast(`Added Risk Entry ${res.risk_id}`);
    await refreshAll();
  });

  async function init() {
    const smp = await api("/api/demo/samples");
    STATE.samples = smp.samples || [];
    renderFarmerSamples();
    await refreshAll();
    await loadVetQueue();
  }
  init().catch((err) => showToast(`Init error: ${err.message}`));
})();
