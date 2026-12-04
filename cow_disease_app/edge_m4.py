import base64
import hashlib
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
EDGE_DIR = APP_DIR / "edge_models"
SIG_DIR = EDGE_DIR / "signatures"
KEYS_DIR = APP_DIR / "keys"
PRIV_KEY_PATH = KEYS_DIR / "model_signing_private.pem"
PUB_KEY_PATH = KEYS_DIR / "model_signing_public.pem"
M4_REPORT_PATH = EDGE_DIR / "m4_report.json"
VAL_DIR = Path(r"D:\Professor\Thesis\Model(Done Intially)\dataset\val")

MODEL_PATHS: dict[str, tuple[str, Path]] = {
    "efficientnet_v2_s": ("EfficientNetV2-S", ROOT_DIR / "efficientnet_v2_s_results" / "efficientnet_v2_s_cow_disease_model.pth"),
    "convnext_tiny": ("ConvNeXt-Tiny", ROOT_DIR / "convnext_tiny_results" / "convnext_tiny_cow_disease_model.pth"),
    "densenet121": ("DenseNet-121", ROOT_DIR / "DenseNet121" / "DenseNet121" / "densenet121_cow_disease_model.pth"),
    "resnet18": ("ResNet-18", ROOT_DIR / "Resnet-18" / "v1" / "cow_disease_model(Resnet-18).pth"),
}


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_signing_keys() -> tuple[Ed25519PrivateKey, Ed25519PublicKey, str]:
    """Load or generate Ed25519 signing keypair and return (priv, pub, pub_fingerprint)."""
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    if PRIV_KEY_PATH.is_file() and PUB_KEY_PATH.is_file():
        priv = serialization.load_pem_private_key(PRIV_KEY_PATH.read_bytes(), password=None)
        pub = serialization.load_pem_public_key(PUB_KEY_PATH.read_bytes())
    else:
        priv = Ed25519PrivateKey.generate()
        pub = priv.public_key()
        PRIV_KEY_PATH.write_bytes(
            priv.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
        PUB_KEY_PATH.write_bytes(
            pub.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )
    assert isinstance(priv, Ed25519PrivateKey) and isinstance(pub, Ed25519PublicKey)
    pub_raw = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    fingerprint = hashlib.sha256(pub_raw).hexdigest()[:16]
    return priv, pub, fingerprint


def _load_public_key() -> tuple[Ed25519PublicKey | None, str | None]:
    """Load Ed25519 public key and fingerprint for boot verification."""
    if not PUB_KEY_PATH.is_file():
        return None, None
    pub_bytes = PUB_KEY_PATH.read_bytes()
    pub = serialization.load_pem_public_key(pub_bytes)
    if not isinstance(pub, Ed25519PublicKey):
        return None, None
    fingerprint = hashlib.sha256(pub_bytes).hexdigest()[:16]
    return pub, fingerprint


def sign_artifact(model_id: str, precision: str, file_path: Path) -> dict[str, Any]:
    """Sign a model weight file with Ed25519 and write its .sig.json manifest."""
    priv, _, fingerprint = ensure_signing_keys()
    SIG_DIR.mkdir(parents=True, exist_ok=True)

    digest = sha256_file(file_path)
    size_bytes = file_path.stat().st_size
    payload = {
        "model_id": model_id,
        "precision": precision,
        "filename": file_path.name,
        "sha256": digest,
        "size_bytes": size_bytes,
        "signed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig_b64 = base64.b64encode(priv.sign(canonical)).decode("ascii")

    manifest = {
        "algorithm": "Ed25519",
        "pub_key_fingerprint": fingerprint,
        "payload": payload,
        "signature_b64": sig_b64,
    }
    sig_path = SIG_DIR / f"{model_id}_{precision}.sig.json"
    sig_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify_artifact(model_id: str, precision: str, file_path: Path) -> dict[str, Any]:
    """Verify a model file against its Ed25519 signature manifest."""
    sig_path = SIG_DIR / f"{model_id}_{precision}.sig.json"
    exists = file_path.is_file()
    sig_exists = sig_path.is_file()
    base = {
        "model_id": model_id,
        "precision": precision,
        "filename": file_path.name,
        "exists": exists,
        "sig_exists": sig_exists,
        "hash_match": False,
        "sig_valid": False,
        "trusted": False,
        "sha256": None,
        "size_mb": round(file_path.stat().st_size / (1024 * 1024), 2) if exists else 0.0,
        "signed_at_utc": None,
        "error": None,
    }
    if not exists:
        base["error"] = "Weight file missing"
        return base
    if not sig_exists:
        base["error"] = "Signature manifest missing"
        return base

    pub, _ = _load_public_key()
    if pub is None:
        base["error"] = "Public signing key missing"
        return base

    try:
        manifest = json.loads(sig_path.read_text(encoding="utf-8"))
        payload = manifest["payload"]
        sig_bytes = base64.b64decode(manifest["signature_b64"])
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        pub.verify(sig_bytes, canonical)
        base["sig_valid"] = True
    except (InvalidSignature, Exception) as exc:
        base["error"] = f"Signature invalid: {exc}"
        return base

    actual_sha = sha256_file(file_path)
    actual_size = file_path.stat().st_size
    base["sha256"] = actual_sha
    base["signed_at_utc"] = payload.get("signed_at_utc")
    base["hash_match"] = (actual_sha == payload.get("sha256") and actual_size == payload.get("size_bytes"))
    if not base["hash_match"]:
        base["error"] = "SHA-256 or byte-size mismatch (weights modified)"
        return base

    base["trusted"] = True
    return base


def verify_all_signatures_at_boot(model_configs: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify all FP32 and INT8 model signatures against the Ed25519 public key."""
    _, fingerprint = _load_public_key()
    artifacts: list[dict[str, Any]] = []
    for cfg in model_configs:
        mid = cfg["id"]
        fp32_path: Path = cfg["checkpoint"]
        int8_path = EDGE_DIR / f"{mid}_int8.pt"
        artifacts.append(verify_artifact(mid, "fp32", fp32_path))
        artifacts.append(verify_artifact(mid, "int8", int8_path))

    trusted_count = sum(1 for a in artifacts if a["trusted"])
    total_count = len(artifacts)
    return {
        "pub_key_fingerprint": fingerprint,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "all_trusted": (total_count > 0 and trusted_count == total_count),
        "trusted_count": trusted_count,
        "total_count": total_count,
        "artifacts": artifacts,
    }


def quantize_state_dict_int8(state_dict: dict[str, torch.Tensor]) -> dict[str, Any]:
    """Quantize >=2D float tensors to symmetric per-channel INT8 with float16 scales."""
    q_state: dict[str, Any] = {}
    for k, t in state_dict.items():
        if t.is_floating_point() and t.ndim >= 2:
            reduce_dims = tuple(range(1, t.ndim))
            max_abs = t.detach().abs().amax(dim=reduce_dims, keepdim=True)
            scale = max_abs.clamp(min=1e-8) / 127.0
            q = torch.clamp(torch.round(t.detach() / scale), -127, 127).to(torch.int8)
            q_state[k] = {
                "__int8__": True,
                "q": q.cpu(),
                "s": scale.reshape(-1).to(torch.float16).cpu(),
            }
        elif t.is_floating_point():
            q_state[k] = t.detach().to(torch.float16).cpu()
        else:
            q_state[k] = t.detach().cpu()
    return q_state


def dequantize_state_dict_int8(q_state: dict[str, Any]) -> dict[str, torch.Tensor]:
    """Dequantize per-channel INT8 state dict back to FP32 tensors."""
    fp32_state: dict[str, torch.Tensor] = {}
    for k, v in q_state.items():
        if isinstance(v, dict) and v.get("__int8__"):
            q = v["q"]
            scale = v["s"].float().reshape(-1, *([1] * (q.ndim - 1)))
            fp32_state[k] = q.float() * scale
        elif torch.is_tensor(v) and v.is_floating_point():
            fp32_state[k] = v.float()
        else:
            fp32_state[k] = v
    return fp32_state


def _build_model_from_state(model_id: str, state_dict: dict[str, torch.Tensor], n_cls: int) -> nn.Module:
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
    model.load_state_dict(state_dict, strict=True)
    return model.eval()


def _eval_on_loader(model: nn.Module, loader: DataLoader) -> tuple[torch.Tensor, torch.Tensor, float]:
    """Run validation inference and return (probs, labels, total_seconds)."""
    all_probs, all_labels = [], []
    t0 = time.perf_counter()
    with torch.no_grad():
        for x, y in loader:
            logits = model(x)
            all_probs.append(torch.softmax(logits, dim=1))
            all_labels.append(y)
    elapsed = time.perf_counter() - t0
    return torch.cat(all_probs, dim=0), torch.cat(all_labels, dim=0), elapsed


def _subgroup_metrics(
    fp32_preds: torch.Tensor,
    int8_preds: torch.Tensor,
    labels: torch.Tensor,
    classes: list[str],
) -> list[dict[str, Any]]:
    """Compute per-class (subgroup) Recall & F1 comparison between FP32 and INT8."""
    rows: list[dict[str, Any]] = []
    for idx, cls_name in enumerate(classes):
        y_true = labels == idx
        support = int(y_true.sum().item())

        def _rf1(preds: torch.Tensor) -> tuple[float, float]:
            y_pred = preds == idx
            tp = int((y_true & y_pred).sum().item())
            fp = int((~y_true & y_pred).sum().item())
            fn = int((y_true & ~y_pred).sum().item())
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            f1 = (2 * prec * recall / (prec + recall)) if (prec + recall) > 0 else 0.0
            return round(recall, 4), round(f1, 4)

        fp32_r, fp32_f1 = _rf1(fp32_preds)
        int8_r, int8_f1 = _rf1(int8_preds)
        rows.append({
            "class": cls_name,
            "support": support,
            "fp32_recall": fp32_r,
            "int8_recall": int8_r,
            "recall_delta": round(int8_r - fp32_r, 4),
            "fp32_f1": fp32_f1,
            "int8_f1": int8_f1,
            "f1_delta": round(int8_f1 - fp32_f1, 4),
        })
    return rows


def build_quantize_compare_and_sign() -> None:
    """Quantize all 4 models to INT8, compare per subgroup vs FP32, sign all 8 weights, and verify."""
    EDGE_DIR.mkdir(parents=True, exist_ok=True)
    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    val_ds = datasets.ImageFolder(str(VAL_DIR), transform=val_transform)
    val_loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=0)
    print(f"M4 Quantize & Audit on {len(val_ds)} val images | Classes: {val_ds.classes}")

    report_models: list[dict[str, Any]] = []
    configs_for_boot: list[dict[str, Any]] = []

    for mid, (name, fp32_path) in MODEL_PATHS.items():
        configs_for_boot.append({"id": mid, "name": name, "checkpoint": fp32_path})
        ckpt = torch.load(fp32_path, map_location="cpu", weights_only=False)
        classes = ckpt.get("classes", val_ds.classes)
        n_cls = len(classes)

        # 1. Evaluate FP32
        fp32_model = _build_model_from_state(mid, ckpt["model_state"], n_cls)
        fp32_probs, labels, fp32_sec = _eval_on_loader(fp32_model, val_loader)
        fp32_preds = fp32_probs.argmax(dim=1)
        fp32_acc = round(float((fp32_preds == labels).float().mean().item()), 4)

        # 2. Quantize to INT8 and save edge artifact
        q_state = quantize_state_dict_int8(ckpt["model_state"])
        int8_path = EDGE_DIR / f"{mid}_int8.pt"
        torch.save(
            {
                "model_id": mid,
                "classes": classes,
                "quant_scheme": "per_channel_symmetric_int8",
                "model_state_int8": q_state,
            },
            int8_path,
        )

        # 3. Reload INT8 artifact, dequantize, and evaluate
        loaded_edge = torch.load(int8_path, map_location="cpu", weights_only=False)
        deq_state = dequantize_state_dict_int8(loaded_edge["model_state_int8"])
        int8_model = _build_model_from_state(mid, deq_state, n_cls)
        int8_probs, _, int8_sec = _eval_on_loader(int8_model, val_loader)
        int8_preds = int8_probs.argmax(dim=1)
        int8_acc = round(float((int8_preds == labels).float().mean().item()), 4)

        # 4. Overall & per-subgroup comparison
        fp32_mb = round(fp32_path.stat().st_size / (1024 * 1024), 2)
        int8_mb = round(int8_path.stat().st_size / (1024 * 1024), 2)
        size_reduction_pct = round((1.0 - int8_mb / max(fp32_mb, 1e-6)) * 100.0, 1)
        compression_ratio = round(fp32_mb / max(int8_mb, 1e-6), 2)

        acc_delta = round(int8_acc - fp32_acc, 4)
        agreement_pct = round(float((fp32_preds == int8_preds).float().mean().item()) * 100.0, 2)
        prob_diff = (fp32_probs - int8_probs).abs()
        mean_prob_diff = round(float(prob_diff.mean().item()), 6)
        max_prob_diff = round(float(prob_diff.max().item()), 4)

        subgroups = _subgroup_metrics(fp32_preds, int8_preds, labels, classes)
        min_recall_delta = min(s["recall_delta"] for s in subgroups)
        verdict = "PASS" if (abs(acc_delta) <= 0.015 and min_recall_delta >= -0.05) else "WARN_REVIEW"

        # 5. Sign both FP32 and INT8 artifacts with Ed25519
        fp32_sig = sign_artifact(mid, "fp32", fp32_path)
        int8_sig = sign_artifact(mid, "int8", int8_path)

        entry = {
            "model_id": mid,
            "name": name,
            "quant_scheme": "Symmetric Per-Channel INT8 (float16 scales)",
            "fp32_mb": fp32_mb,
            "int8_mb": int8_mb,
            "size_reduction_pct": size_reduction_pct,
            "compression_ratio": compression_ratio,
            "fp32_acc": fp32_acc,
            "int8_acc": int8_acc,
            "acc_delta": acc_delta,
            "prediction_agreement_pct": agreement_pct,
            "mean_prob_diff": mean_prob_diff,
            "max_prob_diff": max_prob_diff,
            "fp32_eval_sec": round(fp32_sec, 2),
            "int8_eval_sec": round(int8_sec, 2),
            "verdict": verdict,
            "fp32_sha256": fp32_sig["payload"]["sha256"][:16],
            "int8_sha256": int8_sig["payload"]["sha256"][:16],
            "subgroups": subgroups,
        }
        report_models.append(entry)
        print(
            f"  [{verdict}] {name}: {fp32_mb}MB -> {int8_mb}MB (-{size_reduction_pct}%) | "
            f"Acc {fp32_acc:.4f} -> {int8_acc:.4f} (delta {acc_delta:+.4f}) | "
            f"Agree {agreement_pct}%"
        )

    boot_check = verify_all_signatures_at_boot(configs_for_boot)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "val_dir": str(VAL_DIR),
        "num_samples": len(val_ds),
        "classes": val_ds.classes,
        "pub_key_fingerprint": boot_check["pub_key_fingerprint"],
        "models": report_models,
    }
    M4_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Boot Verification: {boot_check['trusted_count']}/{boot_check['total_count']} trusted (all_trusted={boot_check['all_trusted']})")
    print("Saved M4 report:", M4_REPORT_PATH)


def simulate_tamper_demo(model_id: str = "resnet18", precision: str = "int8") -> dict[str, Any]:
    """Safely demonstrate tamper rejection on a temporary copy without modifying real files."""
    if model_id not in MODEL_PATHS:
        raise ValueError(f"Unknown model_id: {model_id}")
    file_path = (EDGE_DIR / f"{model_id}_int8.pt") if precision == "int8" else MODEL_PATHS[model_id][1]
    sig_path = SIG_DIR / f"{model_id}_{precision}.sig.json"

    case1 = verify_artifact(model_id, precision, file_path)
    cases = [
        {
            "case": "1. Genuine Untampered Model",
            "sig_valid": case1["sig_valid"],
            "hash_match": case1["hash_match"],
            "trusted": case1["trusted"],
            "error": case1["error"] or "None — Boot Allowed",
        }
    ]

    raw_bytes = bytearray(file_path.read_bytes())
    raw_bytes[min(100, len(raw_bytes) - 1)] ^= 0x01
    tampered_bytes = bytes(raw_bytes)

    with tempfile.TemporaryDirectory() as td:
        tmp_file = Path(td) / file_path.name
        tmp_file.write_bytes(tampered_bytes)
        case2 = verify_artifact(model_id, precision, tmp_file)
        cases.append({
            "case": "2. 1-Bit Weight Tamper (Same Size)",
            "sig_valid": case2["sig_valid"],
            "hash_match": case2["hash_match"],
            "trusted": case2["trusted"],
            "error": case2["error"],
        })

    manifest = json.loads(sig_path.read_text(encoding="utf-8"))
    manifest["payload"]["sha256"] = hashlib.sha256(tampered_bytes).hexdigest()
    pub, _ = _load_public_key()
    canonical = json.dumps(manifest["payload"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    case3_err = "Public key missing"
    if pub is not None:
        try:
            pub.verify(base64.b64decode(manifest["signature_b64"]), canonical)
            case3_err = "Unexpected pass"
        except Exception as exc:
            case3_err = f"Signature invalid: {type(exc).__name__}"

    cases.append({
        "case": "3. Forged SHA-256 in .sig.json (No Private Key)",
        "sig_valid": False,
        "hash_match": True,
        "trusted": False,
        "error": case3_err,
    })

    return {
        "model_id": model_id,
        "precision": precision,
        "filename": file_path.name,
        "cases": cases,
    }


if __name__ == "__main__":
    build_quantize_compare_and_sign()
