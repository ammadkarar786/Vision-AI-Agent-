"""Build the MS Thesis-I 12-slide 16:9 presentation (HTML + PDF) for judges."""

from __future__ import annotations

import base64
import html
import subprocess
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent
APP_DIR = REPORT_DIR.parent / "cow_disease_app"
LOGO_PATH = REPORT_DIR / "logo.png"
UPLOADS_DIR = APP_DIR / "logs" / "uploads"

IMG_ORIG = UPLOADS_DIR / "b500e36f-6e5_orig.png"
IMG_GRADCAM = UPLOADS_DIR / "b500e36f-6e5_gradcam.png"
IMG_ANIMAL = UPLOADS_DIR / "b500e36f-6e5_animal_only.png"

OUT_HTML = REPORT_DIR / "Thesis1_Defense_Presentation.html"
OUT_PDF = REPORT_DIR / "Thesis1_Defense_Presentation.pdf"
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def img_data_uri(path: Path) -> str:
    """Load an image file and encode it as a base64 data URI."""
    if not path.is_file():
        raise FileNotFoundError(f"Required image asset missing: {path}")
    suffix = path.suffix.lstrip(".").lower() or "png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{suffix};base64,{b64}"


def slide_header(kicker: str, title: str, badge: str = "") -> str:
    """Render a consistent crisp header band for content slides."""
    badge_html = f'<span class="hdr-badge">{html.escape(badge)}</span>' if badge else ""
    return f"""
    <header class="slide-hdr">
      <div class="hdr-left">
        <div class="hdr-kicker">{html.escape(kicker)}</div>
        <h2 class="hdr-title">{html.escape(title)}</h2>
      </div>
      <div class="hdr-right">{badge_html}</div>
    </header>
    """


def slide_footer(ref_text: str, slide_num: int, total: int = 12) -> str:
    """Render the mandatory bottom reference bar and slide counter."""
    return f"""
    <footer class="slide-ftr">
      <div class="ftr-ref"><strong>References:</strong> {html.escape(ref_text)}</div>
      <div class="ftr-num">Slide {slide_num} / {total}</div>
    </footer>
    """


def svg_dataset_chart() -> str:
    """Inline SVG horizontal stacked bar chart for Dataset v1."""
    # Data: total=1064 (Train 850, Val 214)
    # healthy: 278 + 70 = 348 (32.7%)
    # lumpy_skin: 259 + 65 = 324 (30.5%)
    # mastitis: 186 + 47 = 233 (21.9%)
    # foot_mouth: 127 + 32 = 159 (14.9%)
    rows = [
        ("Healthy Cattle", 278, 70, 348, "32.7%", "#0D9488", "#99F6E4", False),
        ("Lumpy Skin (LSD)", 259, 65, 324, "30.5%", "#0077C8", "#BAE6FD", False),
        ("Bovine Mastitis", 186, 47, 233, "21.9%", "#D97706", "#FDE68A", False),
        ("Foot-and-Mouth (FMD)", 127, 32, 159, "14.9% (Minority)", "#DC2626", "#FECACA", True),
    ]
    max_val = 360
    x0 = 155
    bar_w_max = 310
    bars_svg = []
    for idx, (label, tr, va, tot, pct, c_tr, c_va, is_min) in enumerate(rows):
        y = 26 + idx * 54
        w_tr = tr / max_val * bar_w_max
        w_va = va / max_val * bar_w_max
        lbl_col = "#B91C1C" if is_min else "#0F172A"
        fw = "700" if is_min else "600"
        bars_svg.append(
            f'<text x="{x0 - 10}" y="{y + 18}" text-anchor="end" font-size="11.5" font-weight="{fw}" fill="{lbl_col}">{label}</text>'
            f'<rect x="{x0}" y="{y}" width="{w_tr:.1f}" height="26" rx="3" fill="{c_tr}"/>'
            f'<rect x="{x0 + w_tr + 2:.1f}" y="{y}" width="{w_va:.1f}" height="26" rx="3" fill="{c_va}" stroke="{c_tr}" stroke-width="1"/>'
            f'<text x="{x0 + w_tr/2:.1f}" y="{y + 17}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">{tr}</text>'
            f'<text x="{x0 + w_tr + 2 + w_va/2:.1f}" y="{y + 17}" text-anchor="middle" font-size="10" font-weight="700" fill="#0F172A">{va}</text>'
            f'<text x="{x0 + w_tr + w_va + 10:.1f}" y="{y + 17}" font-size="11" font-weight="700" fill="{lbl_col}">{tot} ({pct})</text>'
        )

    return f"""
    <svg viewBox="0 0 600 250" width="100%" height="auto" role="img" aria-label="Dataset v1 Class Split">
      <rect x="0" y="0" width="600" height="250" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>
      <rect x="155" y="7" width="12" height="10" rx="2" fill="#0077C8"/>
      <text x="172" y="16" font-size="10.5" font-weight="600" fill="#334155">Train (850 | 79.9%)</text>
      <rect x="295" y="7" width="12" height="10" rx="2" fill="#BAE6FD" stroke="#0077C8"/>
      <text x="312" y="16" font-size="10.5" font-weight="600" fill="#334155">Validation (214 | 20.1%)</text>
      <text x="455" y="16" font-size="10.5" font-weight="700" fill="#0B2A4A">Total: 1,064 RGB</text>
      {''.join(bars_svg)}
    </svg>
    """


