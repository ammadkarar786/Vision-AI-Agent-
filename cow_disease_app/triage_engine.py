import base64
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from edge_m4 import ensure_signing_keys

APP_DIR = Path(__file__).resolve().parent
LOGS_DIR = APP_DIR / "logs"
TRIAGE_LOG_PATH = LOGS_DIR / "triage_audit.jsonl"

CONFIDENCE_THRESHOLD = 0.75

MANDATORY_DISCLAIMER = (
    "Mandatory Veterinary Disclaimer & Withdrawal Warning: Confirm exact drug selection, "
    "concentrations, and weight-based dosages with a licensed veterinarian before administering any "
    "medication. Strictly observe mandatory milk and meat withdrawal periods after antibiotic or "
    "NSAID treatment so drug residues do not enter the human food supply."
)

DISEASE_QUESTIONNAIRES: dict[str, dict[str, Any]] = {
    "foot_mouth": {
        "label": "Foot-and-Mouth Disease (FMD)",
        "visual_trigger": (
            "Vesicles/blisters on tongue, gums, muzzle, teats, or interdigital cleft (between hooves)."
        ),
        "baseline_biosecurity": (
            "Strict Quarantine: Isolate the cow immediately, restrict farm visitors, and disinfect "
            "boots, tools, and tires with 4% sodium carbonate (washing soda)."
        ),
        "questions": [
            {
                "id": "q1",
                "title": "Q1 · Age / Cardiac Risk",
                "prompt": "Is the animal a young calf (under 6 months)?",
                "options": [
                    {"value": "yes", "label": "Yes (Under 6 months)"},
                    {"value": "no", "label": "No (Adult / > 6 months)"},
                ],
            },
            {
                "id": "q2",
                "title": "Q2 · Feeding / Pain Status",
                "prompt": "Is the cow off-feed, drooling heavily, or struggling to chew due to mouth ulcers?",
                "options": [
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ],
            },
            {
                "id": "q3",
                "title": "Q3 · Mobility & Fly Risk",
                "prompt": "Is the cow severely lame, unable to stand, or showing ruptured hoof/mouth blisters exposed to flies?",
                "options": [
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ],
            },
        ],
    },
    "lumpy_skin": {
        "label": "Lumpy Skin Disease (LSD)",
        "visual_trigger": (
            "Circumscribed, firm, raised skin nodules (1–5 cm) across the neck, flanks, udder, or limbs."
        ),
        "baseline_biosecurity": (
            "Vector-Proof Isolation: Move the cow to an insect-screened stall and apply pour-on "
            "insect repellents/larvicides across the herd."
        ),
        "questions": [
            {
                "id": "q1",
                "title": "Q1 · Systemic Complications",
                "prompt": "Does the cow have labored breathing, severe brisket/limb swelling, or is she pregnant?",
                "options": [
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ],
            },
            {
                "id": "q2",
                "title": "Q2 · Fever & Appetite",
                "prompt": "Does the cow have a high fever (> 103.5°F / 39.7°C) or reduced appetite?",
                "options": [
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ],
            },
            {
                "id": "q3",
                "title": "Q3 · Lesion Stage",
                "prompt": "Have the skin nodules ruptured into open, oozing sores or scabs?",
                "options": [
                    {"value": "yes", "label": "Yes (Open / Ruptured Sores)"},
                    {"value": "no", "label": "No (Closed Nodules)"},
                ],
            },
        ],
    },
    "mastitis": {
        "label": "Bovine Mastitis",
        "visual_trigger": (
            "Swollen, reddened, asymmetrical udder quarter(s) or visible clots/discoloration during pre-stripping."
        ),
        "baseline_biosecurity": (
            "Strict Milk Discard & Milking Order: Milk the affected cow LAST, sanitize milking "
            "clusters between cows, and discard all milk per drug withdrawal labels."
        ),
        "questions": [
            {
                "id": "q1",
                "title": "Q1 · Systemic Shock Signs",
                "prompt": "Does the cow have a fever, cold ears, sunken eyes, or sudden refusal to eat?",
                "options": [
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ],
            },
            {
                "id": "q2",
                "title": "Q2 · Milk Appearance",
                "prompt": "What does the stripped milk look like?",
                "options": [
                    {"value": "watery", "label": "Watery"},
                    {"value": "flakes_clots", "label": "Flakes / Clots"},
                    {"value": "blood_pus", "label": "Blood / Pus"},
                ],
            },
            {
                "id": "q3",
                "title": "Q3 · Udder Texture",
                "prompt": "How does the swollen quarter feel?",
                "options": [
                    {"value": "soft", "label": "Soft"},
                    {"value": "hard_swollen", "label": "Hard & Swollen"},
                    {"value": "hot_rock_hard", "label": "Hot & Rock-Hard"},
                ],
            },
        ],
    },
}


