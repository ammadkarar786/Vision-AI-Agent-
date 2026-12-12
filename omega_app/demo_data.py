"""Seeders, Farm Environment Simulator scenarios, and One-Click Demo Data for Omega Dairy."""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from typing import Any

from database import get_conn, insert_farm_scan, now_pkt_dt, now_pkt_iso

RACCI_MATRIX: list[dict[str, str]] = [
    {
        "id": "1",
        "activity": "1. Approve Risk Appetite & Disease Recall Gates (>=95% LSD/Mastitis/FMD)",
        "domain": "Algorithm & Ethical",
        "caio": "A",
        "ml": "R",
        "vet": "C",
        "farm": "I",
        "ciso": "C",
    },
    {
        "id": "2",
        "activity": "2. Daily 5-Herd Anatomical CV Scan Rotation (3 Active Herds / Day)",
        "domain": "Infrastructure & Safety",
        "caio": "I",
        "ml": "C",
        "vet": "C",
        "farm": "A / R",
        "ciso": "I",
    },
    {
        "id": "3",
        "activity": "3. DataGovOps Ingestion, EXIF/GPS Scrubbing & D1 Blur/Lux Filtering",
        "domain": "Regulatory & Infrastructure",
        "caio": "I",
        "ml": "R",
        "vet": "I",
        "farm": "C",
        "ciso": "A",
    },
    {
        "id": "4",
        "activity": "4. Model Training, LBFGS Calibration, Breed Parity & Ed25519 Signing",
        "domain": "Algorithm, Security & Ethical",
        "caio": "A",
        "ml": "R",
        "vet": "C",
        "farm": "I",
        "ciso": "C",
    },
    {
        "id": "5",
        "activity": "5. CRIM Runtime Drift Detection & Automated Camera Kill-Switch",
        "domain": "Algorithm & Infrastructure",
        "caio": "I",
        "ml": "R",
        "vet": "I",
        "farm": "C",
        "ciso": "A",
    },
    {
        "id": "6",
        "activity": "6. Grad-CAM Triage, Vet Hospital Isolation & Milk Diversion Sign-Off",
        "domain": "Algorithm & Ethical",
        "caio": "I",
        "ml": "I",
        "vet": "A",
        "farm": "R",
        "ciso": "I",
    },
    {
        "id": "7",
        "activity": "7. Statutory Biosecurity Notification & B2B Cold-Chain Compliance",
        "domain": "Regulatory",
        "caio": "I",
        "ml": "I",
        "vet": "R",
        "farm": "I",
        "ciso": "A",
    },
    {
        "id": "8",
        "activity": "8. Sentinel Event 72-Hour RCA & Dataset v2 Retraining",
        "domain": "All 5 A.R.I.S.E. Domains",
        "caio": "A",
        "ml": "R",
        "vet": "R",
        "farm": "C",
        "ciso": "C",
    },
]

