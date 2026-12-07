"""SQLite relational persistence layer for Omega Dairy Governance & Biosecurity Platform."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "omega_governance.db"
PKT = timezone(timedelta(hours=5), name="PKT")


def now_pkt_dt() -> datetime:
    """Return current timezone-aware Asia/Karachi (PKT, UTC+5) datetime."""
    return datetime.now(PKT)


def now_pkt_iso() -> str:
    """Return current PKT ISO-8601 timestamp string."""
    return now_pkt_dt().replace(microsecond=0).isoformat()


def get_conn() -> sqlite3.Connection:
    """Open a SQLite connection configured with dict-like Row access and foreign keys."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create all Omega Dairy governance, herd rotation, risk register, and audit tables."""
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS farms (
                farm_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                gps TEXT NOT NULL,
                total_cattle INTEGER NOT NULL,
                daily_milk_liters INTEGER NOT NULL,
                edge_nodes_active INTEGER NOT NULL,
                shed_temp_c REAL NOT NULL,
                shed_humidity_pct INTEGER NOT NULL,
                chief_vet TEXT NOT NULL,
                shift_lead TEXT NOT NULL,
                parlour_type TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS herds (
                herd_uid TEXT PRIMARY KEY,
                farm_id TEXT NOT NULL REFERENCES farms(farm_id),
                herd_code TEXT NOT NULL,
                herd_name TEXT NOT NULL,
                breed_mix TEXT NOT NULL,
                total_cows INTEGER NOT NULL,
                scanned_count INTEGER NOT NULL,
                is_active_today INTEGER NOT NULL DEFAULT 0,
                anatomical_zones TEXT NOT NULL,
                scan_expires_at TEXT NOT NULL,
                last_signed_by TEXT NOT NULL,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS farm_scans (
                scan_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                timestamp_pkt TEXT NOT NULL,
                farm_id TEXT NOT NULL REFERENCES farms(farm_id),
                herd_uid TEXT NOT NULL,
                animal_id TEXT NOT NULL,
                breed TEXT NOT NULL,
                anatomical_zone TEXT NOT NULL,
                technician_id TEXT NOT NULL,
                predicted_class TEXT NOT NULL,
                calibrated_confidence REAL NOT NULL,
                d1_quality_pass INTEGER NOT NULL,
                d1_blur_score REAL NOT NULL,
                m1_focus_pct REAL NOT NULL,
                m1_verdict TEXT NOT NULL,
                crim_score INTEGER NOT NULL,
                crim_posture TEXT NOT NULL,
                vet_status TEXT NOT NULL,
                milk_diverted INTEGER NOT NULL DEFAULT 0,
                quarantine_ordered INTEGER NOT NULL DEFAULT 0,
                withdrawal_hours INTEGER NOT NULL DEFAULT 0,
                image_url TEXT NOT NULL,
                gradcam_url TEXT NOT NULL,
                pdf_url TEXT,
                operation_key TEXT NOT NULL,
                upstream_json TEXT NOT NULL,
                prev_record_hash TEXT NOT NULL,
                record_hash TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS vet_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id TEXT NOT NULL REFERENCES farm_scans(scan_id),
                request_id TEXT NOT NULL,
                vet_id TEXT NOT NULL,
                vet_name TEXT NOT NULL,
                decision TEXT NOT NULL,
                confirmed_class TEXT NOT NULL,
                triage_answers_json TEXT NOT NULL,
                quarantine_ordered INTEGER NOT NULL,
                milk_diverted INTEGER NOT NULL,
                withdrawal_hours INTEGER NOT NULL,
                notes TEXT NOT NULL,
                signed_at_pkt TEXT NOT NULL,
                ed25519_sig TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS risk_register (
                risk_id TEXT PRIMARY KEY,
                system_purpose TEXT NOT NULL,
                owner_accountable TEXT NOT NULL,
                owner_responsible TEXT NOT NULL,
                data_sensitivity TEXT NOT NULL,
                arise_domain TEXT NOT NULL,
                inherent_score INTEGER NOT NULL,
                controls_in_place TEXT NOT NULL,
                residual_rating TEXT NOT NULL,
                monitoring_status TEXT NOT NULL,
                incident_history TEXT NOT NULL,
                review_frequency TEXT NOT NULL,
                active_action_ball TEXT NOT NULL,
                racci_json TEXT NOT NULL,
                farm_unit TEXT NOT NULL,
                scenario_tag TEXT,
                created_at_pkt TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS risk_action_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                risk_id TEXT NOT NULL REFERENCES risk_register(risk_id) ON DELETE CASCADE,
                timestamp_pkt TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                status_badge TEXT NOT NULL,
                verification_note TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS simulator_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                active_scenario TEXT NOT NULL,
                demo_loaded INTEGER NOT NULL DEFAULT 0,
                crim_score INTEGER NOT NULL,
                crim_posture TEXT NOT NULL,
                mttve_minutes REAL NOT NULL,
                milk_purity_pct REAL NOT NULL,
                diverted_cows INTEGER NOT NULL,
                suspended_cameras INTEGER NOT NULL,
                sahiwal_recall_pct REAL NOT NULL,
                sahiwal_gate_pct INTEGER NOT NULL,
                sla_deadline_pkt TEXT,
                active_headline TEXT NOT NULL,
                arise_scores_json TEXT NOT NULL,
                updated_at_pkt TEXT NOT NULL
            );
            """
        )


def compute_scan_hash(payload: dict[str, Any], prev_hash: str) -> str:
    """Compute SHA-256 tamper-evident chain hash linking each farm_scan to its predecessor."""
    canonical = json.dumps(
        {
            "scan_id": payload["scan_id"],
            "request_id": payload["request_id"],
            "timestamp_pkt": payload["timestamp_pkt"],
            "farm_id": payload["farm_id"],
            "animal_id": payload["animal_id"],
            "predicted_class": payload["predicted_class"],
            "calibrated_confidence": payload["calibrated_confidence"],
            "operation_key": payload["operation_key"],
            "prev_record_hash": prev_hash,
        },
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def latest_scan_hash(conn: sqlite3.Connection) -> str:
    """Return the newest record_hash in farm_scans or the genesis hash."""
    row = conn.execute(
        "SELECT record_hash FROM farm_scans ORDER BY rowid DESC LIMIT 1"
    ).fetchone()
    return row["record_hash"] if row else "GENESIS_OMEGA_DAIRY_0000"


def insert_farm_scan(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
    """Insert a hash-chained farm scan row and increment herd scanned_count when applicable."""
    prev_h = latest_scan_hash(conn)
    rec_h = compute_scan_hash(data, prev_h)
    conn.execute(
        """
        INSERT INTO farm_scans (
            scan_id, request_id, timestamp_pkt, farm_id, herd_uid, animal_id,
            breed, anatomical_zone, technician_id, predicted_class, calibrated_confidence,
            d1_quality_pass, d1_blur_score, m1_focus_pct, m1_verdict,
            crim_score, crim_posture, vet_status, milk_diverted, quarantine_ordered,
            withdrawal_hours, image_url, gradcam_url, pdf_url, operation_key,
            upstream_json, prev_record_hash, record_hash, is_demo
        ) VALUES (
            :scan_id, :request_id, :timestamp_pkt, :farm_id, :herd_uid, :animal_id,
            :breed, :anatomical_zone, :technician_id, :predicted_class, :calibrated_confidence,
            :d1_quality_pass, :d1_blur_score, :m1_focus_pct, :m1_verdict,
            :crim_score, :crim_posture, :vet_status, :milk_diverted, :quarantine_ordered,
            :withdrawal_hours, :image_url, :gradcam_url, :pdf_url, :operation_key,
            :upstream_json, :prev_record_hash, :record_hash, :is_demo
        )
        """,
        {
            **data,
            "prev_record_hash": prev_h,
            "record_hash": rec_h,
        },
    )
    return {**data, "prev_record_hash": prev_h, "record_hash": rec_h}


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    """Convert sqlite3.Row sequence into plain dicts."""
    return [dict(r) for r in rows]
