import re
import textwrap
import threading
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
from PIL import Image

APP_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = APP_DIR / "logs" / "uploads"
REPORTS_DIR = APP_DIR / "logs" / "reports"

_PDF_LOCK = threading.Lock()

CLASS_NAMES = {
    "foot_mouth": "Foot-and-Mouth Disease (FMD)",
    "healthy": "Healthy (No Disease Lesions)",
    "lumpy_skin": "Lumpy Skin Disease (LSD)",
    "mastitis": "Bovine Mastitis",
}


class _PdfCanvas:
    """Simple US-Letter vertical flow layout helper over matplotlib PdfPages."""

    PAGE_W = 8.5
    PAGE_H = 11.0
    MARGIN = 0.55
    CONTENT_W = 8.5 - 2 * 0.55

    def __init__(self, pdf: PdfPages, subtitle: str) -> None:
        self.pdf = pdf
        self.subtitle = subtitle
        self.fig = None
        self.ax = None
        self.y = self.PAGE_H - self.MARGIN
        self.page_num = 0
        self._new_page(is_first=True)

    def _new_page(self, is_first: bool = False) -> None:
        if self.fig is not None:
            self.pdf.savefig(self.fig)
            plt.close(self.fig)
        self.page_num += 1
        fig = plt.figure(figsize=(self.PAGE_W, self.PAGE_H), dpi=150)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, self.PAGE_W)
        ax.set_ylim(0, self.PAGE_H)
        ax.axis("off")
        fig.patch.set_facecolor("#ffffff")
        self.fig = fig
        self.ax = ax

        if is_first:
            banner = FancyBboxPatch(
                (self.MARGIN, self.PAGE_H - self.MARGIN - 0.78),
                self.CONTENT_W,
                0.78,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                facecolor="#0f172a",
                edgecolor="#0f172a",
            )
            ax.add_patch(banner)
            ax.text(
                self.MARGIN + 0.18,
                self.PAGE_H - self.MARGIN - 0.30,
                "VETERINARY AI CLINICAL DIAGNOSTIC & TREATMENT REPORT",
                fontsize=12.5,
                fontweight="bold",
                color="#ffffff",
                va="center",
            )
            ax.text(
                self.MARGIN + 0.18,
                self.PAGE_H - self.MARGIN - 0.57,
                self.subtitle,
                fontsize=8.2,
                color="#cbd5e1",
                va="center",
            )
            self.y = self.PAGE_H - self.MARGIN - 0.94
        else:
            ax.text(
                self.MARGIN,
                self.PAGE_H - self.MARGIN - 0.12,
                f"Veterinary AI Clinical Report (Continued · Page {self.page_num})",
                fontsize=9.5,
                fontweight="bold",
                color="#334155",
                va="center",
            )
            ax.plot(
                [self.MARGIN, self.PAGE_W - self.MARGIN],
                [self.PAGE_H - self.MARGIN - 0.25, self.PAGE_H - self.MARGIN - 0.25],
                color="#cbd5e1",
                linewidth=0.8,
            )
            self.y = self.PAGE_H - self.MARGIN - 0.42

        ax.text(
            self.PAGE_W / 2,
            0.28,
            f"Cattle AI Diagnostics Platform · Page {self.page_num}",
            fontsize=7.5,
            color="#64748b",
            ha="center",
            va="center",
        )

    def ensure_space(self, needed_in: float) -> None:
        if self.y - needed_in < self.MARGIN + 0.2:
            self._new_page(is_first=False)

    def draw_box(
        self,
        title: str,
        lines: list[tuple[str, dict[str, Any]]],
        facecolor: str = "#f8fafc",
        edgecolor: str = "#cbd5e1",
        title_color: str = "#0f172a",
        line_h: float = 0.165,
        pad_top: float = 0.28,
        pad_bottom: float = 0.10,
    ) -> None:
        assert self.ax is not None
        total_h = pad_top + len(lines) * line_h + pad_bottom
        self.ensure_space(total_h + 0.08)
        top_y = self.y
        bot_y = top_y - total_h
        box = FancyBboxPatch(
            (self.MARGIN, bot_y),
            self.CONTENT_W,
            total_h,
            boxstyle="round,pad=0.015,rounding_size=0.06",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=1.0,
        )
        self.ax.add_patch(box)
        self.ax.text(
            self.MARGIN + 0.14,
            top_y - 0.16,
            title,
            fontsize=9.5,
            fontweight="bold",
            color=title_color,
            va="center",
        )
        cur_y = top_y - pad_top - 0.06
        for txt, style in lines:
            self.ax.text(
                self.MARGIN + 0.16,
                cur_y,
                txt,
                fontsize=style.get("fontsize", 8.2),
                fontweight=style.get("fontweight", "normal"),
                fontfamily=style.get("fontfamily", "sans-serif"),
                color=style.get("color", "#1e293b"),
                va="center",
            )
            cur_y -= line_h
        self.y = bot_y - 0.14

    def close(self) -> None:
        if self.fig is not None:
            self.pdf.savefig(self.fig)
            plt.close(self.fig)
            self.fig = None


