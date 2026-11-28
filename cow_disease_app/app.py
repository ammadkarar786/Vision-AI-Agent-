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

from eval_parser import parse_evaluation_report
from llm_detector import detect_cow_with_llm

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

CLASSES = ["foot_mouth", "healthy", "lumpy_skin", "mastitis"]

MODEL_CONFIGS: list[dict[str, Any]] = [
    {
        "id": "efficientnet_v2_s",
        "name": "EfficientNetV2-S",
        "subtitle": "Compound-Scaled CNN (Best Overall Accuracy)",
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
        **eval_data,
    })
    print(f"  [OK] {cfg['name']} loaded ({cfg['checkpoint'].name})")


def predict_all_models(image_bytes: bytes, mime_type: str = "image/jpeg") -> tuple[int, dict[str, Any]]:
    """Pre-filter with Vision LLM; reject if no cow/cow-part, warn if partial/person, else classify."""
    detection = detect_cow_with_llm(image_bytes, mime_type=mime_type)

    if not detection["has_cow"]:
        reason = detection.get("reason", "").strip()
        msg = "error: No cow detected in the image."
        if reason:
            msg = f"{msg} ({reason})"
        return 400, {
            "error": msg,
            "detection": detection,
        }

    warnings: list[str] = []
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

    results = []
    ensemble_probs = {c: 0.0 for c in CLASSES}

    with torch.no_grad():
        for cfg in MODEL_CONFIGS:
            mid = cfg["id"]
            entry = LOADED_MODELS[mid]
            model = entry["model"]
            classes = entry["classes"]

            t0 = time.perf_counter()
            logits = model(tensor)
            probs = torch.softmax(logits, dim=1)[0].tolist()
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

            prob_map = {cls: round(float(p), 6) for cls, p in zip(classes, probs)}
            for cls, p in prob_map.items():
                ensemble_probs[cls] = ensemble_probs.get(cls, 0.0) + p

            top_idx = max(range(len(probs)), key=lambda i: probs[i])
            results.append({
                "id": mid,
                "name": entry["name"],
                "color": entry["color"],
                "predicted_class": classes[top_idx],
                "confidence": round(float(probs[top_idx]), 6),
                "inference_ms": elapsed_ms,
                "probabilities": prob_map,
            })

    n_models = len(MODEL_CONFIGS)
    ensemble_avg = {cls: round(val / n_models, 6) for cls, val in ensemble_probs.items()}
    ens_top = max(ensemble_avg.items(), key=lambda kv: kv[1])
    agreement = sum(1 for r in results if r["predicted_class"] == ens_top[0])

    return 200, {
        "classes": CLASSES,
        "detection": detection,
        "warning": warning,
        "models": results,
        "ensemble": {
            "predicted_class": ens_top[0],
            "confidence": ens_top[1],
            "agreement": f"{agreement}/{n_models}",
            "probabilities": ensemble_avg,
        },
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
            self._send_json(200, {"classes": CLASSES, "models": EVAL_CACHE})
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
            status_code, payload = predict_all_models(image_bytes, mime_type=mime_type)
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
