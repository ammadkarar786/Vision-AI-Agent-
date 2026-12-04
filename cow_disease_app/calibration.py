import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch

APP_DIR = Path(__file__).resolve().parent
CALIBRATION_CONFIG_PATH = APP_DIR / "calibration_config.json"

DEFAULT_TEMPERATURES: dict[str, float] = {
    "efficientnet_v2_s": 1.15,
    "convnext_tiny": 1.10,
    "densenet121": 1.20,
    "resnet18": 1.25,
}


def load_calibration_config() -> dict[str, float]:
    """Load per-model temperature scaling values from disk, creating defaults if absent."""
    if CALIBRATION_CONFIG_PATH.is_file():
        try:
            data = json.loads(CALIBRATION_CONFIG_PATH.read_text(encoding="utf-8"))
            return {k: float(v) for k, v in data.items()}
        except Exception:
            pass
    save_calibration_config(DEFAULT_TEMPERATURES)
    return dict(DEFAULT_TEMPERATURES)


def save_calibration_config(temps: dict[str, float]) -> dict[str, float]:
    """Persist per-model temperature scaling values (clamped to [0.5, 3.0])."""
    cleaned = {k: round(max(0.5, min(3.0, float(v))), 3) for k, v in temps.items()}
    CALIBRATION_CONFIG_PATH.write_text(json.dumps(cleaned, indent=2), encoding="utf-8")
    return cleaned


def apply_temperature_scaling(logits: torch.Tensor, temperature: float) -> tuple[list[float], list[float], float]:
    """Return (raw_probs, calibrated_probs, predictive_entropy)."""
    raw_probs = torch.softmax(logits, dim=1)[0].tolist()
    temp = max(0.5, float(temperature))
    cal_probs = torch.softmax(logits / temp, dim=1)[0].tolist()
    entropy = -sum(p * math.log(max(p, 1e-12)) for p in cal_probs)
    return raw_probs, cal_probs, round(float(entropy), 4)


def check_image_calibration(image_bytes: bytes) -> dict[str, Any]:
    """Assess image contrast & RGB channel balance (camera/color calibration check)."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {"calibrated": False, "contrast_std": 0.0, "color_cast_score": 0.0, "status": "unreadable"}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    contrast_std = round(float(np.std(gray)), 2)

    b_mean, g_mean, r_mean = [float(np.mean(img[:, :, i])) for i in range(3)]
    channel_means = [r_mean, g_mean, b_mean]
    color_cast_score = round(max(channel_means) - min(channel_means), 2)

    warnings: list[str] = []
    if contrast_std < 20.0:
        warnings.append(f"low_contrast ({contrast_std})")
    if color_cast_score > 60.0:
        warnings.append(f"strong_color_cast ({color_cast_score})")

    return {
        "calibrated": len(warnings) == 0,
        "contrast_std": contrast_std,
        "color_cast_score": color_cast_score,
        "rgb_means": [round(r_mean, 1), round(g_mean, 1), round(b_mean, 1)],
        "status": "ok" if not warnings else "; ".join(warnings),
    }
