import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent

COW_DETECTION_PROMPT = (
    "Inspect this farm camera image. Determine if a cow or ANY visible part of a cow "
    "(full body, head, nose/muzzle, mouth, leg, foot/hoof, tail, udder, back, or skin) is present. "
    "Rules for the JSON fields:\n"
    "- has_cow: true if a full cow OR any cow part is visible, else false.\n"
    "- detected_part: true if ONLY a partial body part is visible (not the whole cow), else false.\n"
    "- OnlyCowNoseDetected: true ONLY if a close-up of the cow's nose/muzzle is visible without the rest of the body.\n"
    "- OnlyCowFootDetected: true ONLY if a close-up of the cow's foot/hoof is visible without the rest of the body.\n"
    "- has_person: true if a human/person is also visible in the image, else false.\n\n"
    "Return ONLY raw, valid JSON with no markdown formatting or backticks:\n"
    '{"has_cow": true/false, "detected_part": true/false, '
    '"OnlyCowNoseDetected": true/false, "OnlyCowFootDetected": true/false, '
    '"has_person": true/false, "reason": "string"}'
)


def _load_env_vars() -> dict[str, str]:
    """Load key=value pairs from .env files (workspace fallbacks) and os.environ."""
    env: dict[str, str] = {}
    candidates = [
        ROOT_DIR / "my-voice-agent" / ".env",
        ROOT_DIR / "2nd agent" / ".env",
        ROOT_DIR / ".env",
        APP_DIR / ".env",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in os.environ.items():
        env[k] = v
    return env


def _parse_llm_json(text: str) -> dict[str, Any]:
    """Extract and normalize JSON fields from the LLM response."""
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(0)
    data = json.loads(cleaned)
    return {
        "has_cow": bool(data.get("has_cow", False)),
        "detected_part": bool(data.get("detected_part", False)),
        "OnlyCowNoseDetected": bool(data.get("OnlyCowNoseDetected", False)),
        "OnlyCowFootDetected": bool(data.get("OnlyCowFootDetected", False)),
        "has_person": bool(data.get("has_person", False)),
        "reason": str(data.get("reason", "")),
    }


def _call_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    b64_image: str,
    mime_type: str,
) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 300,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": COW_DETECTION_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64_image}"},
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    return _parse_llm_json(content)


def _call_gemini_rest(api_key: str, model: str, b64_image: str, mime_type: str) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": COW_DETECTION_PROMPT},
                    {"inline_data": {"mime_type": mime_type, "data": b64_image}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["candidates"][0]["content"]["parts"][0]["text"]
    return _parse_llm_json(content)


def _offline_fallback(reason: str) -> dict[str, Any]:
    """Return a non-blocking local fallback when Vision LLM pre-check is unavailable."""
    return {
        "has_cow": True,
        "detected_part": False,
        "OnlyCowNoseDetected": False,
        "OnlyCowFootDetected": False,
        "has_person": False,
        "llm_skipped": True,
        "reason": reason,
    }


def detect_cow_with_llm(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict[str, Any]:
    """Detect cow and cow body parts using the configured Vision LLM, or fall back cleanly offline."""
    env = _load_env_vars()
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    # 1. Explicit OpenAI-compatible config (e.g. Coarena / OpenAI / custom)
    llm_key = env.get("LLM_API_KEY") or env.get("COARENA_API_KEY")
    llm_base = env.get("LLM_BASE_URL") or env.get("COARENA_BASE_URL")
    llm_model = env.get("LLM_MODEL") or env.get("COARENA_MODEL")
    if llm_key and llm_base:
        try:
            return _call_openai_compatible(
                llm_base, llm_key, llm_model or "deepseek-v4-1-flash-1017", b64_image, mime_type
            )
        except Exception as exc:
            return _offline_fallback(
                f"Offline/local fallback: Vision LLM request failed ({exc}); using D1 quality gate + 4-CNN ensemble."
            )

    # 2. OpenRouter key (from 2nd agent/.env or environment)
    or_key = env.get("OPENROUTER_API_KEY")
    if or_key:
        try:
            return _call_openai_compatible(
                "https://openrouter.ai/api/v1",
                or_key,
                llm_model or "openai/gpt-4o-mini",
                b64_image,
                mime_type,
            )
        except Exception as or_exc:
            google_key = env.get("GOOGLE_API_KEY")
            if not google_key:
                return _offline_fallback(
                    f"Offline/local fallback: OpenRouter request failed ({or_exc}); using D1 quality gate + 4-CNN ensemble."
                )

    # 3. Google Gemini API key fallback
    google_key = env.get("GOOGLE_API_KEY")
    if google_key:
        try:
            return _call_gemini_rest(google_key, "gemini-2.0-flash", b64_image, mime_type)
        except Exception as exc:
            return _offline_fallback(
                f"Offline/local fallback: Gemini request failed ({exc}); using D1 quality gate + 4-CNN ensemble."
            )

    return _offline_fallback(
        "Offline/local mode: Vision LLM API key not configured; using local OpenCV D1 quality gate and 4-CNN ensemble."
    )