def generate_operation_identity(
    request_id: str,
    timestamp_utc: str,
    image_sha256: str,
    predicted_class: str,
    confidence: float,
) -> dict[str, Any]:
    """Generate a unique per-operation secret key and sign it with the app's Ed25519 key."""
    raw_hex = secrets.token_hex(12).upper()
    operation_secret_key = f"OP-{raw_hex[:8]}-{raw_hex[8:16]}-{raw_hex[16:24]}"
    priv_key, _, pub_fingerprint = ensure_signing_keys()
    canonical = (
        f"{request_id}|{timestamp_utc}|{image_sha256}|{predicted_class}|"
        f"{confidence:.6f}|{operation_secret_key}"
    )
    signature = priv_key.sign(canonical.encode("utf-8"))
    return {
        "operation_id": request_id,
        "operation_secret_key": operation_secret_key,
        "operation_signature_ed25519": base64.b64encode(signature).decode("ascii"),
        "signing_pubkey_fingerprint": pub_fingerprint,
        "timestamp_utc": timestamp_utc,
    }


def _rank_urgency(current: str, candidate: str) -> str:
    order = {"MODERATE": 1, "HIGH": 2, "CRITICAL EMERGENCY": 3}
    return candidate if order.get(candidate, 0) > order.get(current, 0) else current


def _evaluate_fmd(ans: dict[str, str]) -> dict[str, Any]:
    urgency = "MODERATE"
    first_aid: list[str] = []
    rx_protocol: list[str] = []
    rationales: list[dict[str, str]] = [
        {
            "trigger": "Baseline (All FMD Cases)",
            "protocol": "Strict Quarantine + 4% Sodium Carbonate Disinfection",
            "why": (
                "FMD is airborne and spreads via clothing, tires, and equipment; washing soda "
                "(4% sodium carbonate) destroys the viral envelope within minutes."
            ),
        }
    ]

    if ans.get("q1") == "yes":
        urgency = _rank_urgency(urgency, "CRITICAL EMERGENCY")
        first_aid.append(
            "Young Calf Cardiac Care: Keep the calf warm, calm, and isolated; give oral/supportive "
            "electrolyte fluids while awaiting the veterinarian."
        )
        rx_protocol.append(
            "CRITICAL EMERGENCY — Immediate on-site veterinary visit for prescribed cardiac and "
            "anti-inflammatory support."
        )
        rationales.append({
            "trigger": "Q1 = Yes (Young Calf < 6 Months)",
            "protocol": "CRITICAL EMERGENCY Cardiac & Supportive Care",
            "why": (
                "In young calves, the FMD virus attacks heart muscle directly (viral myocarditis / "
                "'tiger heart'), causing sudden death even before severe mouth blisters appear."
            ),
        })

    if ans.get("q2") == "yes":
        urgency = _rank_urgency(urgency, "HIGH")
        first_aid.extend([
            "Oral Ulcer Care: Rinse the mouth 3x daily with 2% sodium bicarbonate or 1% potassium permanganate.",
            "Apply boroglycerine paste to tongue and gum erosions.",
            "Offer soft mashed grains/gruel and clean drinking water.",
        ])
        rx_protocol.append(
            "Vet-prescribed NSAID (e.g., meloxicam) for oral inflammation, fever, and pain control."
        )
        rationales.append({
            "trigger": "Q2 = Yes (Off-Feed / Drooling)",
            "protocol": "Oral Ulcer & Pain Protocol",
            "why": (
                "Painful oral erosions stop the cow from eating and drinking, causing rapid dehydration "
                "and ketosis. Alkaline washes soothe raw mucosa and clear necrotic debris while NSAIDs restore appetite."
            ),
        })

    if ans.get("q3") == "yes":
        urgency = _rank_urgency(urgency, "HIGH")
        first_aid.extend([
            "Hoof Care: Clean hooves thoroughly and walk the cow through a 2%–5% copper sulfate footbath.",
            "Apply zinc oxide ointment and fly-repellent spray to ruptured blisters.",
        ])
        rx_protocol.append(
            "Vet-prescribed broad-spectrum antibiotic (e.g., oxytetracycline) to prevent secondary bacterial hoof infection."
        )
        rationales.append({
            "trigger": "Q3 = Yes (Lame / Open Hoof Lesions)",
            "protocol": "Hoof & Myiasis Prevention Protocol",
            "why": (
                "Ruptured interdigital blisters attract flies that lay eggs within hours, leading to deep "
                "maggot infestation (myiasis) and permanent hoof sloughing from secondary bacteria."
            ),
        })

    if not first_aid:
        first_aid.append(
            "Supportive Monitoring: Provide soft palatable feed, clean water, and inspect the tongue, "
            "muzzle, and hooves twice daily for new blisters."
        )
    if not rx_protocol:
        rx_protocol.append(
            "Notify a licensed veterinarian for clinical confirmation and targeted pain/fever support if appetite drops."
        )

    return {
        "triage_urgency": urgency,
        "immediate_biosecurity": DISEASE_QUESTIONNAIRES["foot_mouth"]["baseline_biosecurity"],
        "farmer_first_aid": first_aid,
        "veterinary_prescription_protocol": rx_protocol,
        "clinical_rationale": rationales,
    }


