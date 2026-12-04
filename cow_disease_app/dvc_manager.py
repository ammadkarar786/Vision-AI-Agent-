import hashlib
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent


def compute_md5(file_path: Path) -> str:
    """Compute MD5 hex digest of a file in chunks."""
    h = hashlib.md5()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_dvc_file(dvc_path: Path) -> dict[str, Any] | None:
    """Parse a simple .dvc YAML file without requiring PyYAML."""
    if not dvc_path.is_file():
        return None
    text = dvc_path.read_text(encoding="utf-8")
    md5 = None
    size = None
    path_val = None
    for line in text.splitlines():
        s = line.strip().lstrip("- ").strip()
        if s.startswith("md5:"):
            md5 = s.split(":", 1)[1].strip().strip('"').strip("'")
        elif s.startswith("size:"):
            try:
                size = int(s.split(":", 1)[1].strip())
            except ValueError:
                pass
        elif s.startswith("path:"):
            path_val = s.split(":", 1)[1].strip().strip('"').strip("'")
    return {"md5": md5, "size": size, "path": path_val}


def init_dvc_tracking(model_configs: list[dict[str, Any]]) -> None:
    """Create .dvc/config, .dvcignore, dvc.yaml, and .pth.dvc pointer files if missing."""
    dvc_dir = ROOT_DIR / ".dvc"
    dvc_dir.mkdir(exist_ok=True)
    cfg_path = dvc_dir / "config"
    if not cfg_path.is_file():
        cfg_path.write_text(
            "[core]\n    no_scm = false\n['remote \"localstore\"']\n    url = ./.dvc/cache\n",
            encoding="utf-8",
        )

    dvcignore_path = ROOT_DIR / ".dvcignore"
    if not dvcignore_path.is_file():
        dvcignore_path.write_text("cow_disease_app/logs/\n__pycache__/\n", encoding="utf-8")

    for cfg in model_configs:
        ckpt: Path = cfg["checkpoint"]
        dvc_file = Path(str(ckpt) + ".dvc")
        if ckpt.is_file() and not dvc_file.is_file():
            md5 = compute_md5(ckpt)
            size = ckpt.stat().st_size
            dvc_file.write_text(
                f"outs:\n- md5: {md5}\n  size: {size}\n  hash: md5\n  path: {ckpt.name}\n",
                encoding="utf-8",
            )

    dvc_yaml = ROOT_DIR / "dvc.yaml"
    if not dvc_yaml.is_file():
        dvc_yaml.write_text(
            "stages:\n"
            "  evaluate_models:\n"
            "    cmd: python cow_disease_app/app.py\n"
            "    deps:\n"
            "      - efficientnet_v2_s_results/efficientnet_v2_s_cow_disease_model.pth\n"
            "      - convnext_tiny_results/convnext_tiny_cow_disease_model.pth\n"
            "      - DenseNet121/DenseNet121/densenet121_cow_disease_model.pth\n"
            "      - Resnet-18/v1/cow_disease_model(Resnet-18).pth\n"
            "    metrics:\n"
            "      - efficientnet_v2_s_results/efficientnet_v2_s_per_class_metrics.csv\n"
            "      - convnext_tiny_results/convnext_tiny_per_class_metrics.csv\n"
            "      - DenseNet121/DenseNet121/densenet121_per_class_metrics.csv\n",
            encoding="utf-8",
        )


def verify_dvc_models(model_configs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Verify every model checkpoint against its .dvc pointer file."""
    statuses: list[dict[str, Any]] = []
    for cfg in model_configs:
        ckpt: Path = cfg["checkpoint"]
        dvc_file = Path(str(ckpt) + ".dvc")
        dvc_meta = parse_dvc_file(dvc_file)
        exists = ckpt.is_file()
        actual_size = ckpt.stat().st_size if exists else 0
        actual_md5 = compute_md5(ckpt) if exists else None
        tracked = dvc_meta is not None
        verified = bool(tracked and exists and dvc_meta["md5"] == actual_md5 and dvc_meta["size"] == actual_size)
        statuses.append({
            "id": cfg["id"],
            "name": cfg["name"],
            "checkpoint_path": str(ckpt.relative_to(ROOT_DIR)),
            "dvc_file": str(dvc_file.relative_to(ROOT_DIR)) if tracked else None,
            "tracked": tracked,
            "verified": verified,
            "size_mb": round(actual_size / (1024 * 1024), 2),
            "md5": actual_md5,
        })
    return statuses
