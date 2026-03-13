"""
willow_translate_proxy_local.py

Purpose:
- Run a local HTTP server for the translation prototype
- Receive audio from main1st.py
- Transcribe the audio locally with faster-whisper
- Return transcript + detected language + translation

Project role:
This file acts like the local backend server in the prototype.

Flow:
main1st.py sends audio -> this server transcribes -> translates -> returns JSON

Important:
- Speech-to-text is real and local
- Translation will use Argos Translate if installed
- If Argos is unavailable, it falls back to the old demo mapping
"""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from faster_whisper import WhisperModel

# Optional Argos Translate import
ARGOS_AVAILABLE = False
try:
    from argostranslate import translate as argos_translate
    ARGOS_AVAILABLE = True
except Exception:
    ARGOS_AVAILABLE = False


# ---------------------------------------------------------------------
# Environment-based settings
# ---------------------------------------------------------------------

MODEL_SIZE = os.getenv("WHISPER_MODEL", "small")
TARGET_LANG = os.getenv("TARGET_LANG", "en")
SOURCE_LANG = os.getenv("SOURCE_LANG", "").strip() or None


# ---------------------------------------------------------------------
# FastAPI app and model loading
# ---------------------------------------------------------------------

app = FastAPI(title="Local Willow-Style Translation Proxy")
model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")


# ---------------------------------------------------------------------
# Demo translation dictionary (fallback only)
# ---------------------------------------------------------------------

GERMAN_TO_ENGLISH_DEMO = {
    "ich spreche kein englisch oder schwedisch": "I do not speak English or Swedish.",
    "was sagen sie": "What are you saying?",
    "ich verstehe nicht": "I do not understand.",
    "bitte sprechen sie langsamer": "Please speak more slowly.",
}


def normalize_text(text: str) -> str:
    """Normalize text to make matching easier."""
    import string

    if not text:
        return ""

    text = text.lower().strip()
    text = text.translate(str.maketrans("", "", string.punctuation))
    text = " ".join(text.split())
    return text


def demo_translate(text: str, target_lang: str = "en") -> str:
    """
    Old fallback translation.

    Used only if Argos is not available or translation fails.
    """
    normalized = normalize_text(text)

    if target_lang == "en" and normalized in GERMAN_TO_ENGLISH_DEMO:
        return GERMAN_TO_ENGLISH_DEMO[normalized]

    return f"[{target_lang}] {text}" if text else ""


def argos_translate_text(text: str, from_code: str, to_code: str) -> str:
    """
    Try local Argos Translate.

    Returns translated text if a matching installed package exists.
    Raises RuntimeError if no package is found.
    """
    if not ARGOS_AVAILABLE:
        raise RuntimeError("Argos Translate is not installed.")

    installed_languages = argos_translate.get_installed_languages()

    from_lang = next((lang for lang in installed_languages if lang.code == from_code), None)
    to_lang = next((lang for lang in installed_languages if lang.code == to_code), None)

    if from_lang is None or to_lang is None:
        raise RuntimeError(f"No installed Argos language pair for {from_code}->{to_code}")

    translation_obj = from_lang.get_translation(to_lang)
    if translation_obj is None:
        raise RuntimeError(f"No translation object found for {from_code}->{to_code}")

    return translation_obj.translate(text)


def translate_text(text: str, detected_language: str, target_lang: str) -> tuple[str, str]:
    """
    Main translation logic.

    Order:
    1. Try Argos local translation
    2. Fall back to old demo translation
    """
    if not text:
        return "", "none"

    try:
        translated = argos_translate_text(text, detected_language, target_lang)
        return translated, "argos"
    except Exception:
        fallback = demo_translate(text, target_lang)
        return fallback, "demo-fallback"


# ---------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------

@app.get("/health")
def health() -> dict:
    """Simple status route to verify the server is running."""
    return {
        "ok": True,
        "mode": "local-whisper",
        "model": MODEL_SIZE,
        "target_lang": TARGET_LANG,
        "source_lang": SOURCE_LANG or "auto",
        "argos_available": ARGOS_AVAILABLE,
    }


# ---------------------------------------------------------------------
# Main speech-to-text + translation endpoint
# ---------------------------------------------------------------------

@app.post("/api/willow")
async def api_willow(request: Request):
    """
    Receive WAV audio bytes, transcribe them locally, and return JSON.
    """
    start_time = time.time()
    audio_bytes = await request.body()

    if not audio_bytes:
        return JSONResponse(
            status_code=400,
            content={"error": "no audio received"},
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(audio_bytes)
            temp_path = tmp.name

        # Speech-to-text
        if SOURCE_LANG:
            segments, info = model.transcribe(
                temp_path,
                beam_size=5,
                language=SOURCE_LANG,
                task="transcribe",
            )
        else:
            segments, info = model.transcribe(
                temp_path,
                beam_size=5,
                task="transcribe",
            )

        transcript = " ".join(segment.text.strip() for segment in segments).strip()
        detected_language = getattr(info, "language", "unknown")

        # Translation
        translation, translation_engine = translate_text(
            transcript,
            detected_language,
            TARGET_LANG,
        )

        latency_ms = int((time.time() - start_time) * 1000)

        return {
            "text": transcript,
            "language": detected_language,
            "translation": translation,
            "translation_engine": translation_engine,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "error": "local transcription/translation failed",
                "detail": str(e),
            },
        )

    finally:
        if temp_path:
            try:
                Path(temp_path).unlink(missing_ok=True)
            except Exception:
                pass


# ---------------------------------------------------------------------
# Run the local server
# ---------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)