import base64
import io
import json
import mimetypes
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

from calibration import (
    apply_temperature_scaling,
    check_image_calibration,
    load_calibration_config,
    save_calibration_config,
)
from dvc_manager import init_dvc_tracking, verify_dvc_models
from edge_m4 import (
    EDGE_DIR,
    M4_REPORT_PATH,
    _build_model_from_state,
    dequantize_state_dict_int8,
    simulate_tamper_demo,
    verify_all_signatures_at_boot,
)
from eval_parser import parse_evaluation_report
from explainability import read_m1_audit_records, run_m1_audit, save_m1_audit_record
from lineage import build_inference_lineage_stamp, build_model_lineage
from llm_detector import detect_cow_with_llm
from pdf_report import REPORTS_DIR, generate_diagnostic_pdf
from metadata_logger import (
    UPLOADS_DIR,
    extract_image_metadata,
    log_inference_event,
    read_audit_logs,
    read_hitl_decisions,
    save_hitl_decision,
)
from quality_check import check_image_quality
from triage_engine import (
    evaluate_clinical_triage,
    generate_operation_identity,
    log_triage_event,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

CLASSES = ["foot_mouth", "healthy", "lumpy_skin", "mastitis"]

DATASET_V1: dict[str, Any] = {
    "version": "v1",
    "name": "Image-based-cow-disease-detection",
    "source_url": "https://github.com/SahilSinha007/Image-based-cow-disease-detection",
    "kaggle_mirror": "ammad786/cow-disease-dataset",
    "train_samples": 850,
    "val_samples": 214,
    "total_samples": 1064,
}

MODEL_CONFIGS: list[dict[str, Any]] = [
    {
        "id": "efficientnet_v2_s",
        "name": "EfficientNetV2-S",
        "subtitle": "Compound-Scaled CNN (Best Overall Accuracy)",
        "dataset": DATASET_V1,
        "checkpoint": ROOT_DIR / "efficientnet_v2_s_results" / "efficientnet_v2_s_cow_disease_model.pth",
        "report": ROOT_DIR / "efficientnet_v2_s_results" / "efficientnet_v2_s_evaluation_report.md",
        "assets_dir": ROOT_DIR / "efficientnet_v2_s_results",
        "plots": {
            "Training Curves": "efficientnet_v2_s_training_curves.png",
            "Confusion Matrices": "efficientnet_v2_s_confusion_matrices.png",
            "ROC & PR Curves": "efficientnet_v2_s_roc_pr_curves.png",
            "Per-Class Metrics": "efficientnet_v2_s_per_class_bar_chart.png",
            "Misclassified Samples": "efficientnet_v2_s_misclassified_samples.png",
        },
        "color": "#10b981",
    },
    {
        "id": "convnext_tiny",
        "name": "ConvNeXt-Tiny",
        "subtitle": "Modernized ConvNet (Highest ROC-AUC)",
        "dataset": DATASET_V1,
        "checkpoint": ROOT_DIR / "convnext_tiny_results" / "convnext_tiny_cow_disease_model.pth",
        "report": ROOT_DIR / "convnext_tiny_results" / "convnext_tiny_evaluation_report.md",
        "assets_dir": ROOT_DIR / "convnext_tiny_results",
        "plots": {
            "Training Curves": "convnext_tiny_training_curves.png",
            "Confusion Matrices": "convnext_tiny_confusion_matrices.png",
            "ROC & PR Curves": "convnext_tiny_roc_pr_curves.png",
            "Per-Class Metrics": "convnext_tiny_per_class_bar_chart.png",
            "Misclassified Samples": "convnext_tiny_misclassified_samples.png",
        },
        "color": "#6366f1",
    },
    {
        "id": "densenet121",
        "name": "DenseNet-121",
        "subtitle": "Densely Connected Convolutional Network",
        "dataset": DATASET_V1,
        "checkpoint": ROOT_DIR / "DenseNet121" / "DenseNet121" / "densenet121_cow_disease_model.pth",
        "report": ROOT_DIR / "DenseNet121" / "DenseNet121" / "densenet121_evaluation_report.md",
        "assets_dir": ROOT_DIR / "DenseNet121" / "DenseNet121",
        "plots": {
            "Training Curves": "densenet121_training_curves.png",
            "Confusion Matrices": "densenet121_confusion_matrices.png",
            "ROC & PR Curves": "densenet121_roc_pr_curves.png",
            "Per-Class Metrics": "densenet121_per_class_bar_chart.png",
            "Misclassified Samples": "densenet121_misclassified_samples.png",
        },
        "color": "#f59e0b",
    },
    {
        "id": "resnet18",
        "name": "ResNet-18",
        "subtitle": "Residual Network (Lightweight Baseline)",
        "dataset": DATASET_V1,
        "checkpoint": ROOT_DIR / "Resnet-18" / "v1" / "cow_disease_model(Resnet-18).pth",
        "report": ROOT_DIR / "Resnet-18" / "v1" / "evaluation_reportResnet(18).md",
        "assets_dir": ROOT_DIR / "Resnet-18" / "v1",
        "plots": {
            "Training Curves": "training_curves.png",
            "ROC & PR Curves": "roc_pr_curves.png",
            "Per-Class Metrics": "per_class_bar_chart.png",
            "Misclassified Samples": "misclassified_samples.png",
        },
        "color": "#ec4899",
    },
]

TRANSFORM = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def build_and_load_model(model_id: str, ckpt_path: Path, num_classes: int = 4) -> tuple[nn.Module, list[str]]:
    """Instantiate architecture, attach matching classifier head, and load weights."""
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    classes = ckpt.get("classes", CLASSES)
    n_cls = len(classes)

    if model_id == "resnet18":
        model = models.resnet18(weights=None)
        model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, n_cls))
    elif model_id == "densenet121":
        model = models.densenet121(weights=None)
        model.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier.in_features, n_cls))
    elif model_id == "convnext_tiny":
        model = models.convnext_tiny(weights=None)
        model.classifier[2] = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier[2].in_features, n_cls))
    elif model_id == "efficientnet_v2_s":
        model = models.efficientnet_v2_s(weights=None)
        model.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier[1].in_features, n_cls))
    else:
        raise ValueError(f"Unknown model_id: {model_id}")

    model.load_state_dict(ckpt["model_state"], strict=True)
    model.eval()
    return model, classes


