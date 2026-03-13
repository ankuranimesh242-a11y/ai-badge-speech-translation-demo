# Local Speech-to-Text and Translation Demo

This is a small local prototype for the Human-Centered AI police badge idea.

It shows a simple pipeline:

speech -> text -> translation

The speech-to-text part runs locally using `faster-whisper`.
The translation part runs locally using `Argos Translate`.
The system is designed as a simple proof of concept for how a badge or paired device could help an officer understand foreign speech in real time.

## Files in this mini-project

### `transcribe_only.py`
Records audio from the microphone and converts it into text locally using `faster-whisper`.

Use this when you only want to test speech-to-text.

### `main1st.py`
Records audio, sends it to a local server, receives transcript + translation, and prints the result.

Use this when you want the full demo:
- speech recording
- speech-to-text
- local translation output

### `willow_translate_proxy_local.py`
Local server used by `main1st.py`.

It:
- receives audio
- runs local speech-to-text using `faster-whisper`
- runs local translation using `Argos Translate`
- returns transcript + detected language + translation

### `run_demo.py`
Beginner launcher.

It gives a small menu so you do not need to remember all terminal commands.

## Install required packages

Run this once in Terminal:

```bash
python3 -m pip install requests numpy sounddevice fastapi uvicorn faster-whisper argostranslate