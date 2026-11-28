import os
import re
from pathlib import Path
from typing import Any


def _parse_markdown_table(lines: list[str]) -> list[dict[str, str]]:
    """Parse a GitHub-flavored markdown table into a list of dicts."""
    if len(lines) < 3:
        return []
    headers = [h.strip() for h in lines[0].strip("|").split("|")]
    rows: list[dict[str, str]] = []
    for line in lines[2:]:
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        rows.append(dict(zip(headers, cells)))
    return rows


def _extract_section_tables(text: str, heading_prefix: str) -> list[dict[str, str]]:
    """Extract the first markdown table under a heading starting with heading_prefix."""
    lines = text.splitlines()
    in_section = False
    table_lines: list[str] = []
    for line in lines:
        if line.startswith("## "):
            if in_section:
                break
            if line.startswith(heading_prefix):
                in_section = True
            continue
        if in_section:
            if line.strip().startswith("|"):
                table_lines.append(line)
            elif table_lines:
                break
    return _parse_markdown_table(table_lines)


def parse_evaluation_report(md_path: Path, assets_dir: Path, image_files: dict[str, str]) -> dict[str, Any]:
    """Parse an evaluation_report*.md file into structured JSON for interactive rendering."""
    raw_md = md_path.read_text(encoding="utf-8")

    # Metadata extraction
    meta: dict[str, str] = {}
    for key in ["Generated", "Model Architecture", "Model", "Dataset Root", "Train Samples", "Hyperparameters", "Training Time", "Best Validation Accuracy", "Image Size"]:
        m = re.search(rf"\*\*{re.escape(key)}:\*\*\s*(.+)", raw_md)
        if m:
            meta[key] = m.group(1).strip()

    # Overall metrics
    overall_rows = _extract_section_tables(raw_md, "## 1.")
    overall_metrics: dict[str, float] = {}
    for r in overall_rows:
        metric_name = r.get("Metric", "")
        val_str = r.get("Value", "")
        try:
            overall_metrics[metric_name] = float(val_str)
        except ValueError:
            pass
    if "Accuracy" in overall_metrics and "Top-1 Accuracy" not in overall_metrics:
        overall_metrics["Top-1 Accuracy"] = overall_metrics["Accuracy"]

    # Per-class metrics
    per_class_rows = _extract_section_tables(raw_md, "## 2.")
    per_class: list[dict[str, Any]] = []
    for r in per_class_rows:
        entry: dict[str, Any] = {"class": r.get("Class", "")}
        for k, v in r.items():
            if k == "Class":
                continue
            try:
                entry[k] = int(v) if k in ("Support", "TP", "FP", "FN", "TN") else float(v)
            except ValueError:
                entry[k] = v
        per_class.append(entry)

    # Confusion matrix
    cm_rows = _extract_section_tables(raw_md, "## 3.")
    confusion_matrix: dict[str, Any] = {"labels": [], "matrix": []}
    if cm_rows:
        pred_cols = [k for k in cm_rows[0].keys() if k.startswith("Pred:")]
        labels = [c.replace("Pred:", "").strip() for c in pred_cols]
        matrix: list[list[int]] = []
        for r in cm_rows:
            row_vals = []
            for c in pred_cols:
                try:
                    row_vals.append(int(r[c]))
                except ValueError:
                    row_vals.append(0)
            matrix.append(row_vals)
        confusion_matrix = {"labels": labels, "matrix": matrix}

    # Misclassified samples
    misclassified_rows = _extract_section_tables(raw_md, "## 6.")
    misclassified: list[dict[str, str]] = []
    for r in misclassified_rows:
        img_path = r.get("Image Path", "")
        filename = os.path.basename(img_path) if img_path else ""
        misclassified.append({
            "rank": r.get("Rank", ""),
            "true": r.get("True", ""),
            "pred": r.get("Pred", ""),
            "confidence": r.get("Confidence (%)", ""),
            "filename": filename,
            "path": img_path,
        })

    # Available plots
    plots: list[dict[str, str]] = []
    for label, fname in image_files.items():
        if (assets_dir / fname).is_file():
            plots.append({"label": label, "filename": fname})

    return {
        "meta": meta,
        "overall_metrics": overall_metrics,
        "per_class": per_class,
        "confusion_matrix": confusion_matrix,
        "misclassified": misclassified,
        "plots": plots,
        "raw_markdown": raw_md,
    }