SCENARIOS: dict[str, dict[str, Any]] = {
    "baseline": {
        "id": "baseline",
        "label": "Baseline Optimal",
        "short": "Baseline Optimal",
        "target_unit": "All Units Consolidated",
        "arise_domain": "All 5 A.R.I.S.E. Domains",
        "trigger": "Normal 80-Bail Rotary milking & 4°C Okara plate chilling; all gates green.",
        "expected_crim": 21,
        "posture": "GREEN",
        "action_preview": "Routine herd clearance; all 5 A.R.I.S.E. domains well within board appetite.",
        "racci_ball": "FarmOps Lead (A/R Routine Scans)",
        "mttve_minutes": 11.8,
        "milk_purity_pct": 100.0,
        "diverted_cows": 0,
        "suspended_cameras": 0,
        "sahiwal_recall_pct": 95.4,
        "sahiwal_gate_pct": 75,
        "sla_minutes": None,
        "arise_scores": {"Algorithm": 18, "Regulatory": 15, "Infrastructure": 22, "Security": 14, "Ethical": 24},
        "risk_entry": None,
    },
    "scenario_1": {
        "id": "scenario_1",
        "label": "Jury 1: LSD Outbreak (Shed B)",
        "short": "Jury 1: LSD Outbreak (Shed B)",
        "target_unit": "Sahiwal ODF-3 (Herd H-02)",
        "arise_domain": "Algorithm Risk",
        "trigger": "4 dermal nodule detections (>84% calibrated conf) in Sahiwal Shed B.",
        "expected_crim": 73,
        "posture": "RED",
        "action_preview": "Dispatches Grad-CAM heatmaps to 24/7 Vet ICU, locks Shed B movement & auto-registers OMG-RSK-06.",
        "racci_ball": "Chief Vet ODF-3 (A) • Dispatch MTTVE < 15m",
        "mttve_minutes": 5.4,
        "milk_purity_pct": 100.0,
        "diverted_cows": 4,
        "suspended_cameras": 0,
        "sahiwal_recall_pct": 95.1,
        "sahiwal_gate_pct": 75,
        "sla_minutes": 118,
        "arise_scores": {"Algorithm": 78, "Regulatory": 68, "Infrastructure": 31, "Security": 16, "Ethical": 42},
        "risk_entry": {
            "risk_id": "OMG-RSK-06",
            "system_purpose": "Shed B Dermal Nodule Screener: Acute Lumpy Skin Cluster (4 Cows >84% Conf)",
            "owner_accountable": "Chief Vet (ODF-3 24/7 ICU)",
            "owner_responsible": "FarmOps & Parlour Lead",
            "data_sensitivity": "High",
            "arise_domain": "Algorithm Risk",
            "inherent_score": 20,
            "controls_in_place": "Grad-CAM + GrabCut M1 audit, Shed B quarantine perimeter, vector netting",
            "residual_rating": "Medium-High (10)",
            "monitoring_status": "RED",
            "incident_history": "CRIM auto-registered Jury Scenario 1: 4 cattle flagged in Shed B H-02.",
            "review_frequency": "Shift-by-Shift",
            "active_action_ball": "Chief Vet (ODF-3 24/7 ICU)",
            "racci_json": json.dumps({"A": "Chief Vet", "R": "FarmOps Lead", "C": "Lead ML Scientist", "I": "CAIO / CISO"}),
            "farm_unit": "ODF-3",
            "scenario_tag": "scenario_1",
        },
    },
    "scenario_2": {
        "id": "scenario_2",
        "label": "Jury 2: Mastitis Spike (80-Bail)",
        "short": "Jury 2: Mastitis Spike (80-Bail)",
        "target_unit": "Sahiwal 80-Bail Rotary & Okara 4°C",
        "arise_domain": "Regulatory Risk",
        "trigger": "11 udder-cam mastitis flags during morning rotary milking shift.",
        "expected_crim": 44,
        "posture": "AMBER",
        "action_preview": "Diverts milk line prior to 4°C plate chilling, preserving 100% purity & auto-registers OMG-RSK-07.",
        "racci_ball": "Parlour Lead (R) • Milk Line Diversion",
        "mttve_minutes": 9.2,
        "milk_purity_pct": 100.0,
        "diverted_cows": 11,
        "suspended_cameras": 0,
        "sahiwal_recall_pct": 95.3,
        "sahiwal_gate_pct": 75,
        "sla_minutes": None,
        "arise_scores": {"Algorithm": 48, "Regulatory": 62, "Infrastructure": 26, "Security": 14, "Ethical": 29},
        "risk_entry": {
            "risk_id": "OMG-RSK-07",
            "system_purpose": "80-Bail DeLaval Rotary Udder Guard: Bulk Tank Mastitis Protection",
            "owner_accountable": "Chief Vet (ODF-3 24/7 ICU)",
            "owner_responsible": "FarmOps & Parlour Lead",
            "data_sensitivity": "High",
            "arise_domain": "Regulatory Risk",
            "inherent_score": 16,
            "controls_in_place": "Automated pre-chiller milk valve diversion + OP-... withdrawal PDFs (72h)",
            "residual_rating": "Medium (6)",
            "monitoring_status": "AMBER",
            "incident_history": "CRIM auto-registered Jury Scenario 2: 11 cows diverted before Okara 4°C plate chilling.",
            "review_frequency": "Shift-by-Shift",
            "active_action_ball": "FarmOps & Parlour Lead",
            "racci_json": json.dumps({"A": "Chief Vet", "R": "Parlour Lead", "C": "CISO / Compliance", "I": "CAIO"}),
            "farm_unit": "ODF-2",
            "scenario_tag": "scenario_2",
        },
    },
    "scenario_3": {
        "id": "scenario_3",
        "label": "Jury 3: Mist-Fan Lens Blur",
        "short": "Jury 3: Mist-Fan Lens Blur",
        "target_unit": "Sahiwal ODF-3 Climate Sheds",
        "arise_domain": "Infrastructure Risk",
        "trigger": "Evaporative mist-fan condensation fogs 18 shed cameras (Laplacian variance < 100).",
        "expected_crim": 46,
        "posture": "AMBER",
        "action_preview": "Triggers D1 Blur Kill-Switch across 18 cameras, blocking 44 false positives & auto-registers OMG-RSK-08.",
        "racci_ball": "FarmOps Shift Lead (R) • Lens Cleaning Dispatch",
        "mttve_minutes": 10.6,
        "milk_purity_pct": 100.0,
        "diverted_cows": 0,
        "suspended_cameras": 18,
        "sahiwal_recall_pct": 95.2,
        "sahiwal_gate_pct": 75,
        "sla_minutes": None,
        "arise_scores": {"Algorithm": 36, "Regulatory": 20, "Infrastructure": 79, "Security": 15, "Ethical": 26},
        "risk_entry": {
            "risk_id": "OMG-RSK-08",
            "system_purpose": "Climate-Shed Evaporative Mist & Sand-Dust Optical Kill-Switch",
            "owner_accountable": "CISO / Compliance",
            "owner_responsible": "Lead ML / Data Scientist",
            "data_sensitivity": "Moderate",
            "arise_domain": "Infrastructure Risk",
            "inherent_score": 15,
            "controls_in_place": "D1 Laplacian Blur (<100) + Contrast Gate auto-suspends degraded feeds",
            "residual_rating": "Low-Med (5)",
            "monitoring_status": "AMBER",
            "incident_history": "CRIM auto-registered Jury Scenario 3: 18 cameras paused; 44 false positives blocked.",
            "review_frequency": "Shift-by-Shift",
            "active_action_ball": "FarmOps & Parlour Lead",
            "racci_json": json.dumps({"A": "CISO / Compliance", "R": "Lead ML Scientist", "C": "FarmOps Lead", "I": "CAIO"}),
            "farm_unit": "ODF-3",
            "scenario_tag": "scenario_3",
        },
    },
    "scenario_4": {
        "id": "scenario_4",
        "label": "Jury 4: Ed25519 Weight Tamper (403)",
        "short": "Jury 4: Ed25519 Tamper (403)",
        "target_unit": "Karachi HQ Edge & ODF-3 Nodes",
        "arise_domain": "Security Risk",
        "trigger": "SHA-256 & Ed25519 mismatch detected on edge INT8 checkpoint during startup probe.",
        "expected_crim": 91,
        "posture": "RED",
        "action_preview": "Enforces HTTP 403 fail-closed halt on affected node, alerts CISO/CAIO & auto-registers OMG-RSK-09.",
        "racci_ball": "CISO / Compliance (A) • Ed25519 Key Rotation",
        "mttve_minutes": 3.8,
        "milk_purity_pct": 100.0,
        "diverted_cows": 0,
        "suspended_cameras": 4,
        "sahiwal_recall_pct": 95.4,
        "sahiwal_gate_pct": 75,
        "sla_minutes": 105,
        "arise_scores": {"Algorithm": 40, "Regulatory": 65, "Infrastructure": 58, "Security": 95, "Ethical": 30},
        "risk_entry": {
            "risk_id": "OMG-RSK-09",
            "system_purpose": "Edge INT8 Weight Tamper Detection: Fail-Closed HTTP 403 Halt",
            "owner_accountable": "CISO / Compliance",
            "owner_responsible": "Lead ML / Data Scientist",
            "data_sensitivity": "Restricted",
            "arise_domain": "Security Risk",
            "inherent_score": 25,
            "controls_in_place": "Ed25519 + SHA-256 boot verification, HTTP 403 fail-closed halt, isolated camera VLANs",
            "residual_rating": "Medium-High (9)",
            "monitoring_status": "RED",
            "incident_history": "CRIM auto-registered Jury Scenario 4: Simulated edge checkpoint byte tamper blocked (403).",
            "review_frequency": "Continuous",
            "active_action_ball": "CISO / Compliance",
            "racci_json": json.dumps({"A": "CISO / Compliance", "R": "Lead ML Scientist", "C": "CAIO / CTO", "I": "Chief Vet"}),
            "farm_unit": "HQ-KHI",
            "scenario_tag": "scenario_4",
        },
    },
}

