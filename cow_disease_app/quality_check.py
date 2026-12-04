from typing import Any

import cv2
import numpy as np


def check_image_quality(
    image_bytes: bytes,
    min_width: int = 224,
    min_height: int = 224,
    blur_threshold: float = 100.0,
    min_brightness: float = 30.0,
    max_brightness: float = 230.0,
) -> dict[str, Any]:
    """Run D1 Image Quality Gate checks (resolution, Laplacian blur, brightness)."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {
            "quality_pass": False,
            "resolution": "0x0",
            "blur_score": 0.0,
            "brightness_score": 0.0,
            "rejection_reason": "unreadable_or_corrupt_file",
        }

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_score = float(np.mean(gray))

    reasons: list[str] = []
    if w < min_width or h < min_height:
        reasons.append(f"low_resolution ({w}x{h})")
    if blur_score < blur_threshold:
        reasons.append(f"blurry ({blur_score:.1f} < {blur_threshold})")
    if brightness_score < min_brightness:
        reasons.append(f"too_dark ({brightness_score:.1f})")
    elif brightness_score > max_brightness:
        reasons.append(f"overexposed ({brightness_score:.1f})")

    passed = len(reasons) == 0
    return {
        "quality_pass": passed,
        "resolution": f"{w}x{h}",
        "blur_score": round(blur_score, 2),
        "brightness_score": round(brightness_score, 2),
        "rejection_reason": "none" if passed else "; ".join(reasons),
    }
