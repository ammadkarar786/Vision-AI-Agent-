import json
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

from calibration import save_calibration_config

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
VAL_DIR = Path(r"D:\Professor\Thesis\Model(Done Intially)\dataset\val")
REPORT_PATH = APP_DIR / "calibration_report.json"

MODEL_PATHS: dict[str, Path] = {
    "efficientnet_v2_s": ROOT_DIR / "efficientnet_v2_s_results" / "efficientnet_v2_s_cow_disease_model.pth",
    "convnext_tiny": ROOT_DIR / "convnext_tiny_results" / "convnext_tiny_cow_disease_model.pth",
    "densenet121": ROOT_DIR / "DenseNet121" / "DenseNet121" / "densenet121_cow_disease_model.pth",
    "resnet18": ROOT_DIR / "Resnet-18" / "v1" / "cow_disease_model(Resnet-18).pth",
}


def build_and_load(model_id: str, ckpt_path: Path, num_classes: int) -> nn.Module:
    """Instantiate model architecture with Dropout+Linear head and load weights."""
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    n_cls = len(ckpt.get("classes", [])) or num_classes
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
    return model.eval()


def compute_ece(logits: torch.Tensor, labels: torch.Tensor, n_bins: int = 15) -> float:
    """Compute 15-bin Expected Calibration Error (ECE)."""
    probs = torch.softmax(logits, dim=1)
    confs, preds = probs.max(dim=1)
    accs = preds.eq(labels).float()
    ece = torch.zeros(1)
    boundaries = torch.linspace(0, 1, n_bins + 1)
    for lo, hi in zip(boundaries[:-1], boundaries[1:]):
        mask = (confs > lo) & (confs <= hi)
        if mask.any():
            ece += mask.float().mean() * torch.abs(accs[mask].mean() - confs[mask].mean())
    return float(ece.item())


def topk_acc(logits: torch.Tensor, labels: torch.Tensor, k: int) -> float:
    """Compute Top-K classification accuracy."""
    topk = logits.topk(k, dim=1).indices
    return float(topk.eq(labels.unsqueeze(1)).any(dim=1).float().mean().item())


def fit_temperature(logits: torch.Tensor, labels: torch.Tensor) -> float:
    """Optimize Temperature T > 0 by minimizing NLL with LBFGS."""
    log_t = nn.Parameter(torch.zeros(1))
    criterion = nn.CrossEntropyLoss()
    opt = torch.optim.LBFGS([log_t], lr=0.05, max_iter=100)

    def closure() -> torch.Tensor:
        opt.zero_grad()
        loss = criterion(logits / torch.exp(log_t), labels)
        loss.backward()
        return loss

    opt.step(closure)
    return round(float(torch.exp(log_t).item()), 4)


def main() -> None:
    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    val_ds = datasets.ImageFolder(str(VAL_DIR), transform=val_transform)
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=0)
    print(f"Loaded {len(val_ds)} val images | Classes: {val_ds.classes}")

    criterion = nn.CrossEntropyLoss()
    raw_temps: dict[str, float] = {}
    rows: list[dict[str, float | str]] = []

    for model_id, ckpt_path in MODEL_PATHS.items():
        model = build_and_load(model_id, ckpt_path, len(val_ds.classes))
        all_logits, all_labels = [], []
        with torch.no_grad():
            for x, y in val_loader:
                all_logits.append(model(x))
                all_labels.append(y)
        logits = torch.cat(all_logits, dim=0)
        labels = torch.cat(all_labels, dim=0)

        nll_before = float(criterion(logits, labels).item())
        ece_before = compute_ece(logits, labels)
        opt_t = fit_temperature(logits, labels)
        clamped_t = round(max(0.5, min(3.0, opt_t)), 3)
        nll_after = float(criterion(logits / clamped_t, labels).item())
        ece_after = compute_ece(logits / clamped_t, labels)

        raw_temps[model_id] = clamped_t
        row = {
            "model": model_id,
            "optimal_T_raw": opt_t,
            "applied_T": clamped_t,
            "top1_acc": round(topk_acc(logits, labels, 1), 4),
            "top2_acc": round(topk_acc(logits, labels, 2), 4),
            "top3_acc": round(topk_acc(logits, labels, 3), 4),
            "nll_before": round(nll_before, 4),
            "nll_after": round(nll_after, 4),
            "ece_before": round(ece_before, 4),
            "ece_after": round(ece_after, 4),
        }
        rows.append(row)
        print(row)

    saved = save_calibration_config(raw_temps)
    REPORT_PATH.write_text(json.dumps({"val_dir": str(VAL_DIR), "num_samples": len(val_ds), "classes": val_ds.classes, "models": rows}, indent=2), encoding="utf-8")
    print("Saved calibration_config.json:", saved)
    print("Saved calibration_report.json:", REPORT_PATH)


if __name__ == "__main__":
    main()