MANUAL_RISK_PRESETS: list[dict[str, Any]] = [
    {
        "id": "manual_1",
        "label": "Manual 1: Cross-Breed Coat Parity Drift",
        "system_purpose": "Cross-Breed Fairness Monitor: Sahiwal/Zebu Dark-Coat Recall Drift (89.2% < 95%)",
        "owner_accountable": "CAIO / CTO (Karachi HQ)",
        "owner_responsible": "Lead ML / Data Scientist",
        "data_sensitivity": "Moderate",
        "arise_domain": "Ethical Risk",
        "inherent_score": 16,
        "controls_in_place": "Dynamic threshold shift (75% -> 60% for Zebu) + mandatory vet HITL + Dataset v2 queue",
        "residual_rating": "Medium (7)",
        "monitoring_status": "AMBER",
        "incident_history": "Manual Jury Case 1: Seasonal dark coat shift dipped Sahiwal/Zebu recall to 89.2%.",
        "review_frequency": "Monthly",
        "active_action_ball": "Lead ML / Data Scientist",
        "farm_unit": "ODF-1",
    },
    {
        "id": "manual_2",
        "label": "Manual 2: FMD Contagion & Statutory <2h Notice",
        "system_purpose": "Muzzle/Hoof FMD Early Contagion Containment & Statutory <2h Outbreak Notice",
        "owner_accountable": "CISO / Compliance",
        "owner_responsible": "Chief Vet (ODF-3 24/7 ICU)",
        "data_sensitivity": "Restricted",
        "arise_domain": "Regulatory Risk",
        "inherent_score": 25,
        "controls_in_place": "Inter-farm cattle movement lock, 100% EXIF GPS scrub, <2h statutory SLA notification",
        "residual_rating": "High (12)",
        "monitoring_status": "RED",
        "incident_history": "Manual Jury Case 2: Suspected FMD lesion alert in quarantine pen requiring immediate statutory report.",
        "review_frequency": "Continuous",
        "active_action_ball": "Chief Vet (ODF-3 24/7 ICU)",
        "farm_unit": "ODF-1",
    },
]


