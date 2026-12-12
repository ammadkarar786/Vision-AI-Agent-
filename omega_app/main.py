"""FastAPI server for Omega Dairy Pvt. Ltd. — AI Governance & Biosecurity Command Center."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import mimetypes
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from database import (
    APP_DIR,
    UPLOADS_DIR,
    get_conn,
    init_db,
    insert_farm_scan,
    now_pkt_iso,
    rows_to_dicts,
)
from demo_data import MANUAL_RISK_PRESETS, RACCI_MATRIX, SCENARIOS, apply_scenario, load_demo_dataset, seed_baseline
from upstream_client import (
    UPSTREAM_BASE,
    compute_crim_score,
    fetch_upstream_binary,
    fetch_upstream_status,
    generate_pdf_via_upstream,
    predict_via_upstream,
    sync_vet_decision_upstream,
)

STATIC_DIR = APP_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and baseline Omega Dairy farms/herds/risks at startup."""
    init_db()
    with get_conn() as conn:
        seed_baseline(conn)
    yield


app = FastAPI(
    title="Omega Dairy AI Governance & Biosecurity Command Center",
    description="FastAPI governance platform integrating Farmer Upload, Vet Verification, A.R.I.S.E. Risk Register, RACCI Matrix, and CRIM Simulator with live cow_disease_app inference.",
    version="1.0.0",
    lifespan=lifespan,
)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")


class VetVerifyBody(BaseModel):
    scan_id: str
    vet_id: str = "VET-ODF3-01"
    vet_name: str = "Dr. Tariq Mehmood"
    decision: str  # CONFIRMED | OVERRIDDEN | QUARANTINED | CLEARED
    confirmed_class: str
    q1: str = "no"
    q2: str = "no"
    q3: str = "no"
    quarantine_ordered: bool = False
    milk_diverted: bool = False
    withdrawal_hours: int = 0
    notes: str = ""


class AddRiskBody(BaseModel):
    system_purpose: str
    owner_accountable: str
    owner_responsible: str
    data_sensitivity: str = "High"
    arise_domain: str
    inherent_score: int = 12
    controls_in_place: str
    residual_rating: str = "Low-Med (4)"
    monitoring_status: str = "AMBER"
    incident_history: str = "Manual CAIO entry created from Command Center."
    review_frequency: str = "Shift-by-Shift"
    active_action_ball: str = "Lead ML / Data Scientist"
    farm_unit: str = "ODF-3"


class RiskActionBody(BaseModel):
    actor_name: str = "Ammad Sohail Karar (CAIO)"
    actor_role: str = "CAIO / CTO (Karachi HQ)"
    status_badge: str = "DISPATCHED"
    verification_note: str
    next_action_ball: str | None = None
    monitoring_status: str | None = None