def _evaluate_lsd(ans: dict[str, str]) -> dict[str, Any]:
    urgency = "MODERATE"
    first_aid: list[str] = []
    rx_protocol: list[str] = []
    rationales: list[dict[str, str]] = [
        {
            "trigger": "Baseline (All LSD Cases)",
            "protocol": "Vector-Proof Isolation & Herd Insect Control",
            "why": (
                "LSD spreads primarily mechanically via biting flies, mosquitoes, and ticks—physical "
                "separation fails unless insects are blocked."
            ),
        }
    ]

    if ans.get("q1") == "yes":
        urgency = _rank_urgency(urgency, "CRITICAL EMERGENCY")
        rx_protocol.append(
            "CRITICAL ESCALATION — Urgent veterinary intervention for systemic antibiotics (e.g., "
            "ceftiofur or oxytetracycline), anti-inflammatories, and respiratory or pregnancy monitoring."
        )
        rationales.append({
            "trigger": "Q1 = Yes (Labored Breathing / Brisket Swelling / Pregnant)",
            "protocol": "CRITICAL ESCALATION Respiratory & Pregnancy Protocol",
            "why": (
                "LSD nodules also form internally on the trachea and lungs, causing fatal secondary pneumonia. "
                "Sustained high fever triggers prostaglandin release, causing abortion in pregnant cows."
            ),
        })

    if ans.get("q2") == "yes":
        urgency = _rank_urgency(urgency, "HIGH")
        first_aid.extend([
            "Fever & Appetite Support: Offer palatable green fodder and oral electrolytes.",
            "Administer B-complex vitamins, Vitamin AD3E, and a supportive liver tonic.",
        ])
        rx_protocol.append(
            "Vet-prescribed NSAID (meloxicam or ketoprofen) for antipyretic fever and inflammation control."
        )
        rationales.append({
            "trigger": "Q2 = Yes (High Fever / Off-Feed)",
            "protocol": "Antipyretic & Immune Support",
            "why": (
                "Controlling acute viremic fever prevents organ stress and keeps rumen microbes active "
                "while the cow mounts an immune response over 2–3 weeks."
            ),
        })

    if ans.get("q3") == "yes":
        urgency = _rank_urgency(urgency, "HIGH")
        first_aid.extend([
            "Open Wound Care: Clean open ulcers daily with povidone-iodine or chlorhexidine.",
            "Apply antiseptic wound cream and fly repellent around ulcerated nodules.",
        ])
        rx_protocol.append(
            "Vet-prescribed antibiotics for secondary bacterial skin infection and cellulitis."
        )
        rationales.append({
            "trigger": "Q3 = Yes (Ruptured Nodules)",
            "protocol": "Open Wound & Abscess Care",
            "why": (
                "Once necrotic 'sit-fast' plugs slough out, deep dermal craters are exposed to Staphylococcus "
                "and Streptococcus bacteria, leading to deep cellulitis and maggots."
            ),
        })
    else:
        first_aid.append(
            "Conservative Skin Care: Keep closed nodules clean and dry. Do NOT lance, cut, or squeeze closed nodules."
        )
        rationales.append({
            "trigger": "Q3 = No (Closed Nodules)",
            "protocol": "Conservative Non-Invasive Skin Care",
            "why": (
                "Cutting closed viral nodules introduces bacteria directly into inflamed tissue and "
                "spreads infective viral fluid onto instruments and flies."
            ),
        })

    if not rx_protocol:
        rx_protocol.append(
            "Schedule veterinary monitoring; systemic antibiotics or NSAIDs should only be started if fever spikes or nodules ulcerate."
        )

    return {
        "triage_urgency": urgency,
        "immediate_biosecurity": DISEASE_QUESTIONNAIRES["lumpy_skin"]["baseline_biosecurity"],
        "farmer_first_aid": first_aid,
        "veterinary_prescription_protocol": rx_protocol,
        "clinical_rationale": rationales,
    }