print("Initializing DVC model tracking & calibration config...")
init_dvc_tracking(MODEL_CONFIGS)
CALIBRATION_TEMPS: dict[str, float] = load_calibration_config()

print("Loading all 4 cow disease classification models...")
LOADED_MODELS: dict[str, dict[str, Any]] = {}
EVAL_CACHE: list[dict[str, Any]] = []

for cfg in MODEL_CONFIGS:
    mid = cfg["id"]
    model, classes = build_and_load_model(mid, cfg["checkpoint"])
    LOADED_MODELS[mid] = {
        "model": model,
        "classes": classes,
        "name": cfg["name"],
        "color": cfg["color"],
    }
    eval_data = parse_evaluation_report(cfg["report"], cfg["assets_dir"], cfg["plots"])
    EVAL_CACHE.append({
        "id": mid,
        "name": cfg["name"],
        "subtitle": cfg["subtitle"],
        "color": cfg["color"],
        "classes": classes,
        "dataset": cfg["dataset"],
        **eval_data,
    })
    print(f"  [OK] {cfg['name']} loaded ({cfg['checkpoint'].name})")

BOOT_SIGNATURE_STATUS: dict[str, Any] = verify_all_signatures_at_boot(MODEL_CONFIGS)
print(
    f"[BOOT VERIFY] Trusted weights: {BOOT_SIGNATURE_STATUS['trusted_count']}/"
    f"{BOOT_SIGNATURE_STATUS['total_count']} (all_trusted={BOOT_SIGNATURE_STATUS['all_trusted']})"
)

LOADED_INT8_MODELS: dict[str, dict[str, Any]] = {}
for cfg in MODEL_CONFIGS:
    mid = cfg["id"]
    edge_path = EDGE_DIR / f"{mid}_int8.pt"
    if edge_path.is_file():
        edge_ckpt = torch.load(edge_path, map_location="cpu", weights_only=False)
        deq_sd = dequantize_state_dict_int8(edge_ckpt["model_state_int8"])
        edge_cls = edge_ckpt.get("classes", CLASSES)
        edge_model = _build_model_from_state(mid, deq_sd, len(edge_cls))
        LOADED_INT8_MODELS[mid] = {
            "model": edge_model,
            "classes": edge_cls,
            "name": cfg["name"],
            "color": cfg["color"],
        }
        print(f"  [OK] {cfg['name']} INT8 edge loaded ({edge_path.name})")

MODEL_LINEAGE: dict[str, Any] = build_model_lineage(
    MODEL_CONFIGS,
    EVAL_CACHE,
    verify_dvc_models(MODEL_CONFIGS),
    BOOT_SIGNATURE_STATUS,
    CALIBRATION_TEMPS,
)
print(f"[LINEAGE] Built provenance chain for {len(MODEL_LINEAGE['models'])} models")