@app.get("/")
async def index() -> FileResponse:
    """Serve the single-page Omega Dairy Governance web dashboard."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/dashboard")
async def get_dashboard(unit: str = "ALL") -> dict[str, Any]:
    """Return full consolidated or unit-filtered CAIO telemetry, herds, simulator state, and upstream status."""
    with get_conn() as conn:
        farms = rows_to_dicts(conn.execute("SELECT * FROM farms ORDER BY farm_id").fetchall())
        if unit != "ALL":
            herds = rows_to_dicts(
                conn.execute("SELECT * FROM herds WHERE farm_id = ? ORDER BY herd_code", (unit,)).fetchall()
            )
            scans = rows_to_dicts(
                conn.execute("SELECT * FROM farm_scans WHERE farm_id = ? ORDER BY timestamp_pkt DESC LIMIT 40", (unit,)).fetchall()
            )
            risks = rows_to_dicts(
                conn.execute("SELECT * FROM risk_register WHERE farm_unit = ? OR farm_unit = 'HQ-KHI' ORDER BY risk_id", (unit,)).fetchall()
            )
        else:
            herds = rows_to_dicts(conn.execute("SELECT * FROM herds ORDER BY farm_id, herd_code").fetchall())
            scans = rows_to_dicts(conn.execute("SELECT * FROM farm_scans ORDER BY timestamp_pkt DESC LIMIT 40").fetchall())
            risks = rows_to_dicts(conn.execute("SELECT * FROM risk_register ORDER BY risk_id").fetchall())

        for r in risks:
            actions = rows_to_dicts(
                conn.execute("SELECT * FROM risk_action_history WHERE risk_id = ? ORDER BY id DESC", (r["risk_id"],)).fetchall()
            )
            r["actions"] = actions
            r["racci"] = json.loads(r["racci_json"])

        sim = dict(conn.execute("SELECT * FROM simulator_state WHERE id = 1").fetchone())
        sim["arise_scores"] = json.loads(sim["arise_scores_json"])

        total_scans = conn.execute("SELECT COUNT(*) AS c FROM farm_scans").fetchone()["c"]
        pending_vet = conn.execute("SELECT COUNT(*) AS c FROM farm_scans WHERE vet_status = 'PENDING_VET'").fetchone()["c"]
        overrides = conn.execute("SELECT COUNT(*) AS c FROM vet_verifications WHERE decision = 'OVERRIDDEN'").fetchone()["c"]
        total_verifs = conn.execute("SELECT COUNT(*) AS c FROM vet_verifications").fetchone()["c"]

    upstream = await fetch_upstream_status()
    override_rate_pct = round((overrides / total_verifs) * 100.0, 1) if total_verifs else 0.0

    # Breed parity metrics reacting to active scenario
    breed_parity = [
        {"breed": "Holstein-Friesian", "headcount": 6420, "recall_pct": 96.8, "gate_pct": 75},
        {"breed": "Jersey", "headcount": 2980, "recall_pct": 95.9, "gate_pct": 75},
        {
            "breed": "Sahiwal / Zebu",
            "headcount": 3720,
            "recall_pct": sim["sahiwal_recall_pct"],
            "gate_pct": sim["sahiwal_gate_pct"],
        },
    ]

    return {
        "unit": unit,
        "server_pkt": now_pkt_iso(),
        "farms": farms,
        "herds": herds,
        "scans": scans,
        "risks": risks,
        "racci_matrix": RACCI_MATRIX,
        "simulator": sim,
        "scenarios": SCENARIOS,
        "manual_risk_presets": MANUAL_RISK_PRESETS,
        "breed_parity": breed_parity,
        "kpis": {
            "total_cattle": sum(f["total_cattle"] for f in farms),
            "daily_milk_liters": sum(f["daily_milk_liters"] for f in farms),
            "active_edge_nodes": sum(f["edge_nodes_active"] for f in farms),
            "total_scans": total_scans,
            "pending_vet": pending_vet,
            "vet_verifications": total_verifs,
            "vet_override_rate_pct": override_rate_pct,
        },
        "upstream": upstream,
    }


@app.get("/api/upstream/status")
async def api_upstream_status() -> dict[str, Any]:
    """Return live model telemetry from cow_disease_app."""
    return await fetch_upstream_status()


@app.get("/api/demo/samples")
async def list_demo_samples() -> dict[str, Any]:
    """Provide curated cattle test photos stored in cow_disease_app for 1-click live upload demos."""
    samples = [
        {
            "id": "b500e36f-6e5_orig.png",
            "label": "LSD Skin Nodules (Flank)",
            "expected": "Lumpy Skin Disease",
            "breed": "Holstein-Friesian",
            "zone": "Skin/Coat",
            "thumb_url": "/api/upstream/media/b500e36f-6e5_orig.png",
        },
        {
            "id": "242fdd20-4c2_orig.png",
            "label": "Clinical Mastitis (Udder)",
            "expected": "Mastitis",
            "breed": "Holstein-Friesian",
            "zone": "Udder",
            "thumb_url": "/api/upstream/media/242fdd20-4c2_orig.png",
        },
        {
            "id": "8466d54d-846_orig.png",
            "label": "Healthy Dairy Cow",
            "expected": "Healthy",
            "breed": "Sahiwal / Zebu",
            "zone": "Skin/Coat",
            "thumb_url": "/api/upstream/media/8466d54d-846_orig.png",
        },
        {
            "id": "d206c6a0-3da_orig.png",
            "label": "Dermal Lesion Case 2",
            "expected": "Lumpy Skin / Inspection",
            "breed": "Jersey",
            "zone": "Skin/Coat",
            "thumb_url": "/api/upstream/media/d206c6a0-3da_orig.png",
        },
    ]
    return {"samples": samples}


@app.post("/api/demo/load")
async def api_demo_load() -> dict[str, Any]:
    """Load realistic simulated FarmOps & Vet verification dataset into SQLite."""
    with get_conn() as conn:
        seed_baseline(conn)
        count = load_demo_dataset(conn)
    return {"status": "ok", "loaded_scans": count, "message": f"Loaded {count} simulated FarmOps & Vet scans."}


@app.post("/api/demo/reset")
async def api_demo_reset() -> dict[str, Any]:
    """Reset simulator to Baseline Optimal and clear simulated demo scans plus demo/manual extra risks."""
    with get_conn() as conn:
        conn.execute("DELETE FROM vet_verifications WHERE scan_id IN (SELECT scan_id FROM farm_scans WHERE is_demo = 1)")
        conn.execute("DELETE FROM farm_scans WHERE is_demo = 1")
        conn.execute(
            "DELETE FROM risk_register WHERE risk_id NOT IN ('OMG-RSK-01','OMG-RSK-02','OMG-RSK-03','OMG-RSK-04','OMG-RSK-05')"
        )
        conn.execute("UPDATE simulator_state SET demo_loaded = 0 WHERE id = 1")
        sc = apply_scenario(conn, "baseline")
    return {"status": "ok", "scenario": sc}


@app.post("/api/demo/scenario/{scenario_id}")
async def api_apply_scenario(scenario_id: str) -> dict[str, Any]:
    """Activate Baseline Optimal or Jury Scenarios 1-4 and auto-register any associated risk entry."""
    if scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    with get_conn() as conn:
        sc = apply_scenario(conn, scenario_id)
    auto_rid = sc["risk_entry"]["risk_id"] if sc.get("risk_entry") else None
    return {"status": "ok", "scenario": sc, "auto_registered_risk_id": auto_rid}


@app.post("/api/farmer/upload")
async def farmer_upload(
    farm_id: str = Form("ODF-3"),
    herd_uid: str = Form("ODF-3-H02"),
    animal_id: str = Form(...),
    breed: str = Form("Holstein-Friesian"),
    anatomical_zone: str = Form("Skin/Coat"),
    technician_id: str = Form("Tech-Zain (FarmOps)"),
    sample_media_id: str = Form(""),
    file: UploadFile | None = File(None),
) -> JSONResponse:
    """Receive cattle image from Farmer/FarmOps, run live 4-CNN inference via cow_disease_app, and log scan."""
    image_bytes = b""
    mime_type = "image/png"
    ext = ".png"

    if file is not None and file.filename:
        image_bytes = await file.read()
        mime_type = file.content_type or mimetypes.guess_type(file.filename)[0] or "image/jpeg"
        ext = Path(file.filename).suffix or ".jpg"
    elif sample_media_id:
        proxied = await fetch_upstream_binary(f"/logs/uploads/{sample_media_id}")
        if not proxied:
            raise HTTPException(status_code=404, detail="Sample cattle image could not be loaded from upstream")
        image_bytes, mime_type = proxied
        ext = Path(sample_media_id).suffix or ".png"
    else:
        raise HTTPException(status_code=400, detail="Upload an image file or choose a 1-click sample cattle photo.")

    scan_id = f"OMG-SCN-{uuid.uuid4().hex[:6].upper()}"
    local_name = f"{scan_id}{ext}"
    (UPLOADS_DIR / local_name).write_bytes(image_bytes)
    local_img_url = f"/uploads/{local_name}"

    try:
        status_code, up_payload = await predict_via_upstream(
            image_bytes=image_bytes,
            mime_type=mime_type,
            animal_id=animal_id.strip(),
            farm_id=farm_id,
            camera_source=f"Omega-{farm_id}-{technician_id}",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Upstream cow_disease_app inference error: {exc}")

    # Handle upstream D1 Quality Gate or No-Cow rejection cleanly (HTTP 422 / 403)
    if status_code != 200:
        err_msg = up_payload.get("error") or up_payload.get("detail") or "Rejected by D1 Input Quality / Cow Gate"
        return JSONResponse(
            status_code=status_code,
            content={
                "status": "REJECTED",
                "reason": err_msg,
                "quality": up_payload.get("quality"),
                "detection": up_payload.get("detection"),
                "image_url": local_img_url,
            },
        )

    ens = up_payload.get("ensemble") or {}
    m1 = up_payload.get("m1") or {}
    qual = up_payload.get("quality") or {}
    op_id = up_payload.get("operation_identity") or {}
    meta = up_payload.get("metadata") or {}

    pred_class = str(ens.get("predicted_class", "healthy"))
    conf = float(ens.get("confidence", 0.0))
    blur_score = float(qual.get("blur_score", 150.0))
    focus_pct = float(m1.get("foreground_focus_pct", 75.0))
    m1_verdict = str(m1.get("verdict", "PASS"))
    req_id = str(meta.get("request_id") or uuid.uuid4().hex[:12])

    import base64 as _b64

    rt, posture = compute_crim_score(pred_class, conf, blur_score, focus_pct, m1_verdict)
    img_url = local_img_url
    if meta.get("image_url", "").startswith("/logs/uploads/"):
        img_url = "/api/upstream/media/" + meta["image_url"].split("/logs/uploads/", 1)[1]

    gradcam_url = img_url
    if m1.get("gradcam_url", "").startswith("/logs/uploads/"):
        gradcam_url = "/api/upstream/media/" + m1["gradcam_url"].split("/logs/uploads/", 1)[1]
    elif m1.get("gradcam_b64") and "," in m1["gradcam_b64"]:
        gc_name = f"{scan_id}_gradcam.png"
        (UPLOADS_DIR / gc_name).write_bytes(_b64.b64decode(m1["gradcam_b64"].split(",", 1)[1]))
        gradcam_url = f"/uploads/{gc_name}"

    # Auto biosecurity posture flags
    milk_div = 1 if pred_class in ("mastitis", "lumpy_skin", "foot_mouth") else 0
    quarantine_ord = 1 if pred_class in ("lumpy_skin", "foot_mouth") else 0
    # Dynamic breed gate check (75% default or 60% Sahiwal under Scenario E)
    with get_conn() as conn:
        sim = dict(conn.execute("SELECT * FROM simulator_state WHERE id = 1").fetchone())
        gate_pct = sim["sahiwal_gate_pct"] if "Sahiwal" in breed else 75
        needs_vet = (conf * 100.0 < gate_pct) or (pred_class != "healthy") or bool(up_payload.get("hitl_required")) or (m1_verdict != "PASS")
        vet_status = "PENDING_VET" if needs_vet else "AUTO_CLEARED"

        row = insert_farm_scan(
            conn,
            {
                "scan_id": scan_id,
                "request_id": req_id,
                "timestamp_pkt": now_pkt_iso(),
                "farm_id": farm_id,
                "herd_uid": herd_uid,
                "animal_id": animal_id.strip(),
                "breed": breed,
                "anatomical_zone": anatomical_zone,
                "technician_id": technician_id,
                "predicted_class": pred_class,
                "calibrated_confidence": round(conf, 4),
                "d1_quality_pass": 1 if qual.get("quality_pass", True) else 0,
                "d1_blur_score": round(blur_score, 1),
                "m1_focus_pct": round(focus_pct, 1),
                "m1_verdict": m1_verdict,
                "crim_score": rt,
                "crim_posture": posture,
                "vet_status": vet_status,
                "milk_diverted": milk_div,
                "quarantine_ordered": quarantine_ord,
                "withdrawal_hours": 72 if pred_class == "mastitis" else (96 if pred_class == "foot_mouth" else 0),
                "image_url": img_url,
                "gradcam_url": gradcam_url,
                "pdf_url": None,
                "operation_key": str(op_id.get("operation_secret_key", f"OP-{req_id.upper()}")),
                "upstream_json": json.dumps({
                    "models": up_payload.get("models", []),
                    "ensemble": ens,
                    "triage": up_payload.get("triage"),
                    "warning": up_payload.get("warning"),
                    "hitl_reasons": up_payload.get("hitl_reasons", []),
                    "boot_trusted": up_payload.get("boot_trusted", True),
                    "total_latency_ms": up_payload.get("total_latency_ms"),
                }),
                "is_demo": 0,
            },
        )
        conn.execute(
            "UPDATE herds SET scanned_count = MIN(total_cows, scanned_count + 1) WHERE herd_uid = ?",
            (herd_uid,),
        )

    return JSONResponse(status_code=200, content={"status": "ok", "scan": row, "upstream_detail": up_payload})


@app.get("/api/vet/queue")
async def get_vet_queue(filter: str = "all") -> dict[str, Any]:
    """Return cattle scans awaiting or completed veterinary verification."""
    with get_conn() as conn:
        if filter == "pending":
            rows = rows_to_dicts(
                conn.execute("SELECT * FROM farm_scans WHERE vet_status = 'PENDING_VET' ORDER BY crim_score DESC, timestamp_pkt DESC").fetchall()
            )
        elif filter == "verified":
            rows = rows_to_dicts(
                conn.execute("SELECT * FROM farm_scans WHERE vet_status != 'PENDING_VET' ORDER BY timestamp_pkt DESC").fetchall()
            )
        else:
            rows = rows_to_dicts(
                conn.execute("SELECT * FROM farm_scans ORDER BY CASE WHEN vet_status = 'PENDING_VET' THEN 0 ELSE 1 END, crim_score DESC, timestamp_pkt DESC").fetchall()
            )
        verifs = rows_to_dicts(conn.execute("SELECT * FROM vet_verifications ORDER BY id DESC").fetchall())
    verif_map = {}
    for v in verifs:
        if v["scan_id"] not in verif_map:
            verif_map[v["scan_id"]] = v
    for r in rows:
        r["verification"] = verif_map.get(r["scan_id"])
    return {"scans": rows}


@app.post("/api/vet/verify")
async def vet_verify(body: VetVerifyBody) -> dict[str, Any]:
    """Verify/override an AI diagnosis, enforce biosecurity/withdrawal rules, and sync upstream."""
    with get_conn() as conn:
        scan = conn.execute("SELECT * FROM farm_scans WHERE scan_id = ?", (body.scan_id,)).fetchone()
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")
        scan_d = dict(scan)

        sig_hash = hashlib.sha256(
            f"{body.scan_id}|{body.vet_id}|{body.decision}|{body.confirmed_class}|{now_pkt_iso()}".encode()
        ).hexdigest()[:16].upper()
        signed_at = now_pkt_iso()
        answers = {"q1": body.q1, "q2": body.q2, "q3": body.q3}

        conn.execute(
            """
            INSERT INTO vet_verifications (
                scan_id, request_id, vet_id, vet_name, decision, confirmed_class,
                triage_answers_json, quarantine_ordered, milk_diverted,
                withdrawal_hours, notes, signed_at_pkt, ed25519_sig
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                body.scan_id,
                scan_d["request_id"],
                body.vet_id,
                body.vet_name,
                body.decision,
                body.confirmed_class,
                json.dumps(answers),
                1 if body.quarantine_ordered else 0,
                1 if body.milk_diverted else 0,
                body.withdrawal_hours,
                body.notes,
                signed_at,
                f"ED25519-VET-{sig_hash}",
            ),
        )
        conn.execute(
            """
            UPDATE farm_scans
            SET vet_status = ?, milk_diverted = ?, quarantine_ordered = ?, withdrawal_hours = ?
            WHERE scan_id = ?
            """,
            (
                body.decision,
                1 if body.milk_diverted else 0,
                1 if body.quarantine_ordered else 0,
                body.withdrawal_hours,
                body.scan_id,
            ),
        )

    sync = await sync_vet_decision_upstream(
        request_id=scan_d["request_id"],
        operation_key=scan_d["operation_key"],
        animal_id=scan_d["animal_id"],
        farm_id=scan_d["farm_id"],
        predicted_class=scan_d["predicted_class"],
        confidence=float(scan_d["calibrated_confidence"]),
        answers=answers,
        decision=body.decision,
        final_label=body.confirmed_class,
        notes=body.notes,
    )
    return {"status": "ok", "decision": body.decision, "ed25519_sig": f"ED25519-VET-{sig_hash}", "upstream_sync": sync}