def svg_architecture_diagram() -> str:
    """Crisp 16:9 widescreen 3-Zone governance architecture SVG."""
    return """
    <svg viewBox="0 0 1180 475" width="100%" height="auto" role="img" aria-label="Three-Zone Trustworthy AI Governance Architecture">
      <defs>
        <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
        </marker>
        <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#DC2626"/>
        </marker>
        <marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#0D9488"/>
        </marker>
      </defs>

      <!-- ZONE 1 -->
      <rect x="10" y="10" width="295" height="368" rx="10" fill="#EFF6FF" stroke="#3B82F6" stroke-width="1.8"/>
      <rect x="10" y="10" width="295" height="32" rx="10" fill="#1D4ED8"/>
      <rect x="10" y="28" width="295" height="14" fill="#1D4ED8"/>
      <text x="157.5" y="31" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">1. INPUT GOVERNANCE ZONE</text>

      <rect x="28" y="56" width="259" height="66" rx="7" fill="#FFFFFF" stroke="#60A5FA" stroke-width="1.5"/>
      <text x="157.5" y="77" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">Farm Photo + Metadata</text>
      <text x="157.5" y="95" text-anchor="middle" font-size="10.5" fill="#475569">EXIF, SHA-256 Digest, Farm &amp; Animal ID</text>
      <text x="157.5" y="112" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1D4ED8">NIST MAP 2.3 | ISO A.7.2</text>

      <line x1="157.5" y1="122" x2="157.5" y2="148" stroke="#334155" stroke-width="1.8" marker-end="url(#arr)"/>

      <rect x="28" y="150" width="259" height="84" rx="7" fill="#FFFFFF" stroke="#2563EB" stroke-width="1.5"/>
      <text x="157.5" y="172" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">D1 Quality + Vision LLM Gate</text>
      <text x="157.5" y="191" text-anchor="middle" font-size="10.5" fill="#475569">≥224px • Laplacian Blur ≥100 • Light 30–230</text>
      <text x="157.5" y="207" text-anchor="middle" font-size="10.5" fill="#475569">Cow / Nose / Hoof / Bystander Check</text>
      <text x="157.5" y="224" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1D4ED8">NIST MEASURE 2.7 | ISO A.6.2.4</text>

      <line x1="157.5" y1="234" x2="157.5" y2="274" stroke="#DC2626" stroke-width="1.8" marker-end="url(#arr-red)"/>
      <rect x="115" y="242" width="85" height="17" rx="4" fill="#FEE2E2"/>
      <text x="157.5" y="254" text-anchor="middle" font-size="9.5" font-weight="700" fill="#B91C1C">FAIL GATE</text>

      <rect x="28" y="276" width="259" height="82" rx="7" fill="#FEF2F2" stroke="#EF4444" stroke-width="1.5"/>
      <text x="157.5" y="301" text-anchor="middle" font-size="12.5" font-weight="700" fill="#991B1B">Blocked: Safe Retake Prompt</text>
      <text x="157.5" y="321" text-anchor="middle" font-size="10.5" fill="#7F1D1D">No disease CNN prediction executed</text>
      <text x="157.5" y="340" text-anchor="middle" font-size="10" font-weight="600" fill="#991B1B">Logged as fail-safe input rejection</text>

      <!-- ZONE 2 -->
      <rect x="330" y="10" width="515" height="368" rx="10" fill="#F0FDFA" stroke="#0D9488" stroke-width="1.8"/>
      <rect x="330" y="10" width="515" height="32" rx="10" fill="#0F766E"/>
      <rect x="330" y="28" width="515" height="14" fill="#0F766E"/>
      <text x="587.5" y="31" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">2. MODEL INTEGRITY, CALIBRATION &amp; EXPLAINABILITY ZONE</text>

      <!-- Pass arrow Zone 1 -> Zone 2 -->
      <path d="M 287 192 L 348 192" fill="none" stroke="#0D9488" stroke-width="2.2" marker-end="url(#arr-teal)"/>
      <rect x="296" y="172" width="42" height="16" rx="4" fill="#CCFBF1" stroke="#0D9488" stroke-width="0.8"/>
      <text x="317" y="183.5" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0F766E">PASS</text>

      <!-- Boot Gate -->
      <rect x="350" y="56" width="230" height="84" rx="7" fill="#FFFFFF" stroke="#14B8A6" stroke-width="1.5"/>
      <text x="465" y="77" text-anchor="middle" font-size="12" font-weight="700" fill="#0F172A">M4 Crypto &amp; DVC Boot Gate</text>
      <text x="465" y="96" text-anchor="middle" font-size="10.5" fill="#475569">Ed25519 + SHA-256 (8/8 weights)</text>
      <text x="465" y="112" text-anchor="middle" font-size="10.5" fill="#475569">DVC .pth.dvc MD5 &amp; Lineage</text>
      <text x="465" y="129" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0F766E">NIST MANAGE 2.4 | ISO A.8.4</text>

      <!-- Tamper arrow -->
      <line x1="580" y1="98" x2="626" y2="98" stroke="#DC2626" stroke-width="1.8" marker-end="url(#arr-red)"/>
      <rect x="583" y="78" width="40" height="14" rx="3" fill="#FEE2E2"/>
      <text x="603" y="88" text-anchor="middle" font-size="8.5" font-weight="700" fill="#B91C1C">TAMPER</text>

      <rect x="628" y="56" width="200" height="84" rx="7" fill="#FEF2F2" stroke="#EF4444" stroke-width="1.5"/>
      <text x="728" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#991B1B">HTTP 403 Fail-Closed</text>
      <text x="728" y="100" text-anchor="middle" font-size="10.5" fill="#7F1D1D">SHA / Signature mismatch</text>
      <text x="728" y="118" text-anchor="middle" font-size="10.5" font-weight="600" fill="#991B1B">All predictions strictly blocked</text>

      <!-- 4-CNN Box -->
      <rect x="350" y="156" width="230" height="92" rx="7" fill="#FFFFFF" stroke="#0D9488" stroke-width="1.5"/>
      <text x="465" y="178" text-anchor="middle" font-size="12" font-weight="700" fill="#0F172A">4-Model CNN Ensemble</text>
      <text x="465" y="197" text-anchor="middle" font-size="10.5" fill="#334155">EfficientNetV2-S • ConvNeXt-Tiny</text>
      <text x="465" y="213" text-anchor="middle" font-size="10.5" fill="#334155">DenseNet-121 • ResNet-18</text>
      <text x="465" y="229" text-anchor="middle" font-size="10" fill="#475569">FP32 + INT8 Per-Channel Edge</text>
      <text x="465" y="242" text-anchor="middle" font-size="9" font-weight="700" fill="#0F766E">NIST MEASURE 2.5 | ISO A.6.2.3</text>

      <line x1="465" y1="140" x2="465" y2="154" stroke="#0D9488" stroke-width="1.8" marker-end="url(#arr-teal)"/>

      <!-- Temp Calibration -->
      <rect x="628" y="156" width="200" height="92" rx="7" fill="#FFFFFF" stroke="#14B8A6" stroke-width="1.5"/>
      <text x="728" y="180" text-anchor="middle" font-size="12" font-weight="700" fill="#0F172A">LBFGS Temp Calibration</text>
      <text x="728" y="201" text-anchor="middle" font-size="11" font-weight="600" fill="#0F766E">p = Softmax(z / T)</text>
      <text x="728" y="220" text-anchor="middle" font-size="10.5" fill="#475569">Reduces ECE &amp; NLL on 4/4 CNNs</text>
      <text x="728" y="238" text-anchor="middle" font-size="9" font-weight="700" fill="#0F766E">NIST MEASURE 2.9 | ISO A.6.2.5</text>

      <line x1="580" y1="202" x2="626" y2="202" stroke="#334155" stroke-width="1.8" marker-end="url(#arr)"/>

      <!-- M1 XAI -->
      <rect x="350" y="274" width="478" height="84" rx="7" fill="#FFFFFF" stroke="#0D9488" stroke-width="1.5"/>
      <text x="589" y="297" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">M1 Grad-CAM + GrabCut Background-Shortcut Audit</text>
      <text x="589" y="317" text-anchor="middle" font-size="10.8" fill="#334155">Evaluates animal_only vs. background_only counterfactuals &amp; foreground focus F_fg (%)</text>
      <text x="589" y="336" text-anchor="middle" font-size="10.5" font-weight="600" fill="#B45309">Flags barn/mud shortcuts (WARN / BLOCK_SHORTCUT) before clinical output</text>
      <text x="589" y="351" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0F766E">NIST MEASURE 2.9, MAP 5.1 | ISO A.8.2, A.8.3</text>

      <path d="M 728 248 L 728 272" fill="none" stroke="#334155" stroke-width="1.8" marker-end="url(#arr)"/>

      <!-- ZONE 3 -->
      <rect x="870" y="10" width="300" height="368" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.8"/>
      <rect x="870" y="10" width="300" height="32" rx="10" fill="#B45309"/>
      <rect x="870" y="28" width="300" height="14" fill="#B45309"/>
      <text x="1020" y="31" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">3. CLINICAL &amp; HITL ZONE</text>

      <!-- Arrow Zone 2 -> Zone 3 -->
      <path d="M 828 202 L 886 100" fill="none" stroke="#334155" stroke-width="2" marker-end="url(#arr)"/>

      <rect x="888" y="56" width="264" height="84" rx="7" fill="#FFFFFF" stroke="#D97706" stroke-width="1.5"/>
      <text x="1020" y="77" text-anchor="middle" font-size="12" font-weight="700" fill="#0F172A">75% Safety &amp; Consensus Gate</text>
      <text x="1020" y="96" text-anchor="middle" font-size="10.5" fill="#475569">Calibrated ≥75%, ≥3/4 CNN agree</text>
      <text x="1020" y="112" text-anchor="middle" font-size="10.5" fill="#475569">and clean M1 lesion focus</text>
      <text x="1020" y="129" text-anchor="middle" font-size="9.5" font-weight="700" fill="#B45309">NIST GOVERN 1.3 | ISO A.9.3 HITL</text>

      <line x1="1020" y1="140" x2="1020" y2="168" stroke="#0D9488" stroke-width="1.8" marker-end="url(#arr-teal)"/>
      <rect x="965" y="143" width="110" height="16" rx="4" fill="#DCFCE7"/>
      <text x="1020" y="154" text-anchor="middle" font-size="9" font-weight="700" fill="#166534">≥75% &amp; CLEAN M1</text>

      <rect x="888" y="170" width="264" height="84" rx="7" fill="#FFFFFF" stroke="#16A34A" stroke-width="1.5"/>
      <text x="1020" y="191" text-anchor="middle" font-size="12" font-weight="700" fill="#166534">Deterministic Triage &amp; PDF</text>
      <text x="1020" y="210" text-anchor="middle" font-size="10.5" fill="#334155">FMD / LSD / Mastitis rules + Rx Guard</text>
      <text x="1020" y="226" text-anchor="middle" font-size="10.5" fill="#334155">Withdrawal Alert + Signed OP-... Key</text>
      <text x="1020" y="243" text-anchor="middle" font-size="9.5" font-weight="700" fill="#166534">NIST MANAGE 4.1 | ISO Clause 8.4</text>

      <line x1="1020" y1="254" x2="1020" y2="278" stroke="#D97706" stroke-width="1.6" stroke-dasharray="4 3" marker-end="url(#arr)"/>
      <path d="M 888 98 L 860 98 L 860 318 L 886 318" fill="none" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr)"/>
      <text x="860" y="225" text-anchor="middle" transform="rotate(-90 860 225)" font-size="9.5" font-weight="700" fill="#B45309">&lt;75% OR FLAG</text>

      <rect x="888" y="280" width="264" height="78" rx="7" fill="#FFF7ED" stroke="#EA580C" stroke-width="1.5"/>
      <text x="1020" y="303" text-anchor="middle" font-size="12" font-weight="700" fill="#9A3412">CAIO &amp; Vet HITL Queue</text>
      <text x="1020" y="322" text-anchor="middle" font-size="10.5" fill="#7C2D12">Human expert review + override rationale</text>
      <text x="1020" y="340" text-anchor="middle" font-size="10" font-weight="600" fill="#9A3412">Logged to hitl_decisions.jsonl</text>

      <!-- CROSS-CUTTING AUDIT BAR -->
      <rect x="10" y="394" width="1160" height="72" rx="8" fill="#0B2A4A"/>
      <text x="590" y="418" text-anchor="middle" font-size="12.5" font-weight="700" fill="#FFFFFF">CROSS-CUTTING TRACEABILITY, PROVENANCE &amp; CRYPTOGRAPHIC AUDIT LAYER (ALL STAGES)</text>
      <text x="590" y="438" text-anchor="middle" font-size="11" fill="#BAE6FD">Logs: inference_audit.jsonl  •  triage_audit.jsonl  •  m1_audit.jsonl  •  hitl_decisions.jsonl  •  model_lineage.json  •  Ed25519 PubKey: 1a5005718e8ec911</text>
      <text x="590" y="456" text-anchor="middle" font-size="10" fill="#94A3B8">Mapped to NIST AI RMF 1.0 (GOVERN 1.1–1.7, MAP 2.2–5.1, MEASURE 2.5–3.2, MANAGE 2.4–4.3) &amp; ISO/IEC 42001:2023 (Clauses 6.1–10.1, Annex A.6–A.9)</text>
    </svg>
    """