def _evaluate_mastitis(ans: dict[str, str]) -> dict[str, Any]:
    q1 = ans.get("q1", "no")
    q2 = ans.get("q2", "watery")
    q3 = ans.get("q3", "soft")

    rationales: list[dict[str, str]] = [
        {
            "trigger": "Baseline (All Mastitis Cases)",
            "protocol": "Strict Milk Discard & Milking Order",
            "why": (
                "Milking affected cows last and sanitizing clusters prevents contagious pathogens "
                "(Staph. aureus, Strep. agalactiae) from spreading via milking machines and keeps antibiotic "
                "residues out of the human food chain."
            ),
        }
    ]

    if q1 == "yes" or q2 == "blood_pus":
        urgency = "CRITICAL EMERGENCY"
        first_aid = [
            "Frequent Quarter Emptying: Gently strip the affected quarter every 1–2 hours to clear bacterial toxins.",
            "Keep the cow shaded, hydrated, and closely monitored for weakness or recumbency.",
        ]
        rx_protocol = [
            "EMERGENCY (Toxic / Peracute Mastitis) — Immediate veterinary visit for IV hypertonic saline/fluids, "
            "systemic injectable antibiotics, and anti-endotoxic NSAID (flunixin meglumine)."
        ]
        rationales.append({
            "trigger": "Q1 = Yes (Shock/Fever) OR Q2 = Blood / Pus",
            "protocol": "EMERGENCY (Toxic / Peracute Mastitis)",
            "why": (
                "Gram-negative bacteria (like E. coli) release lethal endotoxins into the bloodstream, causing "
                "septic shock and vascular collapse within hours. Intramammary tubes alone cannot reach systemic circulation."
            ),
        })
    elif q2 == "flakes_clots" or q3 in ("hard_swollen", "hot_rock_hard"):
        urgency = "HIGH"
        first_aid = [
            "Clinical Quarter Care: Strip milk completely every 2–4 hours into a separate discard container.",
            "Apply cold compresses to the affected quarter to reduce acute heat and swelling.",
            "Clean and disinfect the teat end thoroughly before any intramammary infusion.",
        ]
        if q3 == "hot_rock_hard":
            first_aid.append(
                "Hot & Rock-Hard Alert: Watch closely for fever or appetite loss—escalate immediately to a veterinarian if systemic signs appear."
            )
        rx_protocol = [
            "Vet-prescribed intramammary antibiotic tubes administered strictly after clean teat disinfection + vet-prescribed NSAID."
        ]
        rationales.append({
            "trigger": f"Q2 = {q2} / Q3 = {q3} (Clinical Mastitis)",
            "protocol": "Clinical Mastitis Protocol",
            "why": (
                "Frequent stripping physically flushes bacteria, inflammatory cells, and fibrin clots out of "
                "the gland cistern so intramammary antibiotics can contact infected tissue."
            ),
        })
    else:
        urgency = "MODERATE"
        first_aid = [
            "Early / Subclinical Care: Strip the affected quarter completely every 3–4 hours.",
            "Apply pre- and post-milking 0.5% iodine or chlorhexidine teat dip.",
            "Perform a California Mastitis Test (CMT) on all four quarters to establish baseline inflammation.",
        ]
        rx_protocol = [
            "Hold intramammary antibiotics unless CMT is strongly positive or symptoms progress; consult a veterinarian if swelling or clots develop."
        ]
        rationales.append({
            "trigger": "Q2 = Watery & Q3 = Soft (Early / Subclinical)",
            "protocol": "Early / Subclinical Protocol",
            "why": (
                "Catching mild inflammation early allows the cow's white blood cells to clear low-grade bacterial "
                "loads through frequent emptying without unnecessary antibiotic use."
            ),
        })

    return {
        "triage_urgency": urgency,
        "immediate_biosecurity": DISEASE_QUESTIONNAIRES["mastitis"]["baseline_biosecurity"],
        "farmer_first_aid": first_aid,
        "veterinary_prescription_protocol": rx_protocol,
        "clinical_rationale": rationales,
    }