def seed_baseline(conn: sqlite3.Connection) -> None:
    """Ensure Omega Dairy farms, 15 herds (5 per dairy farm), baseline risks, and simulator state exist."""
    now_dt = now_pkt_dt()
    now_str = now_pkt_iso()

    farms = [
        ("ODF-3", "Sahiwal ODF-3 Flagship", "Sahiwal, Punjab", "30.6682° N, 73.1114° E", 6400, 92800, 42, 26.4, 62, "Dr. Tariq Mehmood", "Imran Qureshi", "80-Bail DeLaval Rotary + Climate Sheds"),
        ("ODF-2", "Okara ODF-2 Cold-Chain & Milking", "Okara, Punjab", "30.8138° N, 73.4534° E", 4100, 69600, 28, 25.1, 58, "Dr. Ayesha Nawaz", "Bilal Arshad", "4°C Rapid Plate Chilling + Rotary Wing"),
        ("ODF-1", "Kasur ODF-1 Quarantine & Heifer Unit", "Kasur, Punjab", "31.1179° N, 74.4408° E", 2620, 0, 18, 24.8, 55, "Dr. Saad Farooq", "Kamran Gill", "Biosecurity Quarantine & Dry-Cow Pens"),
        ("HQ-KHI", "Karachi Corporate HQ & AI Command", "Karachi, Sindh", "24.8607° N, 67.0011° E", 0, 0, 4, 22.0, 48, "Dr. Tariq Mehmood (Remote)", "AIGC Program Office", "Central Ed25519 Key Vault & Risk Hub"),
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO farms (
            farm_id, name, city, gps, total_cattle, daily_milk_liters,
            edge_nodes_active, shed_temp_c, shed_humidity_pct, chief_vet, shift_lead, parlour_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        farms,
    )

    # Check if herds already seeded
    existing_herds = conn.execute("SELECT COUNT(*) AS c FROM herds").fetchone()["c"]
    if existing_herds == 0:
        herd_specs = [
            # Sahiwal ODF-3 (5 herds, 3 active today)
            ("ODF-3-H01", "ODF-3", "H-01", "High-Yield Rotary Lot A", "Holstein-Friesian", 1450, 1450, 1, "Udder, Skin/Coat, Muzzle", timedelta(hours=11, minutes=20), "Tech-Zain (Ed25519)", "COMPLIANT"),
            ("ODF-3-H02", "ODF-3", "H-02", "Climate Shed B Crossbred", "Holstein / Sahiwal Cross", 1250, 1180, 1, "Skin/Coat, Muzzle/Hooves", timedelta(hours=1, minutes=42), "Tech-Zain (Pending Final 70)", "EXPIRING SOON"),
            ("ODF-3-H03", "ODF-3", "H-03", "Fresh Cow Lactation Wing", "Jersey / Holstein", 1320, 1320, 1, "Udder (80-Bail Cam)", timedelta(hours=16, minutes=15), "Tech-Sana (Ed25519)", "COMPLIANT"),
            ("ODF-3-H04", "ODF-3", "H-04", "Mid-Lactation Shed C", "Sahiwal / Zebu", 1180, 0, 0, "48h Staggered Rotation", timedelta(hours=29, minutes=0), "Prior Cycle Verified", "STANDBY"),
            ("ODF-3-H05", "ODF-3", "H-05", "Late-Lactation Shed D", "Holstein-Friesian", 1200, 0, 0, "48h Staggered Rotation", timedelta(hours=31, minutes=0), "Prior Cycle Verified", "STANDBY"),
            # Okara ODF-2 (5 herds, 3 active today)
            ("ODF-2-H01", "ODF-2", "H-01", "Pre-Chiller Dairy Herd 1", "Holstein-Friesian", 920, 920, 1, "Udder, Skin/Coat", timedelta(hours=14, minutes=10), "Tech-Hamza (Ed25519)", "COMPLIANT"),
            ("ODF-2-H02", "ODF-2", "H-02", "Pre-Chiller Dairy Herd 2", "Jersey", 840, 815, 1, "Udder, Muzzle", timedelta(hours=3, minutes=5), "Tech-Hamza (In Progress)", "ACTIVE SCAN"),
            ("ODF-2-H03", "ODF-2", "H-03", "Sahiwal Elite Milking", "Sahiwal", 780, 780, 1, "Udder, Skin/Coat", timedelta(hours=18, minutes=30), "Tech-Nadia (Ed25519)", "COMPLIANT"),
            ("ODF-2-H04", "ODF-2", "H-04", "Heifer Wing B", "Holstein / Sahiwal Cross", 810, 0, 0, "48h Staggered Rotation", timedelta(hours=28, minutes=45), "Prior Cycle Verified", "STANDBY"),
            ("ODF-2-H05", "ODF-2", "H-05", "Dry-Cow Pasture E", "Sahiwal", 750, 0, 0, "48h Staggered Rotation", timedelta(hours=33, minutes=15), "Prior Cycle Verified", "STANDBY"),
            # Kasur ODF-1 (5 herds, 3 active today)
            ("ODF-1-H01", "ODF-1", "H-01", "Intake Quarantine Pen 1", "Sahiwal / Zebu", 480, 480, 1, "Muzzle/Hooves, Skin/Coat", timedelta(hours=7, minutes=50), "Tech-Usman (Ed25519)", "COMPLIANT"),
            ("ODF-1-H02", "ODF-1", "H-02", "Isolation Recovery Ward", "Holstein / Crossbred", 420, 420, 1, "Udder, Skin/Coat, Muzzle", timedelta(hours=12, minutes=15), "Tech-Usman (Ed25519)", "COMPLIANT"),
            ("ODF-1-H03", "ODF-1", "H-03", "Youngstock Grower Lot", "Jersey / Sahiwal", 560, 510, 1, "Muzzle/Hooves", timedelta(hours=2, minutes=20), "Tech-Raza (Pending Final 50)", "EXPIRING SOON"),
            ("ODF-1-H04", "ODF-1", "H-04", "Breeding Bull & Heifer Pad", "Sahiwal", 590, 0, 0, "48h Staggered Rotation", timedelta(hours=27, minutes=0), "Prior Cycle Verified", "STANDBY"),
            ("ODF-1-H05", "ODF-1", "H-05", "Dry Transition Pad 2", "Holstein-Friesian", 570, 0, 0, "48h Staggered Rotation", timedelta(hours=34, minutes=0), "Prior Cycle Verified", "STANDBY"),
        ]
        for h_uid, f_id, h_code, h_name, b_mix, tot, sc, act, zones, delta, signed_by, st in herd_specs:
            exp_iso = (now_dt + delta).replace(microsecond=0).isoformat()
            conn.execute(
                """
                INSERT INTO herds (
                    herd_uid, farm_id, herd_code, herd_name, breed_mix,
                    total_cows, scanned_count, is_active_today, anatomical_zones,
                    scan_expires_at, last_signed_by, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (h_uid, f_id, h_code, h_name, b_mix, tot, sc, act, zones, exp_iso, signed_by, st),
            )

    # Seed baseline 5 Risk Register rows (OMG-RSK-01..05) if empty
    existing_risks = conn.execute("SELECT COUNT(*) AS c FROM risk_register").fetchone()["c"]
    if existing_risks == 0:
        base_risks = [
            (
                "OMG-RSK-01",
                "OmegaBovine-CV 4-CNN Ensemble — Dermal Lesion & Muzzle Inference",
                "CAIO / CTO (Karachi HQ)",
                "Lead ML / Data Scientist",
                "High",
                "Algorithm Risk",
                18,
                "95% asymmetric recall gate, LBFGS temperature scaling, M1 Grad-CAM + GrabCut (>=70% foreground focus)",
                "Low (4)",
                "GREEN",
                "ECE reduced on 4/4 CNNs (DenseNet 0.0398); 0 unflagged Clever Hans releases.",
                "Continuous",
                "Lead ML / Data Scientist",
                json.dumps({"A": "CAIO / CTO", "R": "Lead ML Scientist", "C": "Chief Vet", "I": "CISO"}),
                "ODF-3",
                None,
                now_str,
            ),
            (
                "OMG-RSK-02",
                "Cold-Chain Antibiotic Residue & Contagious Disease SLA Enforcement",
                "CISO / Compliance",
                "Chief Vet (ODF-3 24/7 ICU)",
                "Restricted",
                "Regulatory Risk",
                20,
                "Auto rotary milk diversion before Okara 4°C chillers; 100% EXIF GPS scrub; OP-... signed withdrawal PDFs",
                "Low (5)",
                "GREEN",
                "162.4K L/day bulk tanker milk maintained at 100% antibiotic-free purity.",
                "Shift-by-Shift",
                "CISO / Compliance",
                json.dumps({"A": "CISO / Compliance", "R": "Chief Vet", "C": "Parlour Lead", "I": "CAIO"}),
                "ODF-2",
                None,
                now_str,
            ),
            (
                "OMG-RSK-03",
                "Climate-Shed Mist-Fan & Dust Camera Pipeline Availability",
                "FarmOps & Parlour Lead",
                "Lead ML / Data Scientist",
                "Moderate",
                "Infrastructure Risk",
                15,
                "D1 Laplacian Blur (<100) & Contrast Gate auto-suspends fogged RTSP cameras; UPS generator failover",
                "Low-Med (5)",
                "GREEN",
                "Zero false alarms propagated from steamed cameras during summer shifts.",
                "Shift-by-Shift",
                "FarmOps & Parlour Lead",
                json.dumps({"A": "FarmOps Lead", "R": "Lead ML Scientist", "C": "CISO", "I": "CAIO"}),
                "ODF-3",
                None,
                now_str,
            ),
            (
                "OMG-RSK-04",
                "Edge INT8 Model Weights & OT/ICS Camera Network Integrity",
                "CISO / Compliance",
                "Lead ML / Data Scientist",
                "Restricted",
                "Security Risk",
                20,
                "Ed25519 + SHA-256 boot verification of 8/8 FP32+INT8 weights (fail-closed HTTP 403); hash-chained audit logs",
                "Low (4)",
                "GREEN",
                "8/8 artifacts verified via PubKey 1a5005718e8ec911; 100% simulated tamper probes blocked.",
                "Continuous",
                "CISO / Compliance",
                json.dumps({"A": "CISO / Compliance", "R": "Lead ML Scientist", "C": "CAIO", "I": "Chief Vet"}),
                "HQ-KHI",
                None,
                now_str,
            ),
            (
                "OMG-RSK-05",
                "Cross-Breed Coat Parity (Holstein-Friesian vs. Sahiwal / Zebu)",
                "CAIO / CTO (Karachi HQ)",
                "Lead ML / Data Scientist",
                "Moderate",
                "Ethical Risk",
                16,
                "Monthly breed subgroup recall audit (>=92% parity) + mandatory licensed vet Five Freedoms sign-off",
                "Low-Med (6)",
                "GREEN",
                "Baseline Sahiwal recall at 95.4%; monitoring coat-shift season closely.",
                "Monthly",
                "Chief Vet (ODF-3 24/7 ICU)",
                json.dumps({"A": "CAIO / CTO", "R": "Lead ML Scientist", "C": "Chief Vet", "I": "FarmOps Lead"}),
                "ODF-1",
                None,
                now_str,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO risk_register (
                risk_id, system_purpose, owner_accountable, owner_responsible,
                data_sensitivity, arise_domain, inherent_score, controls_in_place,
                residual_rating, monitoring_status, incident_history, review_frequency,
                active_action_ball, racci_json, farm_unit, scenario_tag, created_at_pkt
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            base_risks,
        )
        actions = [
            ("OMG-RSK-01", now_str, "Ammad Sohail Karar", "Lead ML / Data Scientist", "VERIFIED", "Verified 4-CNN LBFGS temperature calibration & M1 GrabCut gate."),
            ("OMG-RSK-02", now_str, "Dr. Ayesha Nawaz", "Okara Chief Vet", "COMPLIANT", "Confirmed pre-chiller diversion valve handshake & 72h PDF withdrawal text."),
            ("OMG-RSK-03", now_str, "Imran Qureshi", "FarmOps Shift Lead", "ACTIVE", "Scheduled mist-fan lens wipe protocol synchronized with D1 blur threshold."),
            ("OMG-RSK-04", now_str, "AIGC Security Office", "CISO / Compliance", "SIGNED", "Locked 8/8 Ed25519 weight manifests (1a5005718e8ec911); fail-closed 403 confirmed."),
            ("OMG-RSK-05", now_str, "Dr. Tariq Mehmood", "Chief Vet (ODF-3)", "MONITORED", "Reviewed Holstein/Jersey/Sahiwal recall distribution across ODF-1..ODF-3."),
        ]
        conn.executemany(
            """
            INSERT INTO risk_action_history (
                risk_id, timestamp_pkt, actor_name, actor_role, status_badge, verification_note
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            actions,
        )

    # Seed simulator_state row (id=1) or reset unknown legacy scenario id
    sim = conn.execute("SELECT id, active_scenario FROM simulator_state WHERE id = 1").fetchone()
    if not sim:
        b = SCENARIOS["baseline"]
        conn.execute(
            """
            INSERT INTO simulator_state (
                id, active_scenario, demo_loaded, crim_score, crim_posture,
                mttve_minutes, milk_purity_pct, diverted_cows, suspended_cameras,
                sahiwal_recall_pct, sahiwal_gate_pct, sla_deadline_pkt,
                active_headline, arise_scores_json, updated_at_pkt
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "baseline",
                0,
                b["expected_crim"],
                b["posture"],
                b["mttve_minutes"],
                b["milk_purity_pct"],
                b["diverted_cows"],
                b["suspended_cameras"],
                b["sahiwal_recall_pct"],
                b["sahiwal_gate_pct"],
                None,
                b["action_preview"],
                json.dumps(b["arise_scores"]),
                now_str,
            ),
        )
    elif sim["active_scenario"] not in SCENARIOS:
        b = SCENARIOS["baseline"]
        conn.execute(
            """
            UPDATE simulator_state
            SET active_scenario = ?, crim_score = ?, crim_posture = ?, mttve_minutes = ?,
                milk_purity_pct = ?, diverted_cows = ?, suspended_cameras = ?,
                sahiwal_recall_pct = ?, sahiwal_gate_pct = ?, sla_deadline_pkt = NULL,
                active_headline = ?, arise_scores_json = ?, updated_at_pkt = ?
            WHERE id = 1
            """,
            (
                "baseline",
                b["expected_crim"],
                b["posture"],
                b["mttve_minutes"],
                b["milk_purity_pct"],
                b["diverted_cows"],
                b["suspended_cameras"],
                b["sahiwal_recall_pct"],
                b["sahiwal_gate_pct"],
                b["action_preview"],
                json.dumps(b["arise_scores"]),
                now_str,
            ),
        )


def load_demo_dataset(conn: sqlite3.Connection) -> int:
    """Populate rich FarmOps + Veterinary verification demo scans using real upstream cattle imagery."""
    # Avoid duplicating existing demo scans on repeated clicks
    conn.execute("DELETE FROM vet_verifications WHERE scan_id IN (SELECT scan_id FROM farm_scans WHERE is_demo = 1)")
    conn.execute("DELETE FROM farm_scans WHERE is_demo = 1")

    now_dt = now_pkt_dt()
    demo_specs = [
        {
            "scan_id": "OMG-SCN-101",
            "request_id": "b500e36f-6e5",
            "offset_min": 42,
            "farm_id": "ODF-3",
            "herd_uid": "ODF-3-H02",
            "animal_id": "ODF3-SHB-4018",
            "breed": "Holstein-Friesian",
            "anatomical_zone": "Skin/Coat (Flank Nodules)",
            "technician_id": "Tech-Zain (FarmOps)",
            "predicted_class": "lumpy_skin",
            "calibrated_confidence": 0.948,
            "d1_quality_pass": 1,
            "d1_blur_score": 284.5,
            "m1_focus_pct": 88.4,
            "m1_verdict": "PASS",
            "crim_score": 74,
            "crim_posture": "RED",
            "vet_status": "PENDING_VET",
            "milk_diverted": 1,
            "quarantine_ordered": 1,
            "withdrawal_hours": 0,
            "image_url": "/api/upstream/media/b500e36f-6e5_orig.png",
            "gradcam_url": "/api/upstream/media/b500e36f-6e5_gradcam.png",
            "pdf_url": "/api/upstream/report/Cow_Disease_Report_de61a959-2fd.pdf",
            "operation_key": "OP-B500E36F-9898LSD-1A50",
        },
        {
            "scan_id": "OMG-SCN-102",
            "request_id": "242fdd20-4c2",
            "offset_min": 35,
            "farm_id": "ODF-3",
            "herd_uid": "ODF-3-H01",
            "animal_id": "ODF3-ROT-2190",
            "breed": "Holstein-Friesian",
            "anatomical_zone": "Udder (80-Bail Rotary Cam)",
            "technician_id": "DeLaval-Bail-14",
            "predicted_class": "mastitis",
            "calibrated_confidence": 0.912,
            "d1_quality_pass": 1,
            "d1_blur_score": 241.0,
            "m1_focus_pct": 79.6,
            "m1_verdict": "PASS",
            "crim_score": 48,
            "crim_posture": "AMBER",
            "vet_status": "PENDING_VET",
            "milk_diverted": 1,
            "quarantine_ordered": 0,
            "withdrawal_hours": 72,
            "image_url": "/api/upstream/media/242fdd20-4c2_orig.png",
            "gradcam_url": "/api/upstream/media/242fdd20-4c2_gradcam.png",
            "pdf_url": "/api/upstream/report/Cow_Disease_Report_242fdd20-4c2.pdf",
            "operation_key": "OP-242FDD20-9120MAST-1A50",
        },
        {
            "scan_id": "OMG-SCN-103",
            "request_id": "c1b781e2-a58",
            "offset_min": 28,
            "farm_id": "ODF-1",
            "herd_uid": "ODF-1-H01",
            "animal_id": "ODF1-ZEB-1044",
            "breed": "Sahiwal / Zebu",
            "anatomical_zone": "Skin/Coat & Bedding Border",
            "technician_id": "Tech-Usman (FarmOps)",
            "predicted_class": "mastitis",
            "calibrated_confidence": 0.695,
            "d1_quality_pass": 1,
            "d1_blur_score": 168.2,
            "m1_focus_pct": 51.0,
            "m1_verdict": "WARN_SHORTCUT",
            "crim_score": 59,
            "crim_posture": "AMBER",
            "vet_status": "PENDING_VET",
            "milk_diverted": 1,
            "quarantine_ordered": 0,
            "withdrawal_hours": 0,
            "image_url": "/api/upstream/media/c1b781e2-a58_orig.png",
            "gradcam_url": "/api/upstream/media/c1b781e2-a58_gradcam.png",
            "pdf_url": None,
            "operation_key": "OP-C1B781E2-WARN51-1A50",
        },
        {
            "scan_id": "OMG-SCN-104",
            "request_id": "d206c6a0-3da",
            "offset_min": 22,
            "farm_id": "ODF-1",
            "herd_uid": "ODF-1-H02",
            "animal_id": "ODF1-QRN-0881",
            "breed": "Jersey",
            "anatomical_zone": "Muzzle / Neck Lesions",
            "technician_id": "Tech-Usman (FarmOps)",
            "predicted_class": "foot_mouth",
            "calibrated_confidence": 0.874,
            "d1_quality_pass": 1,
            "d1_blur_score": 215.4,
            "m1_focus_pct": 81.2,
            "m1_verdict": "PASS",
            "crim_score": 84,
            "crim_posture": "RED",
            "vet_status": "PENDING_VET",
            "milk_diverted": 1,
            "quarantine_ordered": 1,
            "withdrawal_hours": 96,
            "image_url": "/api/upstream/media/d206c6a0-3da_orig.png",
            "gradcam_url": "/api/upstream/media/d206c6a0-3da_gradcam.png",
            "pdf_url": "/api/upstream/report/Cow_Disease_Report_de61a959-2fd.pdf",
            "operation_key": "OP-D206C6A0-FMD874-1A50",
        },
        {
            "scan_id": "OMG-SCN-105",
            "request_id": "8466d54d-846",
            "offset_min": 18,
            "farm_id": "ODF-2",
            "herd_uid": "ODF-2-H01",
            "animal_id": "ODF2-CHL-3302",
            "breed": "Holstein-Friesian",
            "anatomical_zone": "Full Coat & Udder Check",
            "technician_id": "Tech-Hamza (FarmOps)",
            "predicted_class": "healthy",
            "calibrated_confidence": 0.961,
            "d1_quality_pass": 1,
            "d1_blur_score": 312.8,
            "m1_focus_pct": 89.1,
            "m1_verdict": "PASS",
            "crim_score": 16,
            "crim_posture": "GREEN",
            "vet_status": "CONFIRMED",
            "milk_diverted": 0,
            "quarantine_ordered": 0,
            "withdrawal_hours": 0,
            "image_url": "/api/upstream/media/8466d54d-846_orig.png",
            "gradcam_url": "/api/upstream/media/8466d54d-846_gradcam.png",
            "pdf_url": None,
            "operation_key": "OP-8466D54D-HLTH96-1A50",
        },
        {
            "scan_id": "OMG-SCN-106",
            "request_id": "553674a2-f5e",
            "offset_min": 14,
            "farm_id": "ODF-2",
            "herd_uid": "ODF-2-H02",
            "animal_id": "ODF2-JRS-1709",
            "breed": "Jersey",
            "anatomical_zone": "Udder (Post-Antibiotic 72h)",
            "technician_id": "Tech-Nadia (FarmOps)",
            "predicted_class": "mastitis",
            "calibrated_confidence": 0.896,
            "d1_quality_pass": 1,
            "d1_blur_score": 258.0,
            "m1_focus_pct": 76.8,
            "m1_verdict": "PASS",
            "crim_score": 41,
            "crim_posture": "AMBER",
            "vet_status": "CONFIRMED",
            "milk_diverted": 1,
            "quarantine_ordered": 0,
            "withdrawal_hours": 72,
            "image_url": "/api/upstream/media/553674a2-f5e_orig.png",
            "gradcam_url": "/api/upstream/media/553674a2-f5e_gradcam.png",
            "pdf_url": "/api/upstream/report/Cow_Disease_Report_242fdd20-4c2.pdf",
            "operation_key": "OP-553674A2-MAST89-1A50",
        },
        {
            "scan_id": "OMG-SCN-107",
            "request_id": "710b8197-996",
            "offset_min": 9,
            "farm_id": "ODF-3",
            "herd_uid": "ODF-3-H03",
            "animal_id": "ODF3-ROT-5012",
            "breed": "Sahiwal / Zebu",
            "anatomical_zone": "Skin/Coat Clearance",
            "technician_id": "Tech-Sana (FarmOps)",
            "predicted_class": "healthy",
            "calibrated_confidence": 0.934,
            "d1_quality_pass": 1,
            "d1_blur_score": 276.1,
            "m1_focus_pct": 72.4,
            "m1_verdict": "PASS",
            "crim_score": 19,
            "crim_posture": "GREEN",
            "vet_status": "CLEARED",
            "milk_diverted": 0,
            "quarantine_ordered": 0,
            "withdrawal_hours": 0,
            "image_url": "/api/upstream/media/710b8197-996_orig.png",
            "gradcam_url": "/api/upstream/media/710b8197-996_gradcam.png",
            "pdf_url": None,
            "operation_key": "OP-710B8197-CLR934-1A50",
        },
    ]

    for s in demo_specs:
        ts_iso = (now_dt - timedelta(minutes=s["offset_min"])).replace(microsecond=0).isoformat()
        upstream_blob = json.dumps({
            "source": "cow_disease_app (8/8 Ed25519 Signed)",
            "ensemble": {
                "predicted_class": s["predicted_class"],
                "confidence": s["calibrated_confidence"],
                "agreement": "4/4" if s["calibrated_confidence"] > 0.85 else "2/4",
            },
            "m1": {
                "verdict": s["m1_verdict"],
                "foreground_focus_pct": s["m1_focus_pct"],
            },
            "boot_trusted": True,
        })
        insert_farm_scan(
            conn,
            {
                "scan_id": s["scan_id"],
                "request_id": s["request_id"],
                "timestamp_pkt": ts_iso,
                "farm_id": s["farm_id"],
                "herd_uid": s["herd_uid"],
                "animal_id": s["animal_id"],
                "breed": s["breed"],
                "anatomical_zone": s["anatomical_zone"],
                "technician_id": s["technician_id"],
                "predicted_class": s["predicted_class"],
                "calibrated_confidence": s["calibrated_confidence"],
                "d1_quality_pass": s["d1_quality_pass"],
                "d1_blur_score": s["d1_blur_score"],
                "m1_focus_pct": s["m1_focus_pct"],
                "m1_verdict": s["m1_verdict"],
                "crim_score": s["crim_score"],
                "crim_posture": s["crim_posture"],
                "vet_status": s["vet_status"],
                "milk_diverted": s["milk_diverted"],
                "quarantine_ordered": s["quarantine_ordered"],
                "withdrawal_hours": s["withdrawal_hours"],
                "image_url": s["image_url"],
                "gradcam_url": s["gradcam_url"],
                "pdf_url": s["pdf_url"],
                "operation_key": s["operation_key"],
                "upstream_json": upstream_blob,
                "is_demo": 1,
            },
        )

    # Pre-populate vet verification entries for the 3 already-reviewed demo scans
    verified_seed = [
        ("OMG-SCN-105", "8466d54d-846", "VET-ODF2-01", "Dr. Ayesha Nawaz", "CONFIRMED", "healthy", 0, 0, 0, "Coat clear; cleared for standard 4°C bulk chill line."),
        ("OMG-SCN-106", "553674a2-f5e", "VET-ODF2-01", "Dr. Ayesha Nawaz", "CONFIRMED", "mastitis", 0, 1, 72, "Clinical mastitis confirmed; diverted from Okara bulk tank for 72h withdrawal."),
        ("OMG-SCN-107", "710b8197-996", "VET-ODF3-01", "Dr. Tariq Mehmood", "CLEARED", "healthy", 0, 0, 0, "Cleared after recovery check; returned to 80-Bail Rotary."),
    ]
    ts_now = now_pkt_iso()
    for scan_id, rid, vid, vname, dec, ccls, q_ord, m_div, w_hr, notes in verified_seed:
        conn.execute(
            """
            INSERT INTO vet_verifications (
                scan_id, request_id, vet_id, vet_name, decision, confirmed_class,
                triage_answers_json, quarantine_ordered, milk_diverted,
                withdrawal_hours, notes, signed_at_pkt, ed25519_sig
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (scan_id, rid, vid, vname, dec, ccls, json.dumps({"q1": "yes", "q2": "no", "q3": "no"}), q_ord, m_div, w_hr, notes, ts_now, "SIG-ED25519-1A500571"),
        )

    conn.execute("UPDATE simulator_state SET demo_loaded = 1, updated_at_pkt = ? WHERE id = 1", (ts_now,))
    return len(demo_specs)


def apply_scenario(conn: sqlite3.Connection, scenario_id: str) -> dict[str, Any]:
    """Activate Baseline Optimal or Jury Scenario 1-4 and auto-register/accumulate Risk Register entries."""
    if scenario_id not in SCENARIOS:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")
    sc = SCENARIOS[scenario_id]
    now_dt = now_pkt_dt()
    now_str = now_pkt_iso()
    sla_deadline = (
        (now_dt + timedelta(minutes=sc["sla_minutes"])).replace(microsecond=0).isoformat()
        if sc["sla_minutes"] is not None
        else None
    )

    conn.execute(
        """
        UPDATE simulator_state
        SET active_scenario = ?, crim_score = ?, crim_posture = ?, mttve_minutes = ?,
            milk_purity_pct = ?, diverted_cows = ?, suspended_cameras = ?,
            sahiwal_recall_pct = ?, sahiwal_gate_pct = ?, sla_deadline_pkt = ?,
            active_headline = ?, arise_scores_json = ?, updated_at_pkt = ?
        WHERE id = 1
        """,
        (
            scenario_id,
            sc["expected_crim"],
            sc["posture"],
            sc["mttve_minutes"],
            sc["milk_purity_pct"],
            sc["diverted_cows"],
            sc["suspended_cameras"],
            sc["sahiwal_recall_pct"],
            sc["sahiwal_gate_pct"],
            sla_deadline,
            sc["action_preview"],
            json.dumps(sc["arise_scores"]),
            now_str,
        ),
    )

    if sc["risk_entry"] is None:
        # Returning to Baseline Optimal clears auto-generated scenario risk entries
        conn.execute("DELETE FROM risk_register WHERE scenario_tag IS NOT NULL")
        return sc

    r = sc["risk_entry"]
    exists = conn.execute("SELECT 1 FROM risk_register WHERE risk_id = ?", (r["risk_id"],)).fetchone()
    if exists:
        conn.execute(
            """
            UPDATE risk_register
            SET monitoring_status = ?, incident_history = ?, created_at_pkt = ?, scenario_tag = ?
            WHERE risk_id = ?
            """,
            (r["monitoring_status"], r["incident_history"], now_str, r["scenario_tag"], r["risk_id"]),
        )
        badge = f"RE-TRIGGERED ({sc['posture']})"
    else:
        conn.execute(
            """
            INSERT INTO risk_register (
                risk_id, system_purpose, owner_accountable, owner_responsible,
                data_sensitivity, arise_domain, inherent_score, controls_in_place,
                residual_rating, monitoring_status, incident_history, review_frequency,
                active_action_ball, racci_json, farm_unit, scenario_tag, created_at_pkt
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                r["risk_id"],
                r["system_purpose"],
                r["owner_accountable"],
                r["owner_responsible"],
                r["data_sensitivity"],
                r["arise_domain"],
                r["inherent_score"],
                r["controls_in_place"],
                r["residual_rating"],
                r["monitoring_status"],
                r["incident_history"],
                r["review_frequency"],
                r["active_action_ball"],
                r["racci_json"],
                r["farm_unit"],
                r["scenario_tag"],
                now_str,
            ),
        )
        badge = f"AUTO-REGISTERED ({sc['posture']})"

    conn.execute(
        """
        INSERT INTO risk_action_history (
            risk_id, timestamp_pkt, actor_name, actor_role, status_badge, verification_note
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            r["risk_id"],
            now_str,
            "CRIM Engine (Auto-Circuit Breaker)",
            "Continuous Risk Intelligence Management",
            badge,
            sc["action_preview"],
        ),
    )
    return sc