def svg_accuracy_chart() -> str:
    """Left chart for Slide 8: Validation Top-1 Accuracy & Balanced Accuracy across 4 CNNs."""
    models = [
        ("EfficientNetV2-S", 90.19, 88.99, "MCC 0.866"),
        ("ConvNeXt-Tiny", 89.25, 89.24, "AUC 0.977 • FMD 87.5%"),
        ("DenseNet-121", 87.85, 88.05, "F1 0.880"),
        ("ResNet-18 (Base)", 84.58, 83.18, "Baseline"),
    ]
    x0 = 138
    max_w = 340
    min_pct = 75.0
    span = 20.0  # 75% to 95%
    items = []
    # Grid lines at 80%, 85%, 90%, 95%
    for g in (80, 85, 90, 95):
        gx = x0 + (g - min_pct) / span * max_w
        items.append(
            f'<line x1="{gx:.1f}" y1="36" x2="{gx:.1f}" y2="260" stroke="#E2E8F0" stroke-dasharray="3 3"/>'
            f'<text x="{gx:.1f}" y="274" text-anchor="middle" font-size="9.5" fill="#64748B">{g}%</text>'
        )

    for idx, (name, acc, bal, tag) in enumerate(models):
        y = 48 + idx * 54
        w1 = (acc - min_pct) / span * max_w
        w2 = (bal - min_pct) / span * max_w
        c1 = "#0B2A4A" if idx < 3 else "#64748B"
        c2 = "#0077C8" if idx < 3 else "#94A3B8"
        items.append(
            f'<text x="{x0 - 8}" y="{y + 13}" text-anchor="end" font-size="11" font-weight="700" fill="#0F172A">{name}</text>'
            f'<text x="{x0 - 8}" y="{y + 27}" text-anchor="end" font-size="9" fill="#475569">{tag}</text>'
            f'<rect x="{x0}" y="{y}" width="{w1:.1f}" height="15" rx="3" fill="{c1}"/>'
            f'<text x="{x0 + w1 + 5:.1f}" y="{y + 11.5}" font-size="10" font-weight="700" fill="{c1}">{acc:.2f}%</text>'
            f'<rect x="{x0}" y="{y + 18}" width="{w2:.1f}" height="15" rx="3" fill="{c2}"/>'
            f'<text x="{x0 + w2 + 5:.1f}" y="{y + 29.5}" font-size="10" font-weight="600" fill="{c2}">{bal:.2f}%</text>'
        )

    return f"""
    <svg viewBox="0 0 545 290" width="100%" height="auto" role="img" aria-label="Validation Accuracy and Balanced Accuracy Comparison">
      <rect x="0" y="0" width="545" height="290" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/>
      <text x="16" y="23" font-size="13" font-weight="700" fill="#0B2A4A">Validation Accuracy vs. Balanced Accuracy (n = 214)</text>
      <rect x="338" y="13" width="11" height="10" rx="2" fill="#0B2A4A"/>
      <text x="353" y="22" font-size="10" font-weight="600" fill="#334155">Top-1 Acc</text>
      <rect x="425" y="13" width="11" height="10" rx="2" fill="#0077C8"/>
      <text x="440" y="22" font-size="10" font-weight="600" fill="#334155">Balanced Acc</text>
      {''.join(items)}
    </svg>
    """


def svg_ece_chart() -> str:
    """Right chart for Slide 8: Before vs After LBFGS Temperature Scaling ECE."""
    data = [
        ("EfficientNetV2-S", 0.0866, 0.0632, "T = 1.619"),
        ("ConvNeXt-Tiny", 0.0569, 0.0490, "T = 1.044"),
        ("DenseNet-121", 0.0500, 0.0398, "T = 1.230"),
        ("ResNet-18 (CPU)", 0.0843, 0.0618, "T = 1.568"),
    ]
    base_y = 228
    max_h = 155
    max_ece = 0.10
    elems = []
    # horizontal grid lines
    for tick in (0.02, 0.04, 0.06, 0.08, 0.10):
        ty = base_y - (tick / max_ece) * max_h
        elems.append(
            f'<line x1="56" y1="{ty:.1f}" x2="520" y2="{ty:.1f}" stroke="#E2E8F0" stroke-dasharray="3 3"/>'
            f'<text x="50" y="{ty + 3.5:.1f}" text-anchor="end" font-size="9.5" fill="#64748B">{tick:.2f}</text>'
        )

    for idx, (label, raw_e, cal_e, temp) in enumerate(data):
        cx = 112 + idx * 112
        h1 = (raw_e / max_ece) * max_h
        h2 = (cal_e / max_ece) * max_h
        elems.append(
            f'<rect x="{cx - 34}" y="{base_y - h1:.1f}" width="30" height="{h1:.1f}" rx="3" fill="#FCA5A5" stroke="#DC2626" stroke-width="1"/>'
            f'<text x="{cx - 19}" y="{base_y - h1 - 5:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#B91C1C">{raw_e:.4f}</text>'
            f'<rect x="{cx + 4}" y="{base_y - h2:.1f}" width="30" height="{h2:.1f}" rx="3" fill="#0D9488"/>'
            f'<text x="{cx + 19}" y="{base_y - h2 - 5:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0F766E">{cal_e:.4f}</text>'
            f'<text x="{cx}" y="{base_y + 18}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0F172A">{label}</text>'
            f'<text x="{cx}" y="{base_y + 32}" text-anchor="middle" font-size="9.5" fill="#475569">{temp}</text>'
        )

    return f"""
    <svg viewBox="0 0 545 290" width="100%" height="auto" role="img" aria-label="Expected Calibration Error Before and After Temperature Scaling">
      <rect x="0" y="0" width="545" height="290" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/>
      <text x="16" y="23" font-size="13" font-weight="700" fill="#0B2A4A">Expected Calibration Error (ECE ↓ Lower Is Better)</text>
      <rect x="338" y="13" width="11" height="10" rx="2" fill="#FCA5A5" stroke="#DC2626"/>
      <text x="353" y="22" font-size="10" font-weight="600" fill="#334155">Before</text>
      <rect x="415" y="13" width="11" height="10" rx="2" fill="#0D9488"/>
      <text x="430" y="22" font-size="10" font-weight="600" fill="#334155">After LBFGS</text>
      <line x1="56" y1="{base_y}" x2="520" y2="{base_y}" stroke="#94A3B8" stroke-width="1.2"/>
      {''.join(elems)}
    </svg>
    """


def svg_compression_chart() -> str:
    """Left chart for Slide 10: FP32 vs INT8 model size compression + agreement pills."""
    models = [
        ("ConvNeXt-Tiny", 106.21, 26.76, "-74.8%", "100.0%"),
        ("EfficientNetV2-S", 77.87, 20.22, "-74.0%", "99.53%"),
        ("ResNet-18", 42.72, 10.74, "-74.9%", "100.0%"),
        ("DenseNet-121", 27.14, 7.16, "-73.6%", "99.07%"),
    ]
    x0 = 132
    max_w = 340
    max_mb = 115.0
    elems = []
    for g in (25, 50, 75, 100):
        gx = x0 + (g / max_mb) * max_w
        elems.append(
            f'<line x1="{gx:.1f}" y1="42" x2="{gx:.1f}" y2="270" stroke="#E2E8F0" stroke-dasharray="3 3"/>'
            f'<text x="{gx:.1f}" y="285" text-anchor="middle" font-size="9.5" fill="#64748B">{g} MB</text>'
        )

    for idx, (name, s_fp, s_int, drop, agree) in enumerate(models):
        y = 54 + idx * 54
        w_fp = (s_fp / max_mb) * max_w
        w_int = (s_int / max_mb) * max_w
        elems.append(
            f'<text x="{x0 - 10}" y="{y + 13}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0F172A">{name}</text>'
            f'<text x="{x0 - 10}" y="{y + 28}" text-anchor="end" font-size="9.5" font-weight="700" fill="#0D9488">Agree: {agree}</text>'
            f'<rect x="{x0}" y="{y}" width="{w_fp:.1f}" height="15" rx="3" fill="#CBD5E1"/>'
            f'<text x="{x0 + w_fp + 6:.1f}" y="{y + 11.5}" font-size="10" font-weight="600" fill="#475569">{s_fp:.2f} MB</text>'
            f'<rect x="{x0}" y="{y + 18}" width="{w_int:.1f}" height="15" rx="3" fill="#0077C8"/>'
            f'<text x="{x0 + w_int + 6:.1f}" y="{y + 29.5}" font-size="10.5" font-weight="700" fill="#0077C8">{s_int:.2f} MB ({drop})</text>'
        )

    return f"""
    <svg viewBox="0 0 600 302" width="100%" height="auto" role="img" aria-label="FP32 vs INT8 Compression Chart">
      <rect x="0" y="0" width="600" height="302" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/>
      <text x="18" y="25" font-size="13.5" font-weight="700" fill="#0B2A4A">M4 Per-Channel INT8 Size Reduction &amp; Parity</text>
      <rect x="370" y="14" width="12" height="11" rx="2" fill="#CBD5E1"/>
      <text x="387" y="23" font-size="10" font-weight="600" fill="#475569">FP32</text>
      <rect x="435" y="14" width="12" height="11" rx="2" fill="#0077C8"/>
      <text x="452" y="23" font-size="10" font-weight="600" fill="#0077C8">INT8 Edge (-73.6% to -74.9%)</text>
      {''.join(elems)}
    </svg>
    """


