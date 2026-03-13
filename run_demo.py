"""""
run_demo.py

Beginner launcher for the local speech-to-text and translation demo.

Why this file exists:
- So users do not need to remember multiple terminal commands
- So beginners can choose what to run from a simple menu
- So the local translation server can be started automatically when needed

Menu:
1 = Transcribe only
2 = Transcribe + translate
3 = Exit
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import requests


PROJECT_DIR = Path(__file__).resolve().parent
HEALTH_URL = "http://127.0.0.1:8000/health"


def is_server_running() -> bool:
    """Check whether the local translation server is already running."""
    try:
        response = requests.get(HEALTH_URL, timeout=1.5)
        return response.status_code == 200
    except Exception:
        return False


def start_server() -> subprocess.Popen:
    """
    Start the local translation server in the background.

    Returns:
        A subprocess object for the server process
    """
    process = subprocess.Popen(
        [sys.executable, "willow_translate_proxy_local.py"],
        cwd=str(PROJECT_DIR),
    )

    # Wait briefly until the server is ready
    for _ in range(30):
        if is_server_running():
            return process
        time.sleep(1)

    # If we reach here, the server did not start correctly
    process.terminate()
    raise RuntimeError("Could not start the local translation server.")


def stop_server(process: subprocess.Popen) -> None:
    """Stop the background server process cleanly."""
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def ask_duration() -> int:
    """
    Ask the user for a recording duration between 5 and 20 seconds.

    Returns:
        Valid integer duration
    """
    while True:
        value = input("Enter recording duration in seconds (5 to 20): ").strip()
        try:
            seconds = int(value)
            if 5 <= seconds <= 20:
                return seconds
        except ValueError:
            pass
        print("Invalid input. Please enter a whole number between 5 and 20.")


def ask_language_mode() -> list[str]:
    """
    Ask the user whether they want auto-detect or a forced language.

    Returns:
        Extra command-line arguments to pass into transcribe_only.py
    """
    print("\nChoose language mode:")
    print("1 = Auto-detect")
    print("2 = Force German (de)")
    print("3 = Force English (en)")
    print("4 = Force Swedish (sv)")

    while True:
        choice = input("Enter your choice: ").strip()
        if choice == "1":
            return []
        if choice == "2":
            return ["--language", "de"]
        if choice == "3":
            return ["--language", "en"]
        if choice == "4":
            return ["--language", "sv"]
        print("Invalid choice. Please enter 1, 2, 3, or 4.")


def run_transcribe_only() -> None:
    """Run the speech-to-text only script."""
    seconds = ask_duration()
    extra_args = ask_language_mode()

    command = [sys.executable, "transcribe_only.py", "--seconds", str(seconds)] + extra_args
    subprocess.run(command, cwd=str(PROJECT_DIR), check=False)


def run_transcribe_translate() -> None:
    """
    Run the full speech-to-text + translation demo.

    Logic:
    - If the server is already running, reuse it
    - Otherwise start it automatically
    - Run main1st.py
    - Stop the server afterwards only if this launcher started it
    """
    seconds = ask_duration()

    server_process = None
    started_here = False

    try:
        if not is_server_running():
            print("\nStarting local translation server...")
            server_process = start_server()
            started_here = True
            print("Local translation server is ready.\n")
        else:
            print("\nLocal translation server is already running.\n")

        command = [sys.executable, "main1st.py", "--seconds", str(seconds)]
        subprocess.run(command, cwd=str(PROJECT_DIR), check=False)

    finally:
        if started_here and server_process is not None:
            print("\nStopping local translation server...")
            stop_server(server_process)


def main() -> None:
    """Display the menu and run the chosen option."""
    while True:
        print("\n" + "=" * 60)
        print("LOCAL SPEECH DEMO")
        print("1 = Transcribe only")
        print("2 = Transcribe + translate")
        print("3 = Exit")
        print("=" * 60)

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            run_transcribe_only()
        elif choice == "2":
            run_transcribe_translate()
        elif choice == "3":
            print("Exiting.")
            break
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()

# python3 run_demo.py