def _run_model_suite(
    model_map: dict[str, dict[str, Any]],
    tensor: torch.Tensor,
) -> tuple[list[dict[str, Any]], dict[str, Any], int]:
    """Run all 4 models in model_map under torch.no_grad() and compute ensemble."""
    results: list[dict[str, Any]] = []
    ensemble_probs = {c: 0.0 for c in CLASSES}
    with torch.no_grad():
        for cfg in MODEL_CONFIGS:
            mid = cfg["id"]
            entry = model_map[mid]
            classes = entry["classes"]
            temp = CALIBRATION_TEMPS.get(mid, 1.0)
            t0 = time.perf_counter()
            logits = entry["model"](tensor)
            raw_probs, cal_probs, entropy = apply_temperature_scaling(logits, temp)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

            prob_map = {cls: round(float(p), 6) for cls, p in zip(classes, cal_probs)}
            raw_prob_map = {cls: round(float(p), 6) for cls, p in zip(classes, raw_probs)}
            for cls, p in prob_map.items():
                ensemble_probs[cls] = ensemble_probs.get(cls, 0.0) + p

            top_idx = max(range(len(cal_probs)), key=lambda i: cal_probs[i])
            results.append({
                "id": mid,
                "name": entry["name"],
                "color": entry["color"],
                "predicted_class": classes[top_idx],
                "confidence": round(float(cal_probs[top_idx]), 6),
                "temperature": temp,
                "entropy": entropy,
                "inference_ms": elapsed_ms,
                "probabilities": prob_map,
                "raw_probabilities": raw_prob_map,
            })

    n_models = len(MODEL_CONFIGS)
    ensemble_avg = {cls: round(val / n_models, 6) for cls, val in ensemble_probs.items()}
    ens_top = max(ensemble_avg.items(), key=lambda kv: kv[1])
    agreement = sum(1 for r in results if r["predicted_class"] == ens_top[0])
    ensemble_obj = {
        "predicted_class": ens_top[0],
        "confidence": ens_top[1],
        "agreement": f"{agreement}/{n_models}",
        "probabilities": ensemble_avg,
    }
    return results, ensemble_obj, agreement


