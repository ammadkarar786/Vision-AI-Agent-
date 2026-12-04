import hashlib
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image

APP_DIR = Path(__file__).resolve().parent
LOGS_DIR = APP_DIR / "logs"
UPLOADS_DIR = LOGS_DIR / "uploads"
AUDIT_LOG_PATH = LOGS_DIR / "inference_audit.jsonl"
HITL_LOG_PATH = LOGS_DIR / "hitl_decisions.jsonl"


def extract_image_metadata(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    user_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Extract file hash, dimensions, EXIF tags, timestamp, and user-supplied metadata."""
    sha256 = hashlib.sha256(image_bytes).hexdigest()
    exif_data: dict[str, str] = {}
    width, height, fmt = 0, 0, "unknown"

    try:
        img = Image.open(io.BytesIO(image_bytes))
        width, height = img.size
        fmt = img.format or "unknown"
        raw_exif = img.getexif()
        if raw_exif:
            for tag_id, val in raw_exif.items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                if tag_name in ("Make", "Model", "DateTime", "DateTimeOriginal", "Software", "Orientation"):
                    exif_data[str(tag_name)] = str(val)[:80]
    except Exception:
        pass

    u = user_meta or {}
    request_id = str(uuid.uuid4())[:12]
    ext = ".png" if "png" in mime_type else ".webp" if "webp" in mime_type else ".jpg"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / f"{request_id}{ext}").write_bytes(image_bytes)

    return {
        "request_id": request_id,
        "image_url": f"/logs/uploads/{request_id}{ext}",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "filename": str(u.get("filename") or "uploaded_image")[:120],
        "animal_id": str(u.get("animal_id") or "")[:60],
        "farm_id": str(u.get("farm_id") or "")[:60],
        "camera_source": str(u.get("camera_source") or "web_upload")[:60],
        "image_sha256": sha256[:16],
        "file_size_bytes": len(image_bytes),
        "format": fmt,
        "dimensions": f"{width}x{height}",
        "mime_type": mime_type,
        "exif": exif_data,
    }


def log_inference_event(record: dict[str, Any]) -> None:
    """Append an inference audit record to inference_audit.jsonl."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_audit_logs(limit: int = 100) -> list[dict[str, Any]]:
    """Read the most recent inference audit records (newest first)."""
    if not AUDIT_LOG_PATH.is_file():
        return []
    lines = AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
    records: list[dict[str, Any]] = []
    for line in reversed(lines):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
        if len(records) >= limit:
            break
    return records


def save_hitl_decision(decision: dict[str, Any]) -> dict[str, Any]:
    """Persist a CAIO / Vet Human-in-the-Loop decision to hitl_decisions.jsonl."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "request_id": str(decision.get("request_id", "")),
        "decision": str(decision.get("decision", "APPROVED")),
        "final_label": str(decision.get("final_label", "")),
        "reviewer_notes": str(decision.get("reviewer_notes", ""))[:300],
        "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    with HITL_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read_hitl_decisions() -> dict[str, dict[str, Any]]:
    """Return latest HITL decision keyed by request_id."""
    if not HITL_LOG_PATH.is_file():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for line in HITL_LOG_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            if rec.get("request_id"):
                out[rec["request_id"]] = rec
        except json.JSONDecodeError:
            continue
    return out
