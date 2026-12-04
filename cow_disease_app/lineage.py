import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
LINEAGE_PATH = APP_DIR / "model_lineage.json"
CAL_REPORT_PATH = APP_DIR / "calibration_report.json"
M4_REPORT_PATH = APP_DIR / "edge_models" / "m4_report.json"


def _load_json_if_exists(path: Path) -> dict[str, Any]:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def build_model_lineage(
    model_configs: list[dict[str, Any]],
    eval_cache: list[dict[str, Any]],
    dvc_models: list[dict[str, Any]],
    boot_status: dict[str, Any],
    calibration_temps: dict[str, float],
) -> dict[str, Any]:
    """Assemble full Dataset -> Training -> FP32 -> Calibration -> INT8 -> Signature lineage."""
    cal_report = _load_json_if_exists(CAL_REPORT_PATH)
    m4_report = _load_json_if_exists(M4_REPORT_PATH)
    cal_by_id = {m.get("model"): m for m in cal_report.get("models", [])}
    m4_by_id = {m.get("model_id"): m for m in m4_report.get("models", [])}
    artifacts = boot_status.get("artifacts", [])

    models_lineage: list[dict[str, Any]] = []
    for cfg in model_configs:
        mid = cfg["id"]
        ev = next((e for e in eval_cache if e["id"] == mid), {})
        dvc = next((d for d in dvc_models if d["id"] == mid), {})
        cal = cal_by_id.get(mid, {})
        m4 = m4_by_id.get(mid, {})
        fp32_sig = next((a for a in artifacts if a.get("model_id") == mid and a.get("precision") == "fp32"), {})
        int8_sig = next((a for a in artifacts if a.get("model_id") == mid and a.get("precision") == "int8"), {})

        meta = ev.get("meta", {})
        om = ev.get("overall_metrics", {})
        fp32_sha = fp32_sig.get("sha256") or ""

        ds_cfg = cfg.get("dataset", {})
        models_lineage.append({
            "model_id": mid,
            "name": cfg["name"],
            "subtitle": cfg.get("subtitle", ""),
            "dataset": {
                "version": ds_cfg.get("version", "v1"),
                "name": ds_cfg.get("name", "Image-based-cow-disease-detection"),
                "source_url": ds_cfg.get("source_url", "https://github.com/SahilSinha007/Image-based-cow-disease-detection"),
                "kaggle_mirror": ds_cfg.get("kaggle_mirror", "ammad786/cow-disease-dataset"),
                "train_samples": ds_cfg.get("train_samples", 850),
                "val_samples": ds_cfg.get("val_samples", 214),
                "total_samples": ds_cfg.get("total_samples", 1064),
                "classes": ev.get("classes", ["foot_mouth", "healthy", "lumpy_skin", "mastitis"]),
                "local_val_dir": r"D:\Professor\Thesis\Model(Done Intially)\dataset\val",
            },
            "training": {
                "generated": meta.get("Generated", ""),
                "architecture": meta.get("Model Architecture") or meta.get("Model") or cfg["name"],
                "hyperparameters": meta.get("Hyperparameters") or f"Image Size={meta.get('Image Size', '224x224')}",
                "training_time": meta.get("Training Time", ""),
                "top1_accuracy": om.get("Top-1 Accuracy"),
                "log_loss": om.get("Log Loss"),
                "report_path": str(cfg["report"].relative_to(ROOT_DIR)),
            },
            "fp32_artifact": {
                "path": dvc.get("checkpoint_path"),
                "size_mb": dvc.get("size_mb", 0),
                "dvc_file": dvc.get("dvc_file"),
                "dvc_md5": dvc.get("md5"),
                "dvc_verified": bool(dvc.get("verified")),
                "sha256": fp32_sha,
                "signed_trusted": bool(fp32_sig.get("trusted")),
                "signed_at_utc": fp32_sig.get("signed_at_utc"),
            },
            "calibration": {
                "active_temperature": calibration_temps.get(mid, 1.0),
                "fitted_temperature": cal.get("applied_T"),
                "nll_before": cal.get("nll_before"),
                "nll_after": cal.get("nll_after"),
                "ece_before": cal.get("ece_before"),
                "ece_after": cal.get("ece_after"),
                "top2_acc": cal.get("top2_acc"),
                "top3_acc": cal.get("top3_acc"),
            },
            "int8_edge_artifact": {
                "parent_fp32_sha256": fp32_sha,
                "path": f"cow_disease_app/edge_models/{mid}_int8.pt",
                "quant_scheme": m4.get("quant_scheme", "per_channel_symmetric_int8"),
                "size_mb": m4.get("int8_mb", int8_sig.get("size_mb")),
                "size_reduction_pct": m4.get("size_reduction_pct"),
                "int8_acc": m4.get("int8_acc"),
                "acc_delta": m4.get("acc_delta"),
                "agreement_pct": m4.get("prediction_agreement_pct"),
                "sha256": int8_sig.get("sha256"),
                "signed_trusted": bool(int8_sig.get("trusted")),
                "signed_at_utc": int8_sig.get("signed_at_utc"),
                "gate_verdict": m4.get("verdict"),
            },
        })

    lineage = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pub_key_fingerprint": boot_status.get("pub_key_fingerprint"),
        "boot_all_trusted": bool(boot_status.get("all_trusted")),
        "models": models_lineage,
    }
    LINEAGE_PATH.write_text(json.dumps(lineage, indent=2), encoding="utf-8")
    return lineage


def build_inference_lineage_stamp(
    lineage_data: dict[str, Any],
    calibration_temps: dict[str, float],
) -> dict[str, Any]:
    """Build a compact lineage stamp attached to every inference audit log event."""
    return {
        "pub_key_fingerprint": lineage_data.get("pub_key_fingerprint"),
        "boot_all_trusted": bool(lineage_data.get("boot_all_trusted")),
        "models": [
            {
                "id": m["model_id"],
                "dataset_version": m["dataset"].get("version", "v1"),
                "dataset_url": m["dataset"].get("source_url", ""),
                "fp32_sha256": (m["fp32_artifact"].get("sha256") or "")[:16],
                "int8_sha256": (m["int8_edge_artifact"].get("sha256") or "")[:16],
                "dvc_md5": (m["fp32_artifact"].get("dvc_md5") or "")[:16],
                "temperature": calibration_temps.get(m["model_id"], 1.0),
            }
            for m in lineage_data.get("models", [])
        ],
    }
