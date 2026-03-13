"""
transcribe_only.py

Purpose:
- Record speech from the microphone
- Save it as a WAV file
- Transcribe it locally using faster-whisper
- Print the transcript and detected language

Project role:
This file is the simplest speech-to-text tester in the project.

Use this file when:
- you only want to test transcription
- you want to test different languages
- you do not need translation
"""

from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import sounddevice as sd
from faster_whisper import WhisperModel


# ---------------------------------------------------------------------
# Project paths and default settings
# ---------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_WAV = SCRIPT_DIR / "stt_test_recording.wav"

DEFAULT_SAMPLE_RATE = 16000
DEFAULT_CHANNELS = 1
DEFAULT_SECONDS = 6
DEFAULT_MODEL = "small"


# ---------------------------------------------------------------------
# Audio recording
# ---------------------------------------------------------------------

def record_audio_to_wav(
    output_path: str,
    seconds: int,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = DEFAULT_CHANNELS,
) -> str:
    """
    Record microphone audio and save it as a WAV file.

    Args:
        output_path: Path to save the recording
        seconds: Recording duration in seconds
        sample_rate: Audio sample rate
        channels: Number of channels

    Returns:
        Path to the saved WAV file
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


# ---------------------------------------------------------------------
# Local transcription
# ---------------------------------------------------------------------

def transcribe_wav(
    wav_path: str,
    model_name: str = DEFAULT_MODEL,
    language: str | None = None,
) -> tuple[str, str]:
    """
    Run local speech-to-text using faster-whisper.

    Args:
        wav_path: Path to the WAV file
        model_name: Whisper model size such as tiny/base/small/medium
        language: Optional forced language code such as de, en, sv, hi

    Returns:
        (transcript_text, detected_language)
    """
    print(f"\nLoading Whisper model: {model_name}")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    print("Transcribing audio locally...")
    if language:
        segments, info = model.transcribe(
            wav_path,
            beam_size=5,
            language=language,
            task="transcribe",
        )
    else:
        segments, info = model.transcribe(
            wav_path,
            beam_size=5,
            task="transcribe",
        )

    transcript = " ".join(segment.text.strip() for segment in segments).strip()
    detected_language = getattr(info, "language", "unknown")

    return transcript, detected_language


# ---------------------------------------------------------------------
# Command-line arguments
# ---------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Record speech and transcribe it locally using faster-whisper."
    )
    parser.add_argument(
        "--seconds",
        type=int,
        default=DEFAULT_SECONDS,
        help=f"How many seconds to record (default: {DEFAULT_SECONDS})",
    )
    parser.add_argument(
        "--language",
        type=str,
        default=None,
        help="Optional language code to force transcription, e.g. de, en, sv, hi",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Whisper model size to use (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--wav",
        type=str,
        default=str(DEFAULT_OUTPUT_WAV),
        help=f"Path to save the recording (default: {DEFAULT_OUTPUT_WAV.name})",
    )
    return parser


# ---------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------

def main() -> None:
    args = build_arg_parser().parse_args()

    print("Press ENTER to start recording.")
    if args.language:
        print(f"Forced language: {args.language}")
    else:
        print("Language mode: auto-detect")

    input()

    wav_path = record_audio_to_wav(args.wav, args.seconds)
    print(f"Saved audio to: {Path(wav_path).resolve()}")

    transcript, detected_language = transcribe_wav(
        wav_path=wav_path,
        model_name=args.model,
        language=args.language,
    )

    print("\n" + "=" * 60)
    print("TRANSCRIPT")
    print(transcript if transcript else "[No speech detected]")
    print("-" * 60)
    print(f"Detected language: {detected_language}")
    print("=" * 60)

    if not transcript:
        sys.exit(1)


if __name__ == "__main__":
    main()