def build_html() -> str:
    """Assemble the full 12-slide presentation HTML string."""
    logo_uri = img_data_uri(LOGO_PATH)
    orig_uri = img_data_uri(IMG_ORIG)
    gradcam_uri = img_data_uri(IMG_GRADCAM)
    animal_uri = img_data_uri(IMG_ANIMAL)

    # Slide 1: Cover Slide
    s1 = f"""
    <section class="slide slide-cover active" data-slide="1">
      <div class="cover-rail">
        <div class="rail-tag">MS THESIS-I DEFENSE</div>
        <div class="rail-line"></div>
        <div class="rail-meta">
          <div class="rm-k">Program</div>
          <div class="rm-v">Masters of Data Science</div>
          <div class="rm-k">Candidate</div>
          <div class="rm-v">Ammad Sohail Karar<br/>24K-8066</div>
          <div class="rm-k">Supervisor</div>
          <div class="rm-v">Muhammad Ali Fatim</div>
          <div class="rm-k">Date</div>
          <div class="rm-v">December 2026</div>
        </div>
        <div class="rail-pills">
          <span>4-CNN Ensemble</span>
          <span>LBFGS Calibration</span>
          <span>M1 Shortcut Audit</span>
          <span>Ed25519 INT8 Edge</span>
          <span>Clinical Triage</span>
        </div>
      </div>
      <div class="cover-main">
        <div class="univ-block">
          <img src="{logo_uri}" alt="FAST-NUCES Seal" class="cover-logo"/>
          <div class="univ-text">
            <div class="univ-name">NATIONAL UNIVERSITY OF COMPUTER AND EMERGING SCIENCES</div>
            <div class="univ-dept">Karachi Campus  •  Department of Data Science</div>
          </div>
        </div>
        <div class="cover-center">
          <div class="cover-badge">THESIS 1 EVALUATION PRESENTATION</div>
          <h1 class="cover-title">Towards a Trustworthy AI Governance Framework for Livestock in Precision Livestock Farming</h1>
          <p class="cover-sub">Bridging Visual Disease Screening, Explainability, Cryptographic Edge Integrity, and Clinical Triage</p>
        </div>
        <div class="cover-bottom">
          <div class="cov-stat"><strong>4</strong><span>Disease Classes</span></div>
          <div class="cov-stat"><strong>4</strong><span>Calibrated CNNs</span></div>
          <div class="cov-stat"><strong>12</strong><span>Governance Controls</span></div>
          <div class="cov-stat"><strong>8 / 8</strong><span>Ed25519 Signed Weights</span></div>
        </div>
      </div>
    </section>
    """

    # Slide 2: Clinical Context & Motivation
    s2 = f"""
    <section class="slide" data-slide="2">
      {slide_header("01 • Clinical Context & Motivation", "Why Cattle Health AI Needs Governance Beyond Raw Accuracy", "Background")}
      <div class="slide-body grid-2-asym">
        <div class="col-stack">
          <div class="sec-subhead">Target Visual Cattle Conditions (High Herd &amp; Food-Safety Risk)</div>
          <div class="card card-accent-red">
            <div class="card-title">Foot-and-Mouth Disease (FMD)</div>
            <p class="card-line">Painful mouth, muzzle &amp; hoof blisters; high herd contagion and calf mortality risk.</p>
          </div>
          <div class="card card-accent-blue">
            <div class="card-title">Lumpy Skin Disease (LSD)</div>
            <p class="card-line">Raised skin nodules on neck, flanks &amp; udder; cutting closed nodules worsens spread.</p>
          </div>
          <div class="card card-accent-amber">
            <div class="card-title">Bovine Mastitis</div>
            <p class="card-line">Udder swelling &amp; abnormal milk; blind antibiotic dosing causes milk residue hazards.</p>
          </div>
        </div>
        <div class="col-stack">
          <div class="sec-subhead">Why High Clean-Dataset Accuracy Fails on Real Farms</div>
          <div class="card">
            <div class="pill pill-red">Failure Mode 1 — Overconfident Bad Photos</div>
            <p class="card-line">Single uncalibrated CNNs output &gt;95% confidence on blurry, dark, or non-cattle uploads.</p>
          </div>
          <div class="card">
            <div class="pill pill-amber">Failure Mode 2 — Background Shortcuts ("Clever Hans")</div>
            <p class="card-line">Models learn barn walls, mud, or grass correlations instead of true animal lesions.</p>
          </div>
          <div class="card">
            <div class="pill pill-navy">Failure Mode 3 — Unprotected Edge &amp; Blind Labels</div>
            <p class="card-line">Tamperable edge weights and bare disease names lack biosecurity, withdrawal alerts, or audit logs.</p>
          </div>
        </div>
      </div>
      {slide_footer("Rao et al. (2026), AI 7(4):137; Grubman & Baxt (2004), CMR; Coetzer & Tuppurainen (2004); Guo et al. (2017), ICML; Selvaraju et al. (2017), ICCV; Özden (2026), TARGID.", 2)}
    </section>
    """

    # Slide 3: Problem Statement & Quantified Literature Gaps
    s3 = f"""
    <section class="slide" data-slide="3">
      {slide_header("02 • Problem Statement & Literature Gaps", "Evidence From 2026 PRISMA Review Exposes Four Deployment Gaps", "Problem Definition")}
      <div class="slide-body grid-2-equal">
        <div class="col-stack">
          <div class="sec-subhead">2026 PRISMA Survey of 64 Cattle-Disease AI Studies</div>
          <div class="kpi-grid-2">
            <div class="kpi-card">
              <div class="kpi-val text-red">12%</div>
              <div class="kpi-lbl">Used Explainable AI</div>
              <div class="kpi-note">Grad-CAM in &lt;15% of studies</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-val text-red">0 / 64</div>
              <div class="kpi-lbl">Prescriptive Triage</div>
              <div class="kpi-note">Zero linked individualized care steps</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-val text-amber">&lt; 5%</div>
              <div class="kpi-lbl">Edge Compression</div>
              <div class="kpi-note">Heavy FP32 cloud models dominate</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-val text-navy">92%</div>
              <div class="kpi-lbl">Lab-Only Validation</div>
              <div class="kpi-note">Only 2 of 24 tested on farms</div>
            </div>
          </div>
        </div>
        <div class="col-stack">
          <div class="card card-navy-fill">
            <div class="card-title-white">Refined Thesis Problem Statement</div>
            <p class="card-line-white">Single-model cattle classifiers lack uncertainty filtering, shortcut auditing, tamper-resistant edge packaging, and confidence-gated clinical accountability needed by farmers and rural veterinarians.</p>
          </div>
          <div class="card">
            <div class="card-title">Three Interlocking Research Gaps Addressed</div>
            <ul class="clean-list">
              <li><strong>Gap 1 (Reliability):</strong> Accuracy without calibration or GrabCut shortcut verification.</li>
              <li><strong>Gap 2 (Security):</strong> Compression without FP32 parity checks or Ed25519 signing.</li>
              <li><strong>Gap 3 (Governance):</strong> Conceptual frameworks (Zhinong AI, Özden) untested in live cattle triage.</li>
            </ul>
          </div>
        </div>
      </div>
      {slide_footer("Dimplegowda & Shashirekha (2026), IC3AID (PRISMA 64 studies); Özden (2026), TARGID; Alhalangy & Alkhamis (2026), SAGE Open; Li et al. (2026), Zhinong AI.", 3)}
    </section>
    """

    # Slide 4: Literature Comparison Matrix
    def badge(kind: str) -> str:
        if kind == "yes":
            return '<span class="st st-yes">✓</span>'
        if kind == "part":
            return '<span class="st st-part">◐</span>'
        return '<span class="st st-no">✗</span>'

    s4 = f"""
    <section class="slide" data-slide="4">
      {slide_header("03 • Related Work Comparison", "Positioning Against Recent Livestock Vision & Governance Frameworks", "Literature Matrix")}
      <div class="slide-body">
        <table class="lit-table">
          <thead>
            <tr>
              <th style="width:24%;">Study / Standard</th>
              <th style="width:26%;">Domain &amp; Primary Method</th>
              <th class="tc">Multi-CNN</th>
              <th class="tc">Calibrated Gate</th>
              <th class="tc">XAI + Shortcut</th>
              <th class="tc">Signed INT8 Edge</th>
              <th class="tc">Vet Triage + HITL</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Achour et al. (2020)</strong></td>
              <td>Cow ID &amp; feeding (Pi 3B + DeepLab + Grad-CAM)</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
            </tr>
            <tr>
              <td><strong>Rao et al. (2026)</strong></td>
              <td>Rural cattle disease CNN screening</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
            </tr>
            <tr>
              <td><strong>Dimplegowda &amp; Shashirekha (2026)</strong></td>
              <td>Mastitis / lameness INT8 + rejection gate</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("no")}</td>
            </tr>
            <tr>
              <td><strong>Özden (2026) &amp; Alhalangy (2026)</strong></td>
              <td>NIST / Governance-by-Design blueprints</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("part")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("part")}</td>
            </tr>
            <tr>
              <td><strong>Li et al. (2026 — Zhinong AI)</strong></td>
              <td>Smallholder crop multimodal decision support</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("no")}</td>
              <td class="tc">{badge("part")}</td>
            </tr>
            <tr class="row-ours">
              <td><strong>This Thesis (Thesis 1, 2026)</strong></td>
              <td>Empirical 4-CNN Cattle Screening + Governance</td>
              <td class="tc">{badge("yes")}</td>
              <td class="tc">{badge("yes")}</td>
              <td class="tc">{badge("yes")}</td>
              <td class="tc">{badge("yes")}</td>
              <td class="tc">{badge("yes")}</td>
            </tr>
          </tbody>
        </table>
        <div class="legend-strip">
          <span><span class="st st-yes">✓</span> Implemented &amp; empirically verified</span>
          <span><span class="st st-part">◐</span> Conceptual, simulated, or partial only</span>
          <span><span class="st st-no">✗</span> Missing / not evaluated</span>
        </div>
      </div>
      {slide_footer("Achour et al. (2020), Biosystems Eng.; Rao et al. (2026), AI; Dimplegowda & Shashirekha (2026), IC3AID; Özden (2026), TARGID; Alhalangy & Alkhamis (2026), SAGE Open; Li et al. (2026), Zhinong AI.", 4)}
    </section>
    """

    # Slide 5: Research Questions & Scope Boundary
    s5 = f"""
    <section class="slide" data-slide="5">
      {slide_header("04 • Objectives & Scope Boundary", "Eight Research Questions Partitioned Across Thesis 1 and Thesis 2", "Scope & RQs")}
      <div class="slide-body grid-scope">
        <div class="card card-accent-teal">
          <div class="card-title">Thesis 1 — Empirical Baseline Platform (Completed / Finalizing)</div>
          <div class="rq-list">
            <div class="rq-item"><span class="rq-tag done">RQ1 • Done</span> Benchmark 4 CNNs across 4 cattle classes on Dataset v1 (850 / 214)</div>
            <div class="rq-item"><span class="rq-tag done">RQ2 • Done</span> Reduce overconfident errors via D1 quality gate, Vision LLM &amp; LBFGS scaling</div>
            <div class="rq-item"><span class="rq-tag done">RQ3 • Done</span> Detect barn background shortcuts via M1 Grad-CAM + GrabCut audit</div>
            <div class="rq-item"><span class="rq-tag done">RQ4 • Done</span> Compress to INT8 with parity pass &amp; Ed25519 HTTP 403 boot verification</div>
            <div class="rq-item"><span class="rq-tag done">RQ5 • Done</span> Gate FMD/LSD/Mastitis clinical triage &amp; withdrawal PDFs at ≥75% confidence</div>
            <div class="rq-item"><span class="rq-tag prog">RQ6 • Final</span> Thesis 1 synthesis &amp; full NIST AI RMF 1.0 + ISO/IEC 42001 mapping</div>
          </div>
        </div>
        <div class="col-stack">
          <div class="card card-accent-blue">
            <div class="card-title">Thesis 2 — Prospective Field Validation (Planned)</div>
            <div class="rq-list">
              <div class="rq-item"><span class="rq-tag plan">RQ7 • Part 2</span> Unseen multi-farm photos vs. dual-vet consensus + PCR (target ≥90%) &amp; SUS score</div>
              <div class="rq-item"><span class="rq-tag plan">RQ8 • Part 2</span> Animal ID 48-hour recovery loop, farmer data deletion &amp; Dataset v2 retraining</div>
            </div>
          </div>
          <div class="card card-soft-red">
            <div class="card-title">Explicitly Out of Scope in Thesis 1</div>
            <ul class="clean-list">
              <li>Non-cattle livestock species &amp; non-visual subclinical disorders</li>
              <li>Autonomous drug prescriptions or automated weight-based dosing</li>
              <li>Wearable IoT collars, public SaaS multi-tenancy &amp; DDoS defense</li>
            </ul>
          </div>
        </div>
      </div>
      {slide_footer("Sinha (2024), Cattle Disease Dataset v1; NIST AI RMF 1.0 (2023), NIST AI 100-1; ISO/IEC 42001:2023; Dimplegowda & Shashirekha (2026), IC3AID.", 5)}
    </section>
    """

    # Slide 6: Proposed System Architecture
    s6 = f"""
    <section class="slide" data-slide="6">
      {slide_header("05 • Proposed System Design", "Three-Zone Governance Architecture Implemented in cow_disease_app", "System Architecture")}
      <div class="slide-body center-svg">
        {svg_architecture_diagram()}
      </div>
      {slide_footer("NIST AI RMF 1.0 (2023); ISO/IEC 42001:2023; Alhalangy & Alkhamis (2026), SAGE Open; Özden (2026), TARGID; Guo et al. (2017), ICML; Selvaraju et al. (2017), ICCV.", 6)}
    </section>
    """

    # Slide 7: Dataset v1 & Experimental Setup
    s7 = f"""
    <section class="slide" data-slide="7">
      {slide_header("06 • Dataset & Experimental Protocol", "Four Complementary CNN Architectures Evaluated Under Fixed Protocol", "Methodology")}
      <div class="slide-body grid-2-equal">
        <div class="col-stack">
          <div class="sec-subhead">Dataset v1 Distribution Across 4 Classes</div>
          {svg_dataset_chart()}
          <div class="card card-soft-amber">
            <div class="card-title">Imbalance &amp; Preprocessing Guard</div>
            <p class="card-line"><strong>foot_mouth</strong> is the smallest class (14.9%, 32 val samples) — motivating Balanced Accuracy, MCC, and per-class INT8 recall parity over raw accuracy alone. Inputs resized to 224×224 with ImageNet normalization.</p>
          </div>
        </div>
        <div class="col-stack">
          <div class="sec-subhead">Model Architectures &amp; Reproducible Training Recipe</div>
          <table class="mini-table">
            <thead>
              <tr><th>Model Backbone</th><th>Optimizer &amp; LR</th><th>Grad-CAM Hook Layer</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>EfficientNetV2-S</strong></td><td>AdamW (3e-4, wd 0.01)</td><td><code>features[-1]</code> (1280→4)</td></tr>
              <tr><td><strong>ConvNeXt-Tiny</strong></td><td>AdamW (1e-4, wd 0.01)</td><td><code>features[-1][-1]</code> (768→4)</td></tr>
              <tr><td><strong>DenseNet-121</strong></td><td>Adam (1e-3)</td><td><code>denseblock4.l16</code> (1024→4)</td></tr>
              <tr><td><strong>ResNet-18 (Base)</strong></td><td>Adam (1e-3)</td><td><code>layer4[-1].conv2</code> (512→4)</td></tr>
            </tbody>
          </table>
          <div class="card">
            <div class="card-title">Shared Experimental Controls</div>
            <ul class="clean-list">
              <li>ImageNet weights + <code>Dropout(0.3)</code> + 4-class linear head</li>
              <li>10 epochs, batch size 32, StepLR (&gamma;=0.1 / 4 epochs) on Kaggle GPU</li>
              <li>Post-hoc LBFGS temperature scaling (<em>T</em>) fitted on 214 validation logits</li>
            </ul>
          </div>
        </div>
      </div>
      {slide_footer("Sinha (2024), Image-based Cow Disease Dataset v1; Tan & Le (2021), ICML; Liu et al. (2022), CVPR; Huang et al. (2017), CVPR; He et al. (2016), CVPR.", 7)}
    </section>
    """

    # Slide 8: Empirical Results (RQ1 & RQ2)
    s8 = f"""
    <section class="slide" data-slide="8">
      {slide_header("07 • Preliminary Results (RQ1 & RQ2)", "Complementary Accuracy & Lower ECE Across All 4 CNNs", "Benchmark Results")}
      <div class="slide-body">
        <div class="grid-charts-2">
          <div>{svg_accuracy_chart()}</div>
          <div>{svg_ece_chart()}</div>
        </div>
        <div class="takeaway-row">
          <div class="takeaway-box">
            <div class="tk-num text-navy">90.19%</div>
            <div class="tk-desc"><strong>EfficientNetV2-S Top-1 Acc</strong> (+5.61% over ResNet-18 Kaggle baseline; MCC 0.8659)</div>
          </div>
          <div class="takeaway-box">
            <div class="tk-num text-blue">87.50%</div>
            <div class="tk-desc"><strong>ConvNeXt-Tiny FMD Recall</strong> (Highest ROC-AUC 0.9771 &amp; lowest calibrated Log Loss 0.3246)</div>
          </div>
          <div class="takeaway-box">
            <div class="tk-num text-teal">4 / 4 Lower ECE</div>
            <div class="tk-desc"><strong>DenseNet-121 hits 0.0398 ECE</strong>; ensembling merges accuracy, minority recall &amp; calibration</div>
          </div>
        </div>
      </div>
      {slide_footer("Guo et al. (2017), ICML; Tan & Le (2021), ICML; Liu et al. (2022), CVPR; Huang et al. (2017), CVPR; Sinha (2024), Dataset v1.", 8)}
    </section>
    """

    # Slide 9: Explainability & Background-Shortcut Audit (RQ3 - Live App Evidence)
    s9 = f"""
    <section class="slide" data-slide="9">
      {slide_header("08 • Visual Explainability & Shortcut Audit (RQ3)", "Converting Passive Grad-CAM Maps Into Automated Shortcut Detection", "Live App Evidence")}
      <div class="slide-body grid-xai">
        <div class="col-stack">
          <div class="sec-subhead">Live Audit Sample <code>b500e36f-6e5</code> (Lumpy Skin Disease — Verdict: <span class="text-teal">PASS</span>)</div>
          <div class="triptych">
            <div class="trip-card">
              <img src="{orig_uri}" alt="Original Lumpy Skin Input"/>
              <div class="trip-cap"><strong>1. Original Photo</strong><span>Pred: lumpy_skin (98.98%)</span></div>
            </div>
            <div class="trip-card">
              <img src="{gradcam_uri}" alt="Grad-CAM Overlay"/>
              <div class="trip-cap"><strong>2. Grad-CAM Map</strong><span>88.4% Focus on Nodules</span></div>
            </div>
            <div class="trip-card">
              <img src="{animal_uri}" alt="GrabCut Animal-Only Counterfactual"/>
              <div class="trip-cap"><strong>3. Animal-Only Mask</strong><span>84.54% vs. 44.19% Bg-Only</span></div>
            </div>
          </div>
        </div>
        <div class="col-stack">
          <div class="card card-navy-fill">
            <div class="card-title-white">M1 Foreground Focus Ratio</div>
            <div class="formula-box">F<sub>fg</sub> = [ &Sigma; (A<sub>CAM</sub> &odot; M<sub>fg</sub>) / (&Sigma; A<sub>CAM</sub> + &epsilon;) ] &times; 100%</div>
            <p class="card-line-white">Uses 3-iteration OpenCV GrabCut mask <em>M<sub>fg</sub></em> with deterministic 38% ellipse fallback on tight close-ups.</p>
          </div>
          <div class="card">
            <div class="card-title">Automated Escalation Rules (Logged in <code>m1_audit.jsonl</code>)</div>
            <ul class="clean-list">
              <li><strong class="text-red">BLOCK_SHORTCUT:</strong> Background-only image still predicts same class with &ge; 0.65 confidence.</li>
              <li><strong class="text-amber">WARN_SHORTCUT:</strong> Masking background flips class, drops confidence &gt; 0.25, or <em>F<sub>fg</sub> &lt; 45%</em>.</li>
              <li><strong>Empirical Yield:</strong> 7 M1 audits logged; caught 99%-confident off-domain/car &amp; background false positives.</li>
            </ul>
          </div>
        </div>
      </div>
      {slide_footer("Selvaraju et al. (2017), ICCV (Grad-CAM); Achour et al. (2020), Biosystems Eng.; Rao et al. (2026), AI 7(4):137.", 9)}
    </section>
    """

    # Slide 10: Edge INT8 & Cryptographic Security (RQ4)
    s10 = f"""
    <section class="slide" data-slide="10">
      {slide_header("09 • Edge INT8 Compression & Weight Integrity (RQ4)", "~74% Size Reduction With Zero Minority Recall Loss & Tamper Guard", "Edge Security")}
      <div class="slide-body grid-2-equal">
        <div>{svg_compression_chart()}</div>
        <div class="col-stack">
          <div class="card card-accent-teal">
            <div class="card-title">M4 Per-Channel INT8 Parity Gate — 4 / 4 PASS</div>
            <ul class="clean-list">
              <li><strong>Compression:</strong> 73.6%–74.9% smaller; DenseNet-121 drops to <strong>7.16 MB</strong> (&lt;15 MB target).</li>
              <li><strong>Fidelity:</strong> 99.07%–100.0% FP32-vs-INT8 prediction agreement.</li>
              <li><strong>Safety Check:</strong> <strong>0.0000 recall drop</strong> on minority FMD class across all 4 quantized CNNs.</li>
            </ul>
          </div>
          <div class="card card-accent-red">
            <div class="card-title">Fail-Closed Cryptographic Supply-Chain Guard</div>
            <ul class="clean-list">
              <li><strong>Ed25519 Boot Signing:</strong> 8 / 8 weight artifacts (4 FP32 + 4 INT8) verified via PubKey <code>1a5005718e8ec911</code>.</li>
              <li><strong>Tamper Rejection:</strong> Any corrupted byte triggers <strong>100% fail-closed HTTP 403</strong> (verified via tamper simulator).</li>
              <li><strong>Reproducibility:</strong> DVC <code>.pth.dvc</code> MD5 locks + Dataset v1 <code>model_lineage.json</code> hashes.</li>
            </ul>
          </div>
        </div>
      </div>
      {slide_footer("Dimplegowda & Shashirekha (2026), IC3AID (<15 MB INT8 benchmark); Özden (2026), TARGID; NIST AI RMF 1.0 (MANAGE 2.4); ISO/IEC 42001:2023 (Annex A.8.4).", 10)}
    </section>
    """

    # Slide 11: Clinical Triage & Governance Mapping (RQ5)
    s11 = f"""
    <section class="slide" data-slide="11">
      {slide_header("10 • Clinical Triage & Standards Governance (RQ5)", "75%-Confidence-Gated Veterinary Triage Mapped to NIST & ISO 42001", "Clinical Safety")}
      <div class="slide-body">
        <div class="gate-flow">
          <div class="gf-node gf-in">
            <div class="gf-k">Decision Gate Inputs</div>
            <div class="gf-v">Calibrated Prob &ge; 75%<br/>&ge; 3/4 CNN Agreement<br/>Clean M1 Focus</div>
          </div>
          <div class="gf-arrow">&rarr;</div>
          <div class="gf-node gf-pass">
            <div class="gf-k">PASS &rarr; Deterministic Clinical Triage</div>
            <div class="gf-v">• FMD / LSD / Mastitis 3-Question Symptom Check<br/>• Strict First-Aid vs. Vet-Only Rx Boundary<br/>• Mandatory Milk &amp; Meat Withdrawal Alert + Signed <code>OP-...</code> PDF</div>
          </div>
          <div class="gf-node gf-escalate">
            <div class="gf-k">&lt; 75% or M1 Flag &rarr; HITL</div>
            <div class="gf-v">Auto-routed to CAIO &amp; Vet Queue with override reason logged in <code>hitl_decisions.jsonl</code></div>
          </div>
        </div>

        <div class="audit-kpis">
          <div class="ak-item"><strong>37</strong><span>Inference Audit Events</span></div>
          <div class="ak-item"><strong>7</strong><span>M1 Shortcut Audits</span></div>
          <div class="ak-item"><strong>4</strong><span>Signed Triage PDFs</span></div>
          <div class="ak-item"><strong>5</strong><span>Logged Vet HITL Overrides</span></div>
        </div>

        <div class="nist-grid">
          <div class="ng-card"><div class="ng-h">GOVERN (1.1–1.7) • ISO 6.1/9.1</div><p>75% escalation gate, CAIO/vet HITL accountability, signed <code>OP-...</code> tokens.</p></div>
          <div class="ng-card"><div class="ng-h">MAP (2.2–5.1) • ISO A.7.2</div><p>EXIF/SHA-256 metadata, Vision LLM cow/part filter, Dataset v1 class-imbalance map.</p></div>
          <div class="ng-card"><div class="ng-h">MEASURE (2.5–3.2) • ISO A.6.2/A.8</div><p>4-CNN metrics, LBFGS ECE, M1 GrabCut shortcut scores, M4 INT8 parity checks.</p></div>
          <div class="ng-card"><div class="ng-h">MANAGE (2.4–4.3) • ISO 8.4/A.8.4</div><p>Ed25519 HTTP 403 block, deterministic Rx guardrails, printable farm handouts.</p></div>
        </div>
      </div>
      {slide_footer("Alhalangy & Alkhamis (2026), SAGE Open; Li et al. (2026), Zhinong AI; NIST AI RMF 1.0 (2023), NIST AI 100-1; ISO/IEC 42001:2023.", 11)}
    </section>
    """

    # Slide 12: Thesis-II Plan, Risks & Closing
    s12 = f"""
    <section class="slide" data-slide="12">
      {slide_header("11 • MS Thesis-II Plan & Closing", "16-Week Field Validation Roadmap, Risk Mitigation & Contributions", "Next Semester & Q&A")}
      <div class="slide-body">
        <div class="sec-subhead">MS Thesis-II Execution Roadmap (16 Weeks)</div>
        <div class="roadmap-grid">
          <div class="rm-step"><div class="rm-wk">Weeks 1–2</div><div class="rm-t">Ethics &amp; Protocol</div><div class="rm-d">Farm consent &amp; dual-vet PCR rubric</div></div>
          <div class="rm-step"><div class="rm-wk">Weeks 3–6</div><div class="rm-t">Field Collection</div><div class="rm-d">Multi-barn photos + PCR validation</div></div>
          <div class="rm-step"><div class="rm-wk">Weeks 6–9</div><div class="rm-t">Edge &amp; 48h Loop</div><div class="rm-d">ONNX/INT8 timing + Animal ID SQLite</div></div>
          <div class="rm-step"><div class="rm-wk">Weeks 9–11</div><div class="rm-t">Dataset v2</div><div class="rm-d">Retrain from HITL overrides &amp; re-sign</div></div>
          <div class="rm-step"><div class="rm-wk">Weeks 12–13</div><div class="rm-t">Vet &amp; SUS Study</div><div class="rm-d">&ge;90% agreement, Kappa &amp; SUS usability</div></div>
          <div class="rm-step"><div class="rm-wk">Weeks 14–16</div><div class="rm-t">Final Defense</div><div class="rm-d">Manuscript, DVC bundle &amp; dossier</div></div>
        </div>

        <div class="risk-grid">
          <div class="risk-card">
            <div class="risk-h"><span class="st-badge-hi">HIGH</span> Outbreak &amp; PCR Scarcity</div>
            <p>Partner early with teaching vet clinics; pair live outbreaks with archived PCR referrals.</p>
          </div>
          <div class="risk-card">
            <div class="risk-h"><span class="st-badge-hi">HIGH</span> Unseen Barn Domain Shift</div>
            <p>Enforce D1 capture checks, pilot threshold tuning &amp; GrabCut background augmentation.</p>
          </div>
          <div class="risk-card">
            <div class="risk-h"><span class="st-badge-md">MED</span> Farm Privacy &amp; Key Exposure</div>
            <p>Strip EXIF GPS, add farmer delete-my-record control &amp; keep private keys offline.</p>
          </div>
        </div>

        <div class="closing-banner">
          <div>
            <div class="cb-title">Contribution: First Empirical End-to-End Governance-by-Design Cattle Screening Platform</div>
            <div class="cb-sub">Calibrated 4-CNN Ensemble • M1 Shortcut Audit • Ed25519 INT8 Edge • Deterministic Veterinary Triage</div>
          </div>
          <div class="cb-qa">Thank You<br/><span>Questions &amp; Live Demo Ready</span></div>
        </div>
      </div>
      {slide_footer("Shafiq et al. (2026), Letters in Animal Biology; Dimplegowda & Shashirekha (2026), IC3AID; Li et al. (2026), Zhinong AI; Anidu & Dara (2021), IEEE ISTAS.", 12)}
    </section>
    """

    slides_html = "\n".join([s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MS Thesis-I Defense Presentation — Trustworthy Livestock AI Governance</title>
  <style>
    *, *::before, *::after {{
      box-sizing: border-box;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }}
    :root {{
      --navy: #0B2A4A;
      --blue: #0077C8;
      --teal: #0D9488;
      --amber: #D97706;
      --red: #DC2626;
      --slate: #0F172A;
      --muted: #475569;
      --bg: #F8FAFC;
      --border: #E2E8F0;
    }}
    html, body {{
      margin: 0;
      padding: 0;
      font-family: "Segoe UI", Arial, Helvetica, sans-serif;
      color: var(--slate);
      background: #1E293B;
    }}
    code {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 0.9em;
      background: #F1F5F9;
      padding: 1px 4px;
      border-radius: 3px;
      color: #0F172A;
    }}

    /* Fixed 16:9 Slide Geometry (1280x720 = 13.333in x 7.5in at 96dpi) */
    .deck-viewport {{
      width: 100vw;
      height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }}
    .slide {{
      width: 13.333in;
      height: 7.5in;
      background: var(--bg);
      position: relative;
      display: none;
      flex-direction: column;
      padding: 0.38in 0.5in 0.30in;
      overflow: hidden;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45);
      transform-origin: center center;
    }}
    .slide.active {{
      display: flex;
    }}

    /* Slide 1: Cover Layout */
    .slide-cover {{
      padding: 0;
      flex-direction: row;
      background: #FFFFFF;
    }}
    .cover-rail {{
      width: 3.35in;
      height: 100%;
      background: linear-gradient(175deg, #0B2A4A 0%, #0F3B68 100%);
      color: #FFFFFF;
      padding: 0.48in 0.38in;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .rail-tag {{
      font-size: 11pt;
      font-weight: 700;
      letter-spacing: 1.5pt;
      color: #7DD3FC;
    }}
    .rail-line {{
      width: 56px;
      height: 4px;
      background: #0D9488;
      margin: 10px 0 18px;
      border-radius: 2px;
    }}
    .rail-meta {{
      margin-bottom: auto;
    }}
    .rm-k {{
      font-size: 8.5pt;
      text-transform: uppercase;
      letter-spacing: 0.8pt;
      color: #93C5FD;
      margin-top: 14px;
    }}
    .rm-v {{
      font-size: 11.5pt;
      font-weight: 600;
      color: #FFFFFF;
      line-height: 1.35;
      margin-top: 2px;
    }}
    .rail-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .rail-pills span {{
      font-size: 8.5pt;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.12);
      border: 1px solid rgba(125, 211, 252, 0.35);
      color: #E0F2FE;
      padding: 4px 8px;
      border-radius: 4px;
    }}
    .cover-main {{
      flex: 1;
      padding: 0.46in 0.56in;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      background: radial-gradient(circle at top right, #EFF6FF 0%, #FFFFFF 55%);
    }}
    .univ-block {{
      display: flex;
      align-items: center;
      gap: 18px;
      border-bottom: 2px solid #E2E8F0;
      padding-bottom: 16px;
    }}
    .cover-logo {{
      width: 78px;
      height: 78px;
      object-fit: contain;
    }}
    .univ-name {{
      font-size: 14.5pt;
      font-weight: 800;
      color: var(--navy);
      letter-spacing: 0.3pt;
    }}
    .univ-dept {{
      font-size: 11.5pt;
      font-weight: 600;
      color: var(--blue);
      margin-top: 3px;
    }}
    .cover-center {{
      margin: auto 0;
    }}
    .cover-badge {{
      display: inline-block;
      background: #E0F2FE;
      color: #0369A1;
      font-size: 9.5pt;
      font-weight: 700;
      letter-spacing: 0.8pt;
      padding: 5px 12px;
      border-radius: 4px;
      margin-bottom: 14px;
    }}
    .cover-title {{
      font-size: 27pt;
      font-weight: 800;
      color: var(--navy);
      line-height: 1.2;
      margin: 0 0 14px;
    }}
    .cover-sub {{
      font-size: 13pt;
      color: var(--muted);
      line-height: 1.45;
      margin: 0;
      max-width: 92%;
    }}
    .cover-bottom {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      border-top: 1px solid #E2E8F0;
      padding-top: 16px;
    }}
    .cov-stat {{
      background: #F8FAFC;
      border: 1px solid #E2E8F0;
      border-left: 4px solid var(--blue);
      border-radius: 6px;
      padding: 10px 12px;
    }}
    .cov-stat strong {{
      display: block;
      font-size: 16pt;
      color: var(--navy);
      font-weight: 800;
    }}
    .cov-stat span {{
      font-size: 9.5pt;
      color: var(--muted);
      font-weight: 600;
    }}

    /* Header & Footer */
    .slide-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 20px;
      border-bottom: 2.5px solid var(--navy);
      padding-bottom: 10px;
      margin-bottom: 14px;
    }}
    .hdr-kicker {{
      font-size: 9.5pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.9pt;
      color: var(--blue);
      margin-bottom: 2px;
    }}
    .hdr-title {{
      font-size: 19pt;
      font-weight: 800;
      color: var(--navy);
      margin: 0;
      line-height: 1.15;
    }}
    .hdr-badge {{
      background: #0B2A4A;
      color: #FFFFFF;
      font-size: 9.5pt;
      font-weight: 700;
      padding: 5px 12px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .slide-body {{
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      min-height: 0;
    }}
    .slide-ftr {{
      margin-top: auto;
      border-top: 1px solid #CBD5E1;
      padding-top: 7px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      font-size: 8.5pt;
      color: #475569;
    }}
    .ftr-ref {{
      line-height: 1.25;
    }}
    .ftr-num {{
      font-weight: 700;
      color: var(--navy);
      white-space: nowrap;
      font-size: 9pt;
    }}

    /* Reusable Grids & Cards */
    .grid-2-equal {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      align-items: stretch;
    }}
    .grid-2-asym {{
      display: grid;
      grid-template-columns: 0.95fr 1.05fr;
      gap: 22px;
      align-items: stretch;
    }}
    .grid-scope {{
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 20px;
      align-items: center;
    }}
    .slide svg {{
      display: block;
      width: 100%;
      height: auto;
      flex: 0 0 auto;
    }}
    .grid-charts-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      margin-bottom: 14px;
    }}
    .grid-xai {{
      display: grid;
      grid-template-columns: 1.18fr 0.82fr;
      gap: 20px;
      align-items: center;
    }}
    .col-stack {{
      display: flex;
      flex-direction: column;
      gap: 11px;
      justify-content: center;
    }}
    .sec-subhead {{
      font-size: 11.5pt;
      font-weight: 700;
      color: var(--navy);
      margin-bottom: 2px;
    }}
    .card {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 13px 16px;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }}
    .card-accent-red {{ border-left: 5px solid var(--red); }}
    .card-accent-blue {{ border-left: 5px solid var(--blue); }}
    .card-accent-amber {{ border-left: 5px solid var(--amber); }}
    .card-accent-teal {{ border-left: 5px solid var(--teal); }}
    .card-soft-amber {{ background: #FFFBEB; border-color: #FDE68A; border-left: 5px solid var(--amber); }}
    .card-soft-red {{ background: #FEF2F2; border-color: #FECACA; border-left: 5px solid var(--red); }}
    .card-navy-fill {{ background: var(--navy); border-color: var(--navy); color: #FFFFFF; }}
    .card-title {{
      font-size: 12.5pt;
      font-weight: 700;
      color: var(--navy);
      margin-bottom: 5px;
    }}
    .card-title-white {{
      font-size: 13pt;
      font-weight: 700;
      color: #7DD3FC;
      margin-bottom: 6px;
    }}
    .card-line {{
      margin: 0;
      font-size: 11pt;
      line-height: 1.42;
      color: #334155;
    }}
    .card-line-white {{
      margin: 0;
      font-size: 11pt;
      line-height: 1.42;
      color: #F1F5F9;
    }}
    .pill {{
      display: inline-block;
      font-size: 10pt;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 4px;
      margin-bottom: 6px;
    }}
    .pill-red {{ background: #FEE2E2; color: #991B1B; }}
    .pill-amber {{ background: #FEF3C7; color: #92400E; }}
    .pill-navy {{ background: #E0E7FF; color: #1E3A8A; }}
    .clean-list {{
      margin: 4px 0 0 18px;
      padding: 0;
      font-size: 10.8pt;
      line-height: 1.48;
      color: #334155;
    }}
    .clean-list li {{ margin-bottom: 4px; }}

    /* Slide 3 KPIs */
    .kpi-grid-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }}
    .kpi-card {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 16px;
      text-align: center;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }}
    .kpi-val {{
      font-size: 28pt;
      font-weight: 800;
      line-height: 1.05;
      margin-bottom: 5px;
    }}
    .kpi-lbl {{
      font-size: 11.5pt;
      font-weight: 700;
      color: var(--slate);
    }}
    .kpi-note {{
      font-size: 9.5pt;
      color: var(--muted);
      margin-top: 3px;
    }}
    .text-red {{ color: var(--red); }}
    .text-amber {{ color: var(--amber); }}
    .text-navy {{ color: var(--navy); }}
    .text-blue {{ color: var(--blue); }}
    .text-teal {{ color: var(--teal); }}

    /* Slide 4 Literature Table */
    .lit-table {{
      width: 100%;
      border-collapse: collapse;
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      font-size: 10.8pt;
    }}
    .lit-table th {{
      background: var(--navy);
      color: #FFFFFF;
      text-align: left;
      padding: 10px 12px;
      font-size: 10.2pt;
      font-weight: 700;
    }}
    .lit-table td {{
      padding: 10px 12px;
      border-bottom: 1px solid #E2E8F0;
      color: #1E293B;
      vertical-align: middle;
    }}
    .lit-table th.tc, .lit-table td.tc {{ text-align: center; }}
    .row-ours td {{
      background: #ECFEFF;
      border-top: 2px solid var(--teal);
      border-bottom: 2px solid var(--teal);
      color: #0F172A;
    }}
    .st {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: 999px;
      font-weight: 800;
      font-size: 11pt;
    }}
    .st-yes {{ background: #CCFBF1; color: #0F766E; border: 1px solid #14B8A6; }}
    .st-part {{ background: #FEF3C7; color: #B45309; border: 1px solid #F59E0B; }}
    .st-no {{ background: #FEE2E2; color: #B91C1C; border: 1px solid #F87171; }}
    .legend-strip {{
      display: flex;
      gap: 28px;
      justify-content: center;
      margin-top: 14px;
      font-size: 10pt;
      color: var(--muted);
      font-weight: 600;
    }}

    /* Slide 5 RQ List */
    .rq-list {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 6px;
    }}
    .rq-item {{
      font-size: 10.6pt;
      line-height: 1.35;
      color: #1E293B;
      background: #F8FAFC;
      border: 1px solid #E2E8F0;
      border-radius: 6px;
      padding: 7px 10px;
    }}
    .rq-tag {{
      display: inline-block;
      font-size: 9pt;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
      margin-right: 6px;
    }}
    .rq-tag.done {{ background: #DCFCE7; color: #166534; }}
    .rq-tag.prog {{ background: #FEF3C7; color: #92400E; }}
    .rq-tag.plan {{ background: #DBEAFE; color: #1E40AF; }}

    /* Slide 6 SVG */
    .center-svg {{
      align-items: center;
    }}

    /* Slide 7 Mini Table */
    .mini-table {{
      width: 100%;
      border-collapse: collapse;
      background: #FFFFFF;
      border: 1px solid var(--border);
      font-size: 10.2pt;
    }}
    .mini-table th {{
      background: var(--navy);
      color: #FFFFFF;
      text-align: left;
      padding: 8px 10px;
      font-size: 9.8pt;
    }}
    .mini-table td {{
      padding: 8px 10px;
      border-bottom: 1px solid #E2E8F0;
    }}

    /* Slide 8 Takeaways */
    .takeaway-row {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
    }}
    .takeaway-box {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 11px 14px;
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .tk-num {{
      font-size: 16pt;
      font-weight: 800;
      white-space: nowrap;
    }}
    .tk-desc {{
      font-size: 10pt;
      line-height: 1.32;
      color: #334155;
    }}

    /* Slide 9 Triptych */
    .triptych {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
    }}
    .trip-card {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
    }}
    .trip-card img {{
      width: 100%;
      height: 235px;
      object-fit: cover;
      display: block;
    }}
    .trip-cap {{
      padding: 9px 10px;
      text-align: center;
      background: #F8FAFC;
      border-top: 1px solid #E2E8F0;
    }}
    .trip-cap strong {{
      display: block;
      font-size: 10.8pt;
      color: var(--navy);
    }}
    .trip-cap span {{
      font-size: 9.5pt;
      color: var(--muted);
      font-weight: 600;
    }}
    .formula-box {{
      background: rgba(255, 255, 255, 0.12);
      border: 1px solid rgba(125, 211, 252, 0.35);
      border-radius: 6px;
      padding: 8px 12px;
      text-align: center;
      font-family: "Times New Roman", serif;
      font-size: 13pt;
      color: #FFFFFF;
      margin: 6px 0 8px;
    }}

    /* Slide 11 Triage & NIST Grid */
    .gate-flow {{
      display: flex;
      align-items: stretch;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .gf-node {{
      border-radius: 8px;
      padding: 13px 15px;
      flex: 1;
    }}
    .gf-in {{ background: #EFF6FF; border: 1.5px solid #3B82F6; flex: 0.72; }}
    .gf-pass {{ background: #F0FDF4; border: 1.5px solid #16A34A; flex: 1.35; }}
    .gf-escalate {{ background: #FFF7ED; border: 1.5px solid #EA580C; flex: 0.85; }}
    .gf-arrow {{
      display: flex;
      align-items: center;
      font-size: 20pt;
      font-weight: 800;
      color: var(--navy);
    }}
    .gf-k {{
      font-size: 11pt;
      font-weight: 800;
      color: var(--navy);
      margin-bottom: 5px;
    }}
    .gf-v {{
      font-size: 10.3pt;
      line-height: 1.42;
      color: #1E293B;
    }}
    .audit-kpis {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      margin-bottom: 14px;
    }}
    .ak-item {{
      background: var(--navy);
      color: #FFFFFF;
      border-radius: 8px;
      padding: 10px 14px;
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .ak-item strong {{
      font-size: 20pt;
      font-weight: 800;
      color: #7DD3FC;
    }}
    .ak-item span {{
      font-size: 10pt;
      font-weight: 600;
      line-height: 1.25;
    }}
    .nist-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
    }}
    .ng-card {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-top: 4px solid var(--blue);
      border-radius: 6px;
      padding: 10px 12px;
    }}
    .ng-h {{
      font-size: 10pt;
      font-weight: 800;
      color: var(--navy);
      margin-bottom: 4px;
    }}
    .ng-card p {{
      margin: 0;
      font-size: 9.8pt;
      line-height: 1.38;
      color: #334155;
    }}

    /* Slide 12 Roadmap & Closing */
    .roadmap-grid {{
      display: grid;
      grid-template-columns: repeat(6, 1fr);
      gap: 10px;
      margin: 6px 0 14px;
    }}
    .rm-step {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-top: 4px solid var(--blue);
      border-radius: 7px;
      padding: 10px 10px;
    }}
    .rm-wk {{
      font-size: 9pt;
      font-weight: 800;
      color: var(--blue);
      text-transform: uppercase;
    }}
    .rm-t {{
      font-size: 10.8pt;
      font-weight: 700;
      color: var(--navy);
      margin: 3px 0;
    }}
    .rm-d {{
      font-size: 9.5pt;
      line-height: 1.32;
      color: #475569;
    }}
    .risk-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
      margin-bottom: 14px;
    }}
    .risk-card {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 11px 14px;
    }}
    .risk-h {{
      font-size: 10.8pt;
      font-weight: 700;
      color: var(--navy);
      margin-bottom: 5px;
    }}
    .risk-card p {{
      margin: 0;
      font-size: 10pt;
      line-height: 1.36;
      color: #334155;
    }}
    .st-badge-hi {{
      background: #FEE2E2;
      color: #B91C1C;
      font-size: 8.5pt;
      padding: 2px 6px;
      border-radius: 4px;
      margin-right: 4px;
    }}
    .st-badge-md {{
      background: #FEF3C7;
      color: #B45309;
      font-size: 8.5pt;
      padding: 2px 6px;
      border-radius: 4px;
      margin-right: 4px;
    }}
    .closing-banner {{
      background: linear-gradient(135deg, #0B2A4A 0%, #0F4C81 100%);
      color: #FFFFFF;
      border-radius: 10px;
      padding: 16px 22px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
    }}
    .cb-title {{
      font-size: 13pt;
      font-weight: 800;
      color: #7DD3FC;
      margin-bottom: 4px;
    }}
    .cb-sub {{
      font-size: 10.5pt;
      color: #E2E8F0;
    }}
    .cb-qa {{
      text-align: right;
      font-size: 17pt;
      font-weight: 800;
      color: #FFFFFF;
      white-space: nowrap;
      line-height: 1.2;
    }}
    .cb-qa span {{
      font-size: 10pt;
      font-weight: 600;
      color: #99F6E4;
    }}

    /* Screen Presentation Controls */
    .nav-bar {{
      position: fixed;
      bottom: 14px;
      right: 18px;
      display: flex;
      align-items: center;
      gap: 8px;
      background: rgba(15, 23, 42, 0.88);
      border: 1px solid rgba(148, 163, 184, 0.35);
      padding: 6px 12px;
      border-radius: 999px;
      color: #F8FAFC;
      font-size: 12px;
      z-index: 999;
      backdrop-filter: blur(6px);
    }}
    .nav-bar button {{
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      padding: 4px 10px;
      cursor: pointer;
      font-weight: 600;
      font-size: 12px;
    }}
    .nav-bar button:hover {{
      background: #0077C8;
      border-color: #0077C8;
    }}

    @media print {{
      @page {{
        size: 13.333in 7.5in;
        margin: 0;
      }}
      html, body {{
        margin: 0 !important;
        padding: 0 !important;
        background: #FFFFFF !important;
      }}
      .deck-viewport {{
        display: block !important;
        width: auto !important;
        height: auto !important;
        overflow: visible !important;
      }}
      .nav-bar {{
        display: none !important;
      }}
      .slide {{
        display: flex !important;
        width: 13.333in !important;
        height: 7.5in !important;
        margin: 0 !important;
        box-shadow: none !important;
        transform: none !important;
        page-break-after: always;
        break-after: page;
        overflow: hidden !important;
      }}
      .slide:last-of-type {{
        page-break-after: auto;
        break-after: auto;
      }}
    }}
  </style>
</head>
<body>
  <main class="deck-viewport" id="deck">
    {slides_html}
  </main>

  <div class="nav-bar" aria-label="Slide Navigation">
    <button type="button" id="btnPrev" title="Previous Slide (Left Arrow)">&#9664; Prev</button>
    <span id="slideCounter">1 / 12</span>
    <button type="button" id="btnNext" title="Next Slide (Right Arrow / Space)">Next &#9654;</button>
    <button type="button" id="btnFs" title="Toggle Fullscreen (F)">Fullscreen</button>
  </div>

  <script>
    (function () {{
      const slides = Array.from(document.querySelectorAll('.slide'));
      const counter = document.getElementById('slideCounter');
      let current = 0;

      function fitSlide() {{
        if (window.matchMedia('print').matches) return;
        const active = slides[current];
        if (!active) return;
        const targetW = 1280;
        const targetH = 720;
        const scale = Math.min((window.innerWidth - 24) / targetW, (window.innerHeight - 24) / targetH);
        active.style.transform = `scale(${{Math.max(0.25, scale)}})`;
      }}

      function show(idx) {{
        current = Math.max(0, Math.min(slides.length - 1, idx));
        slides.forEach((s, i) => {{
          s.classList.toggle('active', i === current);
          if (i !== current) s.style.transform = '';
        }});
        counter.textContent = `${{current + 1}} / ${{slides.length}}`;
        fitSlide();
      }}

      document.getElementById('btnPrev').addEventListener('click', () => show(current - 1));
      document.getElementById('btnNext').addEventListener('click', () => show(current + 1));
      document.getElementById('btnFs').addEventListener('click', () => {{
        if (!document.fullscreenElement) {{
          document.documentElement.requestFullscreen?.();
        }} else {{
          document.exitFullscreen?.();
        }}
      }});

      window.addEventListener('keydown', (e) => {{
        if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {{
          e.preventDefault();
          show(current + 1);
        }} else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{
          e.preventDefault();
          show(current - 1);
        }} else if (e.key === 'Home') {{
          e.preventDefault();
          show(0);
        }} else if (e.key === 'End') {{
          e.preventDefault();
          show(slides.length - 1);
        }} else if (e.key === 'f' || e.key === 'F') {{
          document.getElementById('btnFs').click();
        }}
      }});

      window.addEventListener('resize', fitSlide);
      const hashIdx = parseInt((location.hash || '').replace('#', ''), 10);
      show(Number.isFinite(hashIdx) ? hashIdx - 1 : 0);
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    """Write the standalone HTML deck and compile it to a 16:9 PDF via Chrome."""
    html_text = build_html()
    OUT_HTML.write_text(html_text, encoding="utf-8")
    print(f"Written interactive HTML deck: {OUT_HTML}")

    if not CHROME_EXE.is_file():
        raise FileNotFoundError(f"Chrome executable not found at {CHROME_EXE}")

    cmd = [
        str(CHROME_EXE),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        OUT_HTML.as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not OUT_PDF.is_file():
        raise RuntimeError(
            f"Chrome PDF generation failed (rc={proc.returncode}): {proc.stderr or proc.stdout}"
        )

    size_bytes = OUT_PDF.stat().st_size
    print(f"PDF presentation generated: {OUT_PDF} ({size_bytes} bytes)")


if __name__ == "__main__":
    main()