def evaluate_clinical_triage(
    disease: str,
    confidence: float,
    answers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run Step 1 Confidence Gate and Step 2 deterministic veterinary triage rules."""
    conf = float(confidence or 0.0)
    cls = str(disease or "").strip()

    if conf < CONFIDENCE_THRESHOLD:
        return {
            "confidence_gate_passed": False,
            "low_confidence_warning": True,
            "confidence_threshold_pct": int(CONFIDENCE_THRESHOLD * 100),
            "confidence_pct": round(conf * 100, 2),
            "disease": cls,
            "detected_condition": DISEASE_QUESTIONNAIRES.get(cls, {}).get("label", cls.replace("_", " ").title()),
            "triage_urgency": "LOW CONFIDENCE — DO NOT PRESCRIBE",
            "needs_questionnaire": False,
            "questionnaire": None,
            "low_confidence_message": (
                f"Model confidence ({conf * 100:.2f}%) is below the {int(CONFIDENCE_THRESHOLD * 100)}% clinical safety gate. "
                "Do NOT follow a disease-specific drug or treatment protocol from this prediction alone. "
                "Upload a closer, well-lit, unblurred image of the affected area (mouth/hooves, skin nodules, or udder) "
                "and consult a licensed veterinarian directly."
            ),
            "disclaimer_and_withdrawal": MANDATORY_DISCLAIMER,
        }

    if cls == "healthy":
        return {
            "confidence_gate_passed": True,
            "low_confidence_warning": False,
            "is_healthy": True,
            "confidence_pct": round(conf * 100, 2),
            "disease": "healthy",
            "detected_condition": "Healthy (No Disease Lesions Detected)",
            "triage_urgency": "HEALTHY — ROUTINE CARE",
            "needs_questionnaire": False,
            "questionnaire": None,
            "immediate_biosecurity": "Maintain routine quarantine for newly introduced cattle, clean housing, and vector/fly control.",
            "farmer_first_aid": [
                "Continue balanced nutrition, clean water, and daily visual checks of muzzle, hooves, skin, and udder.",
                "Monitor pre-stripping milk visually before attaching milking clusters.",
            ],
            "veterinary_prescription_protocol": [
                "No medication indicated. Keep routine vaccination and parasite prevention schedules up to date with your veterinarian."
            ],
            "clinical_rationale": [
                {
                    "trigger": "Ensemble Prediction = Healthy (>= 75%)",
                    "protocol": "Routine Preventive Herd Care",
                    "why": (
                        "All clinical indicators from the image align with healthy tissue; avoiding unnecessary "
                        "antibiotics prevents antimicrobial resistance and avoids unneeded milk/meat withdrawal."
                    ),
                }
            ],
            "disclaimer_and_withdrawal": MANDATORY_DISCLAIMER,
        }

    if cls not in DISEASE_QUESTIONNAIRES:
        return {
            "confidence_gate_passed": False,
            "low_confidence_warning": True,
            "confidence_pct": round(conf * 100, 2),
            "disease": cls,
            "detected_condition": cls,
            "triage_urgency": "UNKNOWN CLASS — CONSULT VET",
            "needs_questionnaire": False,
            "questionnaire": None,
            "low_confidence_message": "Unrecognized condition class. Please consult a licensed veterinarian directly.",
            "disclaimer_and_withdrawal": MANDATORY_DISCLAIMER,
        }

    q_meta = DISEASE_QUESTIONNAIRES[cls]
    if answers is None:
        return {
            "confidence_gate_passed": True,
            "low_confidence_warning": False,
            "is_healthy": False,
            "confidence_pct": round(conf * 100, 2),
            "disease": cls,
            "detected_condition": q_meta["label"],
            "visual_trigger": q_meta["visual_trigger"],
            "triage_urgency": "AWAITING TRIAGE Q&A",
            "needs_questionnaire": True,
            "questionnaire": q_meta,
            "immediate_biosecurity": q_meta["baseline_biosecurity"],
            "disclaimer_and_withdrawal": MANDATORY_DISCLAIMER,
        }

    norm_answers = {str(k).strip().lower(): str(v).strip().lower() for k, v in answers.items()}
    if cls == "foot_mouth":
        evaluated = _evaluate_fmd(norm_answers)
    elif cls == "lumpy_skin":
        evaluated = _evaluate_lsd(norm_answers)
    else:
        evaluated = _evaluate_mastitis(norm_answers)

    return {
        "confidence_gate_passed": True,
        "low_confidence_warning": False,
        "is_healthy": False,
        "confidence_pct": round(conf * 100, 2),
        "disease": cls,
        "detected_condition": q_meta["label"],
        "visual_trigger": q_meta["visual_trigger"],
        "needs_questionnaire": False,
        "questionnaire": q_meta,
        "answers_submitted": norm_answers,
        **evaluated,
        "disclaimer_and_withdrawal": MANDATORY_DISCLAIMER,
    }


def log_triage_event(record: dict[str, Any]) -> dict[str, Any]:
    """Append a completed triage Q&A submission to triage_audit.jsonl."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    with TRIAGE_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