def predict_all_models(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    user_meta: dict[str, Any] | None = None,
    simulate_tamper: bool = False,
    tamper_model_id: str = "resnet18",
    tamper_precision: str = "int8",
) -> tuple[int, dict[str, Any]]:
    """Stage 0: Boot/Tamper Guard -> Stage 1: D1 quality -> Stage 2: LLM -> Stage 3: FP32 + INT8."""
    t_start = time.perf_counter()
    metadata = extract_image_metadata(image_bytes, mime_type=mime_type, user_meta=user_meta)
    lineage_stamp = build_inference_lineage_stamp(MODEL_LINEAGE, CALIBRATION_TEMPS)

    if simulate_tamper:
        safe_mid = tamper_model_id if tamper_model_id in LOADED_MODELS else "resnet18"
        safe_prec = tamper_precision if tamper_precision in ("int8", "fp32") else "int8"
        tamper_info = simulate_tamper_demo(safe_mid, safe_prec)
        total_ms = round((time.perf_counter() - t_start) * 1000, 1)
        log_inference_event({
            "request_id": metadata["request_id"],
            "timestamp_utc": metadata["timestamp_utc"],
            "status": "BLOCKED_TAMPERED_MODEL",
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "tamper_demo": tamper_info,
            "quality": None,
            "detection": None,
            "ensemble": None,
            "total_latency_ms": total_ms,
        })
        return 403, {
            "error": (
                f"SECURITY BLOCK: Tampered weights detected in {tamper_info.get('filename', safe_mid)} "
                f"({safe_prec.upper()}) — SHA-256 or byte-size mismatch (weights modified). Inference aborted."
            ),
            "security_block": True,
            "tamper_demo": tamper_info,
            "metadata": metadata,
            "model_lineage": lineage_stamp,
        }

    if not BOOT_SIGNATURE_STATUS.get("all_trusted"):
        total_ms = round((time.perf_counter() - t_start) * 1000, 1)
        log_inference_event({
            "request_id": metadata["request_id"],
            "timestamp_utc": metadata["timestamp_utc"],
            "status": "BLOCKED_UNTRUSTED_BOOT",
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "quality": None,
            "detection": None,
            "ensemble": None,
            "total_latency_ms": total_ms,
        })
        return 403, {
            "error": "SECURITY BLOCK: Boot signature verification failed — untrusted weights cannot execute.",
            "security_block": True,
            "boot_verification": BOOT_SIGNATURE_STATUS,
            "metadata": metadata,
            "model_lineage": lineage_stamp,
        }

    quality = check_image_quality(image_bytes)
    img_cal = check_image_calibration(image_bytes)

    if not quality["quality_pass"]:
        total_ms = round((time.perf_counter() - t_start) * 1000, 1)
        log_inference_event({
            "request_id": metadata["request_id"],
            "timestamp_utc": metadata["timestamp_utc"],
            "status": "REJECTED_QUALITY",
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "quality": quality,
            "image_calibration": img_cal,
            "detection": None,
            "ensemble": None,
            "total_latency_ms": total_ms,
        })
        return 400, {
            "error": f"error: Image quality check failed ({quality['rejection_reason']}).",
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "quality": quality,
            "image_calibration": img_cal,
        }

    detection = detect_cow_with_llm(image_bytes, mime_type=mime_type)

    if not detection["has_cow"]:
        reason = detection.get("reason", "").strip()
        msg = "error: No cow detected in the image."
        if reason:
            msg = f"{msg} ({reason})"
        total_ms = round((time.perf_counter() - t_start) * 1000, 1)
        log_inference_event({
            "request_id": metadata["request_id"],
            "timestamp_utc": metadata["timestamp_utc"],
            "status": "REJECTED_NO_COW",
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "quality": quality,
            "image_calibration": img_cal,
            "detection": detection,
            "ensemble": None,
            "total_latency_ms": total_ms,
        })
        return 400, {
            "error": msg,
            "metadata": metadata,
            "model_lineage": lineage_stamp,
            "quality": quality,
            "image_calibration": img_cal,
            "detection": detection,
        }

    warnings: list[str] = []
    if detection.get("llm_skipped"):
        warnings.append(
            "Vision LLM pre-check skipped (offline/no API key); running local D1 quality gate + 4-CNN ensemble."
        )
    if not img_cal["calibrated"]:
        warnings.append(f"Image calibration notice: {img_cal['status']}.")
    if detection["OnlyCowNoseDetected"]:
        warnings.append("Partial view detected: Only cow nose/muzzle is visible.")
    elif detection["OnlyCowFootDetected"]:
        warnings.append("Partial view detected: Only cow foot/hoof is visible.")
    elif detection["detected_part"]:
        warnings.append("Partial view detected: Only a cow body part is visible (not full body).")

    if detection.get("has_person"):
        warnings.append(
            "Warning: A person was detected alongside the cow. Human presence may affect classification accuracy."
        )

    warning = " ".join(warnings) if warnings else None

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    tensor = TRANSFORM(img).unsqueeze(0)

    n_models = len(MODEL_CONFIGS)
    results, ensemble_obj, agreement = _run_model_suite(LOADED_MODELS, tensor)
    ens_top = (ensemble_obj["predicted_class"], ensemble_obj["confidence"])

    int8_results, int8_ensemble, _ = (
        _run_model_suite(LOADED_INT8_MODELS, tensor)
        if len(LOADED_INT8_MODELS) == n_models
        else ([], None, 0)
    )
    fp32_vs_int8: list[dict[str, Any]] = []
    for r_fp32, r_int8 in zip(results, int8_results):
        max_pdiff = round(
            max(abs(r_fp32["probabilities"][c] - r_int8["probabilities"][c]) for c in CLASSES),
            6,
        )
        fp32_vs_int8.append({
            "id": r_fp32["id"],
            "name": r_fp32["name"],
            "fp32_pred": r_fp32["predicted_class"],
            "fp32_conf": r_fp32["confidence"],
            "fp32_ms": r_fp32["inference_ms"],
            "int8_pred": r_int8["predicted_class"],
            "int8_conf": r_int8["confidence"],
            "int8_ms": r_int8["inference_ms"],
            "match": r_fp32["predicted_class"] == r_int8["predicted_class"],
            "max_prob_diff": max_pdiff,
        })

    total_ms = round((time.perf_counter() - t_start) * 1000, 1)

    # Auto-run M1 Explainability & Background-Masking Shortcut Audit on lead model
    lead_id = "efficientnet_v2_s"
    lead_entry = LOADED_MODELS[lead_id]
    m1_result = run_m1_audit(
        model_id=lead_id,
        model=lead_entry["model"],
        classes=lead_entry["classes"],
        transform=TRANSFORM,
        temperature=CALIBRATION_TEMPS.get(lead_id, 1.0),
        image_bytes=image_bytes,
    )
    m1_result["model_name"] = lead_entry["name"]
    dvc_lead = next((d for d in verify_dvc_models(MODEL_CONFIGS) if d["id"] == lead_id), {})
    m1_result["model_version_md5"] = dvc_lead.get("md5", "")

    # Persist ALL 4 M1 test images so vets & AI engineers can inspect them later
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    rid = metadata["request_id"]
    saved_urls: dict[str, str] = {}
    for key, suffix in [
        ("original", "orig"),
        ("gradcam", "gradcam"),
        ("animal_only", "animal_only"),
        ("background_only", "bg_only"),
    ]:
        fname = f"{rid}_{suffix}.png"
        b64_str = m1_result["images"][key]
        (UPLOADS_DIR / fname).write_bytes(base64.b64decode(b64_str.split(",", 1)[1]))
        saved_urls[f"{suffix}_url"] = f"/logs/uploads/{fname}"

    hitl_reasons: list[str] = []
    if ens_top[1] < 0.75:
        hitl_reasons.append(f"low_confidence ({ens_top[1]*100:.1f}% < 75%)")
    if agreement < 3:
        hitl_reasons.append(f"model_disagreement ({agreement}/{n_models})")
    if warning:
        hitl_reasons.append("image_or_part_warning")
    if m1_result["verdict"] == "BLOCK_SHORTCUT":
        hitl_reasons.append("m1_background_shortcut")
    hitl_required = len(hitl_reasons) > 0

    operation_identity = generate_operation_identity(
        request_id=metadata["request_id"],
        timestamp_utc=metadata["timestamp_utc"],
        image_sha256=metadata["image_sha256"],
        predicted_class=ens_top[0],
        confidence=ens_top[1],
    )
    triage_initial = evaluate_clinical_triage(ens_top[0], ens_top[1], answers=None)

    m1_summary = {
        "model_id": lead_id,
        "model_name": lead_entry["name"],
        "model_version_md5": m1_result["model_version_md5"],
        "verdict": m1_result["verdict"],
        "verdict_label": m1_result["verdict_label"],
        "recommended_action": m1_result["recommended_action"],
        "foreground_focus_pct": m1_result["foreground_focus_pct"],
        "orig_url": saved_urls["orig_url"],
        "gradcam_url": saved_urls["gradcam_url"],
        "animal_only_url": saved_urls["animal_only_url"],
        "bg_only_url": saved_urls["bg_only_url"],
        "orig_pred": m1_result["original"]["predicted_class"],
        "orig_conf": m1_result["original"]["confidence"],
        "animal_only_pred": m1_result["animal_only"]["predicted_class"],
        "animal_only_conf": m1_result["animal_only"]["confidence"],
        "bg_only_pred": m1_result["background_only"]["predicted_class"],
        "bg_only_conf": m1_result["background_only"]["confidence"],
    }

    log_inference_event({
        "request_id": metadata["request_id"],
        "timestamp_utc": metadata["timestamp_utc"],
        "status": "PASSED",
        "operation_identity": operation_identity,
        "triage": triage_initial,
        "metadata": metadata,
        "model_lineage": lineage_stamp,
        "boot_trusted": True,
        "quality": quality,
        "image_calibration": img_cal,
        "detection": detection,
        "warning": warning,
        "hitl_required": hitl_required,
        "hitl_reasons": hitl_reasons,
        "m1_summary": m1_summary,
        "models_summary": [
            {"name": r["name"], "predicted_class": r["predicted_class"], "confidence": r["confidence"]}
            for r in results
        ],
        "fp32_vs_int8": fp32_vs_int8,
        "ensemble": ensemble_obj,
        "int8_ensemble": int8_ensemble,
        "total_latency_ms": total_ms,
    })

    return 200, {
        "classes": CLASSES,
        "operation_identity": operation_identity,
        "triage": triage_initial,
        "metadata": metadata,
        "model_lineage": lineage_stamp,
        "boot_trusted": True,
        "quality": quality,
        "image_calibration": img_cal,
        "detection": detection,
        "warning": warning,
        "hitl_required": hitl_required,
        "hitl_reasons": hitl_reasons,
        "m1": {**m1_result, **saved_urls},
        "models": results,
        "int8_models": int8_results,
        "fp32_vs_int8": fp32_vs_int8,
        "ensemble": ensemble_obj,
        "int8_ensemble": int8_ensemble,
        "total_latency_ms": total_ms,
    }


class AppHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving the Cow Disease AI web app and API."""

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        if not file_path.is_file():
            self.send_error(404, "File not found")
            return
        mime, _ = mimetypes.guess_type(str(file_path))
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/" or path == "/index.html":
            self._send_file(STATIC_DIR / "index.html")
        elif path.startswith("/static/"):
            rel = path[len("/static/"):]
            target = (STATIC_DIR / rel).resolve()
            if STATIC_DIR.resolve() not in target.parents and target != STATIC_DIR.resolve():
                self.send_error(403)
                return
            self._send_file(target)
        elif path == "/api/models":
            cal_report_path = APP_DIR / "calibration_report.json"
            cal_report = None
            if cal_report_path.is_file():
                try:
                    cal_report = json.loads(cal_report_path.read_text(encoding="utf-8"))
                except Exception:
                    cal_report = None
            self._send_json(200, {"classes": CLASSES, "models": EVAL_CACHE, "calibration_report": cal_report})
        elif path == "/api/m1/status":
            records = read_m1_audit_records(limit=100)
            total = len(records)
            sensible = sum(1 for r in records if r.get("vet_rating") == "CLINICALLY_SENSIBLE")
            shortcut_flags = sum(
                1 for r in records
                if r.get("vet_rating") == "SHORTCUT_DETECTED" or r.get("shortcut_verdict") == "BLOCK_SHORTCUT"
            )
            masking_pass = sum(1 for r in records if r.get("shortcut_verdict") == "PASS")
            alignment_pct = round((sensible / total) * 100.0, 1) if total else None
            dvc_models = verify_dvc_models(MODEL_CONFIGS)
            recent_uploads = [
                {
                    "request_id": r.get("request_id"),
                    "timestamp_utc": r.get("timestamp_utc"),
                    "animal_id": (r.get("metadata") or {}).get("animal_id", ""),
                    "farm_id": (r.get("metadata") or {}).get("farm_id", ""),
                    "filename": (r.get("metadata") or {}).get("filename", ""),
                    "image_url": (r.get("metadata") or {}).get("image_url"),
                    "predicted_class": (r.get("ensemble") or {}).get("predicted_class", ""),
                    "m1_verdict": (r.get("m1_summary") or {}).get("verdict", ""),
                    "m1_summary": r.get("m1_summary"),
                }
                for r in read_audit_logs(limit=50)
                if r.get("status") == "PASSED" and (r.get("metadata") or {}).get("image_url")
            ]
            self._send_json(200, {
                "summary": {
                    "total_reviewed": total,
                    "clinically_sensible": sensible,
                    "vet_alignment_pct": alignment_pct,
                    "target_met": (alignment_pct is not None and alignment_pct >= 90.0),
                    "masking_pass_count": masking_pass,
                    "shortcut_flags": shortcut_flags,
                },
                "dvc_models": dvc_models,
                "recent_uploads": recent_uploads,
                "records": records,
            })
        elif path == "/api/admin/status":
            logs = read_audit_logs(limit=100)
            hitl_map = read_hitl_decisions()
            for r in logs:
                rid = r.get("request_id", "")
                r["hitl_decision"] = hitl_map.get(rid)
            total = len(logs)
            passed = sum(1 for r in logs if r.get("status") == "PASSED")
            rej_quality = sum(1 for r in logs if r.get("status") == "REJECTED_QUALITY")
            rej_cow = sum(1 for r in logs if r.get("status") == "REJECTED_NO_COW")
            blocked_tamper = sum(1 for r in logs if (r.get("status") or "").startswith("BLOCKED_"))
            warnings_count = sum(1 for r in logs if r.get("warning"))
            pending_review = sum(
                1 for r in logs
                if r.get("status") == "PASSED" and r.get("hitl_required") and not r.get("hitl_decision")
            )
            reviewed_count = sum(1 for r in logs if r.get("hitl_decision"))
            avg_latency = (
                round(sum(r.get("total_latency_ms", 0) for r in logs) / total, 1)
                if total
                else 0.0
            )
            dvc_models = verify_dvc_models(MODEL_CONFIGS)
            registry = []
            for ev in EVAL_CACHE:
                mid = ev["id"]
                dvc_info = next((d for d in dvc_models if d["id"] == mid), {})
                fp32_art = next((a for a in BOOT_SIGNATURE_STATUS["artifacts"] if a["model_id"] == mid and a["precision"] == "fp32"), {})
                int8_art = next((a for a in BOOT_SIGNATURE_STATUS["artifacts"] if a["model_id"] == mid and a["precision"] == "int8"), {})
                registry.append({
                    "id": mid,
                    "name": ev["name"],
                    "color": ev["color"],
                    "dataset": ev.get("dataset"),
                    "top1_accuracy": ev["overall_metrics"].get("Top-1 Accuracy"),
                    "log_loss": ev["overall_metrics"].get("Log Loss"),
                    "macro_roc_auc": ev["overall_metrics"].get("Macro ROC-AUC (OvR)"),
                    "temperature": CALIBRATION_TEMPS.get(mid, 1.0),
                    "dvc_tracked": dvc_info.get("tracked", False),
                    "dvc_verified": dvc_info.get("verified", False),
                    "fp32_signed_verified": bool(fp32_art.get("trusted")),
                    "int8_signed_verified": bool(int8_art.get("trusted")),
                    "size_mb": dvc_info.get("size_mb", 0),
                    "md5": dvc_info.get("md5", ""),
                    "dvc_file": dvc_info.get("dvc_file"),
                })
            self._send_json(200, {
                "summary": {
                    "total_requests": total,
                    "passed": passed,
                    "rejected_quality": rej_quality,
                    "rejected_no_cow": rej_cow,
                    "blocked_tamper": blocked_tamper,
                    "warnings_count": warnings_count,
                    "pending_review": pending_review,
                    "reviewed_count": reviewed_count,
                    "avg_latency_ms": avg_latency,
                    "active_models": len(LOADED_MODELS),
                    "dvc_verified_count": sum(1 for d in dvc_models if d["verified"]),
                    "boot_signed_trusted": BOOT_SIGNATURE_STATUS["trusted_count"],
                    "boot_signed_total": BOOT_SIGNATURE_STATUS["total_count"],
                },
                "calibration": CALIBRATION_TEMPS,
                "registry": registry,
                "lineage": build_model_lineage(MODEL_CONFIGS, EVAL_CACHE, dvc_models, BOOT_SIGNATURE_STATUS, CALIBRATION_TEMPS),
                "logs": logs,
            })
        elif path == "/api/lineage":
            lineage = build_model_lineage(
                MODEL_CONFIGS, EVAL_CACHE, verify_dvc_models(MODEL_CONFIGS), BOOT_SIGNATURE_STATUS, CALIBRATION_TEMPS
            )
            self._send_json(200, lineage)
        elif path == "/api/m4/status":
            m4_report = None
            if M4_REPORT_PATH.is_file():
                try:
                    m4_report = json.loads(M4_REPORT_PATH.read_text(encoding="utf-8"))
                except Exception:
                    m4_report = None
            self._send_json(200, {"boot_verification": BOOT_SIGNATURE_STATUS, "report": m4_report})
        elif path.startswith("/api/report/"):
            fname = path[len("/api/report/"):]
            reports_root = REPORTS_DIR.resolve()
            target = (reports_root / fname).resolve()
            if reports_root not in target.parents:
                self.send_error(403)
                return
            if not target.is_file():
                self.send_error(404)
                return
            raw_pdf = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'inline; filename="{target.name}"')
            self.send_header("Content-Length", str(len(raw_pdf)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw_pdf)
        elif path.startswith("/logs/uploads/"):
            fname = path[len("/logs/uploads/"):]
            uploads_root = UPLOADS_DIR.resolve()
            target = (uploads_root / fname).resolve()
            if uploads_root not in target.parents:
                self.send_error(403)
                return
            self._send_file(target)
        elif path.startswith("/eval-assets/"):
            parts = path[len("/eval-assets/"):].split("/", 1)
            if len(parts) != 2:
                self.send_error(404)
                return
            mid, fname = parts
            cfg = next((c for c in MODEL_CONFIGS if c["id"] == mid), None)
            if not cfg:
                self.send_error(404)
                return
            assets_dir = cfg["assets_dir"].resolve()
            target = (assets_dir / fname).resolve()
            if assets_dir not in target.parents:
                self.send_error(403)
                return
            self._send_file(target)
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/m4/verify":
            global BOOT_SIGNATURE_STATUS
            BOOT_SIGNATURE_STATUS = verify_all_signatures_at_boot(MODEL_CONFIGS)
            self._send_json(200, {"status": "ok", "boot_verification": BOOT_SIGNATURE_STATUS})
            return
        if path == "/api/m4/tamper-demo":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                data = json.loads(raw.decode("utf-8"))
                res = simulate_tamper_demo(
                    model_id=data.get("model_id", "resnet18"),
                    precision=data.get("precision", "int8"),
                )
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/admin/calibration":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                temps = data.get("temperatures", {})
                for mid in MODEL_CONFIGS:
                    k = mid["id"]
                    if k in temps:
                        CALIBRATION_TEMPS[k] = float(temps[k])
                saved = save_calibration_config(CALIBRATION_TEMPS)
                CALIBRATION_TEMPS.update(saved)
                self._send_json(200, {"status": "ok", "calibration": CALIBRATION_TEMPS})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/m1/analyze":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                model_id = data.get("model_id", "efficientnet_v2_s")
                if model_id not in LOADED_MODELS:
                    self._send_json(400, {"error": f"Unknown model_id: {model_id}"})
                    return
                img_b64 = data.get("image", "")
                req_id = data.get("request_id", "")
                if img_b64:
                    if "," in img_b64:
                        img_b64 = img_b64.split(",", 1)[1]
                    image_bytes = base64.b64decode(img_b64)
                elif req_id:
                    matches = [
                        p for p in UPLOADS_DIR.glob(f"{req_id}.*")
                        if not any(s in p.name for s in ("_gradcam", "_orig", "_animal_only", "_bg_only"))
                    ]
                    if not matches:
                        self._send_json(404, {"error": f"Saved upload not found for request_id={req_id}"})
                        return
                    image_bytes = matches[0].read_bytes()
                else:
                    self._send_json(400, {"error": "Provide either image or request_id"})
                    return
                entry = LOADED_MODELS[model_id]
                temp = CALIBRATION_TEMPS.get(model_id, 1.0)
                result = run_m1_audit(
                    model_id=model_id,
                    model=entry["model"],
                    classes=entry["classes"],
                    transform=TRANSFORM,
                    temperature=temp,
                    image_bytes=image_bytes,
                )
                dvc_info = next((d for d in verify_dvc_models(MODEL_CONFIGS) if d["id"] == model_id), {})
                result["model_name"] = entry["name"]
                result["model_version_md5"] = dvc_info.get("md5", "")
                self._send_json(200, result)
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/m1/review":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                saved = save_m1_audit_record(data)
                self._send_json(200, {"status": "ok", "record": saved})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/admin/review":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                if not data.get("request_id"):
                    self._send_json(400, {"error": "request_id is required"})
                    return
                saved = save_hitl_decision(data)
                self._send_json(200, {"status": "ok", "review": saved})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/report/pdf":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                pdf_path = generate_diagnostic_pdf(data)
                self._send_json(200, {
                    "status": "ok",
                    "filename": pdf_path.name,
                    "pdf_url": f"/api/report/{pdf_path.name}",
                })
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path == "/api/triage":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                data = json.loads(raw.decode("utf-8"))
                predicted_class = str(data.get("predicted_class", "")).strip()
                confidence = float(data.get("confidence", 0.0))
                if predicted_class not in CLASSES:
                    self._send_json(400, {"error": f"Invalid predicted_class: {predicted_class}"})
                    return
                answers = data.get("answers") if isinstance(data.get("answers"), dict) else {}
                triage_result = evaluate_clinical_triage(predicted_class, confidence, answers=answers)
                log_triage_event({
                    "request_id": str(data.get("request_id", "")),
                    "operation_secret_key": str(data.get("operation_secret_key", "")),
                    "animal_id": str(data.get("animal_id", "")),
                    "farm_id": str(data.get("farm_id", "")),
                    "predicted_class": predicted_class,
                    "confidence": confidence,
                    "answers": answers,
                    "triage_urgency": triage_result.get("triage_urgency"),
                    "confidence_gate_passed": triage_result.get("confidence_gate_passed"),
                })
                self._send_json(200, {"status": "ok", "triage": triage_result})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return
        if path != "/api/predict":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            img_b64 = data.get("image", "")
            mime_type = "image/jpeg"
            if "," in img_b64:
                header, img_b64 = img_b64.split(",", 1)
                if "image/png" in header:
                    mime_type = "image/png"
                elif "image/webp" in header:
                    mime_type = "image/webp"
            image_bytes = base64.b64decode(img_b64)
            user_meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
            simulate_tamper = bool(data.get("simulate_tamper", False))
            tamper_model_id = str(data.get("tamper_model_id", "resnet18"))
            tamper_precision = str(data.get("tamper_precision", "int8"))
            status_code, payload = predict_all_models(
                image_bytes,
                mime_type=mime_type,
                user_meta=user_meta,
                simulate_tamper=simulate_tamper,
                tamper_model_id=tamper_model_id,
                tamper_precision=tamper_precision,
            )
            self._send_json(status_code, payload)
        except Exception as exc:
            self._send_json(400, {"error": str(exc)})


def main() -> None:
    port = 8501
    ThreadingHTTPServer.allow_reuse_address = False
    server = ThreadingHTTPServer(("127.0.0.1", port), AppHandler)
    print(f"Cow Disease AI App running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
