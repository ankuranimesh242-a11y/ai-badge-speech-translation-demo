"""
main1st.py

Purpose:
- Record a short speech sample from the microphone
- Save it as a WAV file
- Send it to the local translation server
- Print the transcript, translation, detected language, and latency

Project role:
This file is the local client in the full prototype.

Flow:
microphone -> WAV file -> local server -> transcript + translation -> terminal output

Note:
The speech-to-text part is real and local.
The translation part is still a simple demo layer.
"""

from __future__ import annotations

import argparse
import string
import wave
from pathlib import Path

import requests
import sounddevice as sd


# ---------------------------------------------------------------------
# Project paths and configuration
# ---------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WAV_PATH = SCRIPT_DIR / "last_recording.wav"

# Local endpoint for the translation server
WILLOW_URL = "http://127.0.0.1:8000/api/willow"

# Audio recording settings
SAMPLE_RATE = 16000
CHANNELS = 1
DEFAULT_SECONDS = 6


# ---------------------------------------------------------------------
# Demo translation dictionary
# ---------------------------------------------------------------------
# This is a simple fallback mapping for a few German phrases.
# It does NOT provide full translation for all sentences.
GERMAN_TO_ENGLISH_DEMO = {
    "ich spreche kein englisch oder schwedisch": "I do not speak English or Swedish.",
    "was sagen sie": "What are you saying?",
    "ich verstehe nicht": "I do not understand.",
    "bitte sprechen sie langsamer": "Please speak more slowly.",
}


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def normalize_text(text: str) -> str:
    """
    Normalize text so matching is easier.

    What it does:
    - converts text to lowercase
    - removes punctuation
    - removes extra spaces
    """
    if not text:
        return ""

    text = text.lower().strip()
    text = text.translate(str.maketrans("", "", string.punctuation))
    text = " ".join(text.split())
    return text


def local_demo_translate(text: str) -> str:
    """
    Provide a simple fallback English translation for a few known phrases.

    If the phrase is not in the demo dictionary, return a placeholder string.
    """
    normalized = normalize_text(text)
    if normalized in GERMAN_TO_ENGLISH_DEMO:
        return GERMAN_TO_ENGLISH_DEMO[normalized]
    return f"[en] {text}" if text else "[No transcript available]"


def record_audio_to_wav(
    output_path: str,
    seconds: int,
    sample_rate: int = SAMPLE_RATE,
    channels: int = CHANNELS,
) -> str:
    """
    Record microphone audio and save it as a WAV file.

    Args:
        output_path: File path for the WAV file
        seconds: How long to record
        sample_rate: Audio sample rate
        channels: Number of channels

    Returns:
        The saved WAV file path
    """
    print(f"\nRecording for {seconds} second(s)... Speak now.")
    audio = sd.rec(
        int(seconds * sample_rate),
        samplerate=sample_rate,
        channels=channels,
        dtype="int16",
    )
    sd.wait()
    print("Recording finished.")

    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)  # int16 = 2 bytes
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())

    return output_path


def send_wav_to_willow(wav_path: str) -> dict:
    """
    Send the WAV file to the local translation server.

    The server returns JSON with transcript + translation info.
    """
    with open(wav_path, "rb") as f:
        audio_bytes = f.read()

    headers = {
        "x-audio-codec": "wav",
        "x-audio-sample-rate": str(SAMPLE_RATE),
        "x-audio-bits": "16",
        "x-audio-channel": str(CHANNELS),
        "Content-Type": "application/octet-stream",
    }

    print(f"\nSending audio to Willow endpoint: {WILLOW_URL}")
    response = requests.post(WILLOW_URL, data=audio_bytes, headers=headers, timeout=120)

    if response.status_code != 200:
        raise RuntimeError(
            f"Willow request failed with status {response.status_code}: {response.text}"
        )

    return response.json()


def extract_transcript(server_json: dict) -> str:
    """Extract the transcript text from server JSON."""
    return server_json.get("text", "").strip()


def extract_translation(server_json: dict, transcript: str) -> str:
    """
    Extract the translation from server JSON.

    If none exists, use the local demo translation fallback.
    """
    server_translation = server_json.get("translation", "")
    if server_translation:
        return server_translation.strip()

    return local_demo_translate(transcript)


# ---------------------------------------------------------------------
# Command-line argument parser
# ---------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Record speech, send it to the local server, and print transcript + translation."
    )
    parser.add_argument(
        "--seconds",
        type=int,
        default=DEFAULT_SECONDS,
        help=f"Recording duration in seconds (default: {DEFAULT_SECONDS})",
    )
    parser.add_argument(
        "--wav",
        type=str,
        default=None,
        help="Optional existing WAV file to send instead of recording fresh audio",
    )
    return parser


# ---------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------

def main() -> None:
    args = build_arg_parser().parse_args()

    print("Press ENTER to start recording your test sentence.")
    print("Example German sentence: Ich spreche kein Englisch oder Schwedisch.\n")

    if args.wav:
        wav_path = args.wav
        print(f"Using existing WAV file: {Path(wav_path).resolve()}")
    else:
        input()
        wav_path = record_audio_to_wav(str(DEFAULT_WAV_PATH), args.seconds)
        print(f"Saved audio to: {Path(wav_path).resolve()}")

    try:
        server_json = send_wav_to_willow(wav_path)
    except Exception as e:
        print(f"\nERROR: {e}")
        return

    transcript = extract_transcript(server_json)
    translation = extract_translation(server_json, transcript)
    detected_language = server_json.get("language", "unknown")
    latency_ms = server_json.get("latency_ms", "unknown")

    print("\n" + "=" * 60)
    print("TRANSCRIPT")
    print(transcript if transcript else "[No transcript available]")
    print("-" * 60)
    print("ENGLISH TRANSLATION")
    print(translation if translation else "[No translation available]")
    print("-" * 60)
    print(f"Detected language: {detected_language}")
    print(f"Server latency: {latency_ms} ms")
    print("=" * 60)


if __name__ == "__main__":
    main()