@app.post("/api/vet/pdf/{scan_id}")
async def generate_scan_pdf(scan_id: str) -> dict[str, Any]:
    """Generate a clinical diagnostic PDF via cow_disease_app for a verified or pending scan."""
    with get_conn() as conn:
        scan = conn.execute("SELECT * FROM farm_scans WHERE scan_id = ?", (scan_id,)).fetchone()
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")
        s = dict(scan)

    if s.get("pdf_url"):
        return {"status": "ok", "pdf_url": s["pdf_url"]}

    payload = {
        "request_id": s["request_id"],
        "predicted_class": s["predicted_class"],
        "confidence": float(s["calibrated_confidence"]),
        "animal_id": s["animal_id"],
        "farm_id": s["farm_id"],
        "operation_secret_key": s["operation_key"],
    }
    pdf_url = await generate_pdf_via_upstream(payload)
    if not pdf_url:
        raise HTTPException(status_code=502, detail="Could not generate PDF from upstream cow_disease_app")

    with get_conn() as conn:
        conn.execute("UPDATE farm_scans SET pdf_url = ? WHERE scan_id = ?", (pdf_url, scan_id))
    return {"status": "ok", "pdf_url": pdf_url}


@app.post("/api/caio/risks")
async def add_risk_entry(body: AddRiskBody) -> dict[str, Any]:
    """Create a manual 10-field Practical AI Risk Register entry from the CAIO dashboard."""
    with get_conn() as conn:
        cnt = conn.execute("SELECT COUNT(*) AS c FROM risk_register").fetchone()["c"]
        rid = f"OMG-RSK-{cnt + 1:02d}"
        while conn.execute("SELECT 1 FROM risk_register WHERE risk_id = ?", (rid,)).fetchone():
            cnt += 1
            rid = f"OMG-RSK-{cnt + 1:02d}"
        now_str = now_pkt_iso()
        racci = {"A": body.owner_accountable, "R": body.owner_responsible, "C": "Chief Vet & CISO", "I": "FarmOps Lead"}
        conn.execute(
            """
            INSERT INTO risk_register (
                risk_id, system_purpose, owner_accountable, owner_responsible,
                data_sensitivity, arise_domain, inherent_score, controls_in_place,
                residual_rating, monitoring_status, incident_history, review_frequency,
                active_action_ball, racci_json, farm_unit, scenario_tag, created_at_pkt
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            (
                rid,
                body.system_purpose,
                body.owner_accountable,
                body.owner_responsible,
                body.data_sensitivity,
                body.arise_domain,
                body.inherent_score,
                body.controls_in_place,
                body.residual_rating,
                body.monitoring_status,
                body.incident_history,
                body.review_frequency,
                body.active_action_ball,
                json.dumps(racci),
                body.farm_unit,
                now_str,
            ),
        )
        conn.execute(
            """
            INSERT INTO risk_action_history (
                risk_id, timestamp_pkt, actor_name, actor_role, status_badge, verification_note
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (rid, now_str, "CAIO Command Center", "CAIO / CTO (Karachi HQ)", "OPENED", f"Manual risk entry logged: {body.system_purpose}"),
        )
    return {"status": "ok", "risk_id": rid}


@app.post("/api/caio/risks/{risk_id}/actions")
async def add_risk_action(risk_id: str, body: RiskActionBody) -> dict[str, Any]:
    """Dispatch a new CAIO governance directive and log timestamped PKT action history."""
    with get_conn() as conn:
        exists = conn.execute("SELECT risk_id FROM risk_register WHERE risk_id = ?", (risk_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Risk ID not found")
        now_str = now_pkt_iso()
        conn.execute(
            """
            INSERT INTO risk_action_history (
                risk_id, timestamp_pkt, actor_name, actor_role, status_badge, verification_note
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (risk_id, now_str, body.actor_name, body.actor_role, body.status_badge, body.verification_note),
        )
        if body.next_action_ball:
            conn.execute("UPDATE risk_register SET active_action_ball = ? WHERE risk_id = ?", (body.next_action_ball, risk_id))
        if body.monitoring_status:
            conn.execute("UPDATE risk_register SET monitoring_status = ? WHERE risk_id = ?", (body.monitoring_status, risk_id))
    return {"status": "ok", "timestamp_pkt": now_str}


@app.get("/api/caio/export/csv")
async def export_risk_register_csv() -> StreamingResponse:
    """Export the 10-field Practical AI Risk Register as an audit-ready CSV file."""
    with get_conn() as conn:
        rows = rows_to_dicts(conn.execute("SELECT * FROM risk_register ORDER BY risk_id").fetchall())

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Risk ID",
        "1. System / Tool Purpose",
        "2. Owner (Accountable / Responsible)",
        "3. Data Sensitivity",
        "4. A.R.I.S.E. Classification",
        "5. Inherent Risk Score (25-pt)",
        "6. Controls in Place",
        "7. Residual Risk Rating",
        "8. Monitoring Status (CRIM)",
        "9. Incident History",
        "10. Review Frequency",
        "Active Action Ball",
        "Target Farm Unit",
        "Created At (PKT)",
    ])
    for r in rows:
        writer.writerow([
            r["risk_id"],
            r["system_purpose"],
            f"{r['owner_accountable']} / {r['owner_responsible']}",
            r["data_sensitivity"],
            r["arise_domain"],
            r["inherent_score"],
            r["controls_in_place"],
            r["residual_rating"],
            r["monitoring_status"],
            r["incident_history"],
            r["review_frequency"],
            r["active_action_ball"],
            r["farm_unit"],
            r["created_at_pkt"],
        ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="Omega_Dairy_ARISE_Risk_Register.csv"'},
    )


@app.get("/api/upstream/media/{filename:path}")
async def proxy_upstream_media(filename: str) -> Response:
    """Proxy cattle photo and Grad-CAM images safely from cow_disease_app."""
    res = await fetch_upstream_binary(f"/logs/uploads/{filename}")
    if not res:
        raise HTTPException(status_code=404, detail="Upstream image not found")
    data, ct = res
    return Response(content=data, media_type=ct, headers={"Cache-Control": "public, max-age=300"})


@app.get("/api/upstream/report/{filename:path}")
async def proxy_upstream_pdf(filename: str) -> Response:
    """Proxy clinical PDF handouts safely from cow_disease_app."""
    res = await fetch_upstream_binary(f"/api/report/{filename}")
    if not res:
        raise HTTPException(status_code=404, detail="Upstream PDF not found")
    data, _ = res
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{Path(filename).name}"'},
    )