def _wrap_bullets(items: list[str], width: int = 92) -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    for item in items:
        wrapped = textwrap.wrap(str(item), width=width) or [""]
        for idx, line in enumerate(wrapped):
            prefix = "• " if idx == 0 else "  "
            out.append((prefix + line, {"fontsize": 8.1, "color": "#1e293b"}))
    return out


def _resolve_local_image(rid: str, suffix: str, fallback_url: str = "") -> Path | None:
    cand = UPLOADS_DIR / f"{rid}_{suffix}.png"
    if cand.is_file():
        return cand
    if fallback_url.startswith("/logs/uploads/"):
        fb = UPLOADS_DIR / fallback_url.split("/logs/uploads/", 1)[1]
        if fb.is_file():
            return fb
    return None


def generate_diagnostic_pdf(report_data: dict[str, Any]) -> Path:
    """Render a clinical diagnostic + operation secret key + triage PDF and return its Path."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    md = report_data.get("metadata") or {}
    op = report_data.get("operation_identity") or {}
    ens = report_data.get("ensemble") or {}
    qual = report_data.get("quality") or {}
    det = report_data.get("detection") or {}
    m1 = report_data.get("m1") or {}
    triage = report_data.get("triage") or {}
    lin = report_data.get("model_lineage") or {}
    fp_vs_int8 = report_data.get("fp32_vs_int8") or []

    rid_raw = str(md.get("request_id") or op.get("operation_id") or "report")
    safe_rid = re.sub(r"[^A-Za-z0-9_-]", "", rid_raw) or "report"
    out_path = REPORTS_DIR / f"Cow_Disease_Report_{safe_rid}.pdf"

    ts_clean = str(md.get("timestamp_utc") or op.get("timestamp_utc") or "").replace("T", " ")[:19]
    ds_ver = (lin.get("models") or [{}])[0].get("dataset_version", "v1")
    subtitle = f"Request ID: {safe_rid}  |  Timestamp (UTC): {ts_clean or '—'}  |  Dataset Provenance: {ds_ver}"

    with _PDF_LOCK:
        with PdfPages(out_path) as pdf:
            cv = _PdfCanvas(pdf, subtitle=subtitle)
            try:
                # 1. Operation Secret Key & Verification Card
                secret_key = str(op.get("operation_secret_key") or "N/A")
                sig_short = str(op.get("operation_signature_ed25519") or "—")[:58] + "..."
                part_lbl = (
                    "Cow Nose / Muzzle"
                    if det.get("OnlyCowNoseDetected")
                    else "Cow Foot / Hoof"
                    if det.get("OnlyCowFootDetected")
                    else "Partial Body Part"
                    if det.get("detected_part")
                    else "Full Cow"
                )
                sec_lines: list[tuple[str, dict[str, Any]]] = [
                    (
                        f"Operation Secret Key:  {secret_key}",
                        {"fontsize": 10.2, "fontweight": "bold", "fontfamily": "monospace", "color": "#0369a1"},
                    ),
                    (
                        f"Ed25519 PubKey: {op.get('signing_pubkey_fingerprint', '—')}   |   "
                        f"Image SHA-256: {md.get('image_sha256', '—')}   |   "
                        f"Boot Trust: {'8/8 Ed25519 Verified' if report_data.get('boot_trusted') else 'Check Status'}",
                        {"fontsize": 8.0},
                    ),
                    (
                        f"Animal Tag / ID: {md.get('animal_id') or 'N/A'}   |   "
                        f"Farm / Shed: {md.get('farm_id') or 'N/A'}   |   "
                        f"Device: {md.get('camera_source') or 'web_upload'}",
                        {"fontsize": 8.0},
                    ),
                    (
                        f"Quality Check: {'PASS' if qual.get('quality_pass') else 'FAIL'} (Blur {qual.get('blur_score', '—')})   |   "
                        f"Subject Check: {part_lbl}   |   Latency: {report_data.get('total_latency_ms', '—')} ms",
                        {"fontsize": 8.0},
                    ),
                    (
                        f"Ed25519 Operation Signature: {sig_short}",
                        {"fontsize": 7.5, "fontfamily": "monospace", "color": "#475569"},
                    ),
                ]
                cv.draw_box(
                    "1. OPERATION IDENTITY & CRYPTOGRAPHIC VERIFICATION",
                    sec_lines,
                    facecolor="#f0f9ff",
                    edgecolor="#0284c7",
                    title_color="#0369a1",
                )

                # 2. Low-Probability Warning & Clinical Notices
                pred_cls = str(ens.get("predicted_class") or "")
                pred_name = CLASS_NAMES.get(pred_cls, pred_cls or "Unknown")
                conf = float(ens.get("confidence") or 0.0)
                conf_pct = conf * 100.0
                if conf < 0.75:
                    msg = (
                        f"Ensemble probability for {pred_name} is {conf_pct:.2f}%, which is BELOW the 75% clinical safety gate. "
                        "Do NOT administer disease-specific medication from this screening alone. Upload a closer, well-lit image "
                        "of the affected region (mouth/hooves, skin nodules, or udder) and consult a licensed veterinarian directly."
                    )
                    wrapped = textwrap.wrap(msg, width=94)
                    cv.draw_box(
                        f"LOW PROBABILITY WARNING ({conf_pct:.2f}% < 75% CLINICAL GATE)",
                        [(w, {"fontsize": 8.2, "color": "#7f1d1d"}) for w in wrapped],
                        facecolor="#fef2f2",
                        edgecolor="#dc2626",
                        title_color="#b91c1c",
                    )

                notices: list[str] = []
                if report_data.get("warning"):
                    notices.append(str(report_data["warning"]))
                if report_data.get("hitl_required"):
                    notices.append(
                        f"HITL Review Flagged ({', '.join(report_data.get('hitl_reasons') or [])}) — Queued in Audit Portal."
                    )
                if m1.get("verdict") and m1.get("verdict") != "PASS":
                    notices.append(
                        f"Explainability Verdict: {m1.get('verdict_label', m1.get('verdict'))} (Focus {m1.get('foreground_focus_pct', '—')}%)"
                    )
                if notices:
                    cv.draw_box(
                        "CLINICAL & PIPELINE ALERTS",
                        _wrap_bullets(notices, width=92),
                        facecolor="#fffbeb",
                        edgecolor="#d97706",
                        title_color="#b45309",
                    )

                # 3. Diagnostic Consensus + Embedded Images Row
                row_h = 1.65
                cv.ensure_space(row_h + 0.12)
                assert cv.ax is not None
                top_y = cv.y
                bot_y = top_y - row_h
                box = FancyBboxPatch(
                    (cv.MARGIN, bot_y),
                    cv.CONTENT_W,
                    row_h,
                    boxstyle="round,pad=0.015,rounding_size=0.06",
                    facecolor="#f8fafc",
                    edgecolor="#cbd5e1",
                )
                cv.ax.add_patch(box)
                cv.ax.text(
                    cv.MARGIN + 0.14,
                    top_y - 0.18,
                    "2. DIAGNOSTIC CONSENSUS & VISUAL EVIDENCE",
                    fontsize=9.5,
                    fontweight="bold",
                    color="#0f172a",
                    va="center",
                )
                cv.ax.text(
                    cv.MARGIN + 0.16,
                    top_y - 0.44,
                    "Predicted Condition (4-Model Ensemble):",
                    fontsize=8.2,
                    color="#475569",
                    va="center",
                )
                cv.ax.text(
                    cv.MARGIN + 0.16,
                    top_y - 0.72,
                    pred_name,
                    fontsize=13.5,
                    fontweight="bold",
                    color="#0f172a",
                    va="center",
                )
                cv.ax.text(
                    cv.MARGIN + 0.16,
                    top_y - 1.02,
                    f"Calibrated Probability: {conf_pct:.2f}%   |   Agreement: {ens.get('agreement', '—')} models",
                    fontsize=8.6,
                    fontweight="bold",
                    color="#b91c1c" if conf < 0.75 else "#047857",
                    va="center",
                )
                cv.ax.text(
                    cv.MARGIN + 0.16,
                    top_y - 1.28,
                    f"Grad-CAM Animal Focus: {m1.get('foreground_focus_pct', '—')}%   |   M1 Audit: {m1.get('verdict', '—')}",
                    fontsize=8.2,
                    color="#334155",
                    va="center",
                )

                orig_p = _resolve_local_image(safe_rid, "orig", str(md.get("image_url") or ""))
                cam_p = _resolve_local_image(safe_rid, "gradcam", "")
                for img_path, x_off, caption in [
                    (orig_p, 4.90, "Uploaded Image"),
                    (cam_p, 6.18, "Grad-CAM Focus"),
                ]:
                    if img_path is not None and img_path.is_file():
                        with Image.open(img_path) as im:
                            rgb = im.convert("RGB")
                            left_frac = (cv.MARGIN + x_off) / cv.PAGE_W
                            bot_frac = (bot_y + 0.26) / cv.PAGE_H
                            w_frac = 1.08 / cv.PAGE_W
                            h_frac = 1.08 / cv.PAGE_H
                            iax = cv.fig.add_axes([left_frac, bot_frac, w_frac, h_frac])
                            iax.imshow(rgb)
                            iax.axis("off")
                        cv.ax.text(
                            cv.MARGIN + x_off + 0.54,
                            bot_y + 0.14,
                            caption,
                            fontsize=7.5,
                            color="#475569",
                            ha="center",
                            va="center",
                        )

                cv.y = bot_y - 0.16

                # 4. Multi-Model Verification Table
                model_rows: list[tuple[str, dict[str, Any]]] = [
                    (
                        f"{'Architecture':<20}  {'Full Precision (FP32)':<26}  {'Edge Device (INT8)':<26}  {'Parity'}",
                        {"fontsize": 8.0, "fontweight": "bold", "fontfamily": "monospace", "color": "#0f172a"},
                    )
                ]
                if fp_vs_int8:
                    for r in fp_vs_int8:
                        fp_lbl = f"{r.get('fp32_pred', '—')} ({float(r.get('fp32_conf', 0)) * 100:.1f}%)"
                        i8_lbl = f"{r.get('int8_pred', '—')} ({float(r.get('int8_conf', 0)) * 100:.1f}%)"
                        par = "MATCH" if r.get("match") else "DIFF"
                        model_rows.append((
                            f"{str(r.get('name', '')):<20}  {fp_lbl:<26}  {i8_lbl:<26}  {par}",
                            {"fontsize": 7.9, "fontfamily": "monospace", "color": "#1e293b"},
                        ))
                else:
                    for m in report_data.get("models") or []:
                        fp_lbl = f"{m.get('predicted_class', '—')} ({float(m.get('confidence', 0)) * 100:.1f}%)"
                        model_rows.append((
                            f"{str(m.get('name', '')):<20}  {fp_lbl:<26}  {'—':<26}  FP32",
                            {"fontsize": 7.9, "fontfamily": "monospace", "color": "#1e293b"},
                        ))
                cv.draw_box(
                    "3. MULTI-MODEL VERIFICATION (FULL PRECISION VS. INT8 EDGE)",
                    model_rows,
                    facecolor="#f8fafc",
                    edgecolor="#cbd5e1",
                )

                # 5. Clinical Triage & Suggested Treatment Plan
                urg = str(triage.get("triage_urgency") or "NOT EVALUATED")
                if triage.get("low_confidence_warning"):
                    lines = _wrap_bullets(
                        [
                            str(triage.get("low_confidence_message") or ""),
                            str(triage.get("disclaimer_and_withdrawal") or ""),
                        ],
                        width=92,
                    )
                    cv.draw_box(
                        f"4. CLINICAL TRIAGE & TREATMENT PROTOCOL — {urg}",
                        lines,
                        facecolor="#fef2f2",
                        edgecolor="#dc2626",
                        title_color="#b91c1c",
                    )
                elif triage.get("needs_questionnaire"):
                    q_lines = _wrap_bullets(
                        [
                            f"Visual Trigger: {triage.get('visual_trigger', '')}",
                            f"Immediate Biosecurity: {triage.get('immediate_biosecurity', '')}",
                            "Clinical Q&A triage answers have not yet been submitted in the dialog. Complete the 3 triage questions in the Clinical Report dialog to attach the full tailored treatment protocol.",
                        ],
                        width=92,
                    )
                    cv.draw_box(
                        f"4. CLINICAL TRIAGE STATUS — {urg}",
                        q_lines,
                        facecolor="#fffbeb",
                        edgecolor="#d97706",
                        title_color="#b45309",
                    )
                elif triage:
                    ans = triage.get("answers_submitted") or {}
                    summary_lines: list[tuple[str, dict[str, Any]]] = []
                    if ans:
                        ans_txt = "  |  ".join(f"{k.upper()}={v}" for k, v in ans.items())
                        summary_lines.append((f"Submitted Clinical Answers: {ans_txt}", {"fontsize": 8.2, "fontweight": "bold", "color": "#0f172a"}))
                    bio = triage.get("immediate_biosecurity") or ""
                    if bio:
                        for w in textwrap.wrap(f"Immediate Biosecurity / Isolation: {bio}", width=92):
                            summary_lines.append((w, {"fontsize": 8.1, "color": "#0369a1"}))
                    cv.draw_box(
                        f"4. CLINICAL TRIAGE & SUGGESTED TREATMENT — {urg}",
                        summary_lines or [("Clinical evaluation complete.", {"fontsize": 8.2})],
                        facecolor="#f0f9ff" if "CRITICAL" not in urg else "#fef2f2",
                        edgecolor="#0284c7" if "CRITICAL" not in urg else "#dc2626",
                        title_color="#0f172a" if "CRITICAL" not in urg else "#b91c1c",
                    )

                    fa_items = triage.get("farmer_first_aid") or []
                    if fa_items:
                        cv.draw_box(
                            "4A. FARMER FIRST-AID & SUPPORTIVE CARE",
                            _wrap_bullets(fa_items, width=92),
                            facecolor="#f8fafc",
                            edgecolor="#cbd5e1",
                        )

                    rx_items = triage.get("veterinary_prescription_protocol") or []
                    if rx_items:
                        cv.draw_box(
                            "4B. VETERINARY PRESCRIPTION PROTOCOL (LICENSED VET REQUIRED)",
                            _wrap_bullets(rx_items, width=92),
                            facecolor="#fff7ed",
                            edgecolor="#ea580c",
                            title_color="#c2410c",
                        )

                    rat_items = triage.get("clinical_rationale") or []
                    if rat_items:
                        rat_bullets = [f"{r.get('trigger', '')} -> {r.get('protocol', '')}: {r.get('why', '')}" for r in rat_items]
                        cv.draw_box(
                            "4C. CLINICAL RATIONALE (PATHOPHYSIOLOGY & WHY)",
                            _wrap_bullets(rat_bullets, width=92),
                            facecolor="#f8fafc",
                            edgecolor="#cbd5e1",
                        )

                    disc = triage.get("disclaimer_and_withdrawal") or ""
                    if disc:
                        cv.draw_box(
                            "MANDATORY VETERINARY DISCLAIMER & WITHDRAWAL WARNING",
                            _wrap_bullets([disc], width=92),
                            facecolor="#fffbeb",
                            edgecolor="#d97706",
                            title_color="#b45309",
                        )
            finally:
                cv.close()

    return out_path
