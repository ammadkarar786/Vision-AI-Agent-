import base64
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image

APP_DIR = Path(__file__).resolve().parent
LOGS_DIR = APP_DIR / "logs"
M1_AUDIT_LOG_PATH = LOGS_DIR / "m1_audit.jsonl"


def _get_target_layer(model_id: str, model: nn.Module) -> nn.Module:
    """Return the final spatial convolutional block for Grad-CAM."""
    if model_id == "resnet18":
        return model.layer4[-1].conv2
    if model_id == "densenet121":
        return model.features.denseblock4.denselayer16.conv2
    if model_id == "convnext_tiny":
        return model.features[-1][-1]
    if model_id == "efficientnet_v2_s":
        return model.features[-1]
    raise ValueError(f"Unsupported model_id for Grad-CAM: {model_id}")


def _encode_rgb_png_b64(rgb_arr: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(rgb_arr.astype(np.uint8)).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def generate_gradcam(
    model_id: str,
    model: nn.Module,
    tensor: torch.Tensor,
    target_class_idx: int,
    orig_rgb_224: np.ndarray,
) -> tuple[np.ndarray, str]:
    """Compute Grad-CAM heatmap and return (cam_01, overlay_png_b64)."""
    target_layer = _get_target_layer(model_id, model)
    activations: list[torch.Tensor] = []
    gradients: list[torch.Tensor] = []

    def fwd_hook(_mod: nn.Module, _inp: Any, out: torch.Tensor) -> None:
        activations.append(out.detach())
        out.register_hook(lambda g: gradients.append(g.detach()))

    h_fwd = target_layer.register_forward_hook(fwd_hook)

    try:
        model.zero_grad(set_to_none=True)
        inp = tensor.clone().requires_grad_(True)
        logits = model(inp)
        score = logits[0, target_class_idx]
        score.backward()

        act = activations[0][0]   # [C, H, W]
        grad = gradients[0][0]    # [C, H, W]
        weights = grad.mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((weights * act).sum(dim=0)).cpu().numpy()
        cam_min, cam_max = float(cam.min()), float(cam.max())
        if cam_max - cam_min > 1e-8:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        cam_resized = cv2.resize(cam, (224, 224))
        heatmap_bgr = cv2.applyColorMap(np.uint8(255 * cam_resized), cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)
        overlay = cv2.addWeighted(orig_rgb_224, 0.55, heatmap_rgb, 0.45, 0)
        return cam_resized, _encode_rgb_png_b64(overlay)
    finally:
        h_fwd.remove()


def create_foreground_mask(rgb_224: np.ndarray) -> np.ndarray:
    """Segment foreground animal region using OpenCV GrabCut with safe center fallback."""
    h, w = rgb_224.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    rect = (int(w * 0.12), int(h * 0.12), int(w * 0.76), int(h * 0.76))
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)
    try:
        bgr = cv2.cvtColor(rgb_224, cv2.COLOR_RGB2BGR)
        cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)
        fg_mask = np.where((mask == 2) | (mask == 0), 0, 1).astype(np.uint8)
        fg_ratio = float(fg_mask.mean())
        if fg_ratio < 0.08 or fg_ratio > 0.92:
            raise ValueError("Degenerate GrabCut mask")
        return fg_mask
    except Exception:
        # Center-ellipse fallback for close-up body parts
        fallback = np.zeros((h, w), np.uint8)
        cv2.ellipse(fallback, (w // 2, h // 2), (int(w * 0.38), int(h * 0.38)), 0, 0, 360, 1, -1)
        return fallback


def run_m1_audit(
    model_id: str,
    model: nn.Module,
    classes: list[str],
    transform: Any,
    temperature: float,
    image_bytes: bytes,
) -> dict[str, Any]:
    """Run M1 Explainability & Background-Masking Shortcut Audit for one model."""
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    rgb_224 = np.array(pil_img.resize((224, 224)))

    # 1. Foreground / Background masks
    fg_mask = create_foreground_mask(rgb_224)
    fg_mask_3 = np.repeat(fg_mask[:, :, None], 3, axis=2)

    # Animal-only (background blurred & darkened)
    blurred_bg = cv2.GaussianBlur(rgb_224, (31, 31), 0) // 4
    animal_only_rgb = np.where(fg_mask_3 == 1, rgb_224, blurred_bg).astype(np.uint8)

    # Background-only (animal blacked out)
    bg_only_rgb = np.where(fg_mask_3 == 0, rgb_224, 0).astype(np.uint8)

    def _infer(rgb_arr: np.ndarray) -> tuple[str, float, dict[str, float], int]:
        t = transform(Image.fromarray(rgb_arr)).unsqueeze(0)
        with torch.no_grad():
            logits = model(t)
            probs = torch.softmax(logits / max(0.5, float(temperature)), dim=1)[0].tolist()
        top_i = max(range(len(probs)), key=lambda i: probs[i])
        return classes[top_i], round(float(probs[top_i]), 4), {c: round(float(p), 4) for c, p in zip(classes, probs)}, top_i

    orig_pred, orig_conf, orig_probs, top_idx = _infer(rgb_224)
    animal_pred, animal_conf, animal_probs, _ = _infer(animal_only_rgb)
    bg_pred, bg_conf, bg_probs, _ = _infer(bg_only_rgb)

    # 2. Grad-CAM on original image for top predicted class
    orig_tensor = transform(Image.fromarray(rgb_224)).unsqueeze(0)
    cam_01, gradcam_b64 = generate_gradcam(model_id, model, orig_tensor, top_idx, rgb_224)

    # Foreground focus ratio: share of heatmap activation inside animal mask
    cam_sum = float(cam_01.sum()) + 1e-8
    fg_focus_pct = round(float((cam_01 * fg_mask).sum() / cam_sum) * 100.0, 1)

    # 3. Interpret results per M1 table
    conf_drop = round(orig_conf - animal_conf, 4)
    if bg_conf >= 0.65 and bg_pred == orig_pred:
        verdict = "BLOCK_SHORTCUT"
        verdict_label = "Strong Background Shortcut — Block Release"
        recommended_action = "Retrain with varied backgrounds, background augmentation, or cropped animals."
    elif animal_pred != orig_pred or conf_drop > 0.25 or fg_focus_pct < 45.0:
        verdict = "WARN_SHORTCUT"
        verdict_label = "Potential Shortcut — Review Carefully"
        recommended_action = "Inspect heatmap with veterinarian; consider background augmentation."
    else:
        verdict = "PASS"
        verdict_label = "Pass — Animal-Focused Reasoning"
        recommended_action = "Model focuses on animal region and holds accuracy with background masked."

    return {
        "model_id": model_id,
        "foreground_focus_pct": fg_focus_pct,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "recommended_action": recommended_action,
        "original": {"predicted_class": orig_pred, "confidence": orig_conf, "probabilities": orig_probs},
        "animal_only": {"predicted_class": animal_pred, "confidence": animal_conf, "probabilities": animal_probs},
        "background_only": {"predicted_class": bg_pred, "confidence": bg_conf, "probabilities": bg_probs},
        "images": {
            "original": _encode_rgb_png_b64(rgb_224),
            "gradcam": gradcam_b64,
            "animal_only": _encode_rgb_png_b64(animal_only_rgb),
            "background_only": _encode_rgb_png_b64(bg_only_rgb),
        },
    }


def save_m1_audit_record(record: dict[str, Any]) -> dict[str, Any]:
    """Append a veterinarian/AI-engineer M1 audit decision to m1_audit.jsonl."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "audit_id": str(uuid.uuid4())[:10],
        "request_id": str(record.get("request_id", ""))[:20],
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model_id": str(record.get("model_id", "")),
        "model_version_md5": str(record.get("model_version_md5", ""))[:12],
        "predicted_class": str(record.get("predicted_class", "")),
        "orig_conf": float(record.get("orig_conf", 0.0)),
        "animal_only_conf": float(record.get("animal_only_conf", 0.0)),
        "bg_only_conf": float(record.get("bg_only_conf", 0.0)),
        "foreground_focus_pct": float(record.get("foreground_focus_pct", 0.0)),
        "shortcut_verdict": str(record.get("shortcut_verdict", "")),
        "vet_rating": str(record.get("vet_rating", "CLINICALLY_SENSIBLE")),
        "reviewer_name": str(record.get("reviewer_name", "Vet / AI Engineer"))[:80],
        "retraining_record": str(record.get("retraining_record", "None"))[:200],
        "notes": str(record.get("notes", ""))[:300],
        "gradcam_url": str(record.get("gradcam_url", "")),
    }
    with M1_AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_m1_audit_records(limit: int = 100) -> list[dict[str, Any]]:
    """Read recent M1 audit evidence records (newest first)."""
    if not M1_AUDIT_LOG_PATH.is_file():
        return []
    lines = M1_AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
    out: list[dict[str, Any]] = []
    for line in reversed(lines):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
        if len(out) >= limit:
            break
    return out
