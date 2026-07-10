"""CLI prompt helpers."""

from pathlib import Path

from meeting_ai.services import maintenance_service
from meeting_ai.shared.log.logger import logger


def prompt_language_selection(current_language='en'):
    """Prompt for language mode. Accepts ISO language codes and auto."""
    current = str(current_language or 'en').strip().lower()
    print("\nLanguage options:")
    print("- auto (detect from first spoken interventions)")
    print("- en, es, fr, de, it, pt, ja, ... (any supported Whisper language code)")
    choice = input(f"Language [{current}]: ").strip().lower()
    return choice or current


def list_audio_files_for_script(max_items=50):
    """Return candidate audio files in project root, newest first."""
    return maintenance_service.list_audio_files_for_script(max_items=max_items)


def list_transcript_sessions():
    """List transcript session directories, newest first."""
    return maintenance_service.list_transcript_sessions()


def get_project_root():
    """Resolve workspace root from this file location."""
    return maintenance_service.get_project_root()


def prompt_audio_file_for_script(script_path):
    """Ask user to choose an audio file for scripts that require --input."""
    audio_files = list_audio_files_for_script()
    if not audio_files:
        logger.warning(
            f"Script {script_path.name} needs an --input audio file, but no audio files were found in project folders."
        )

    while True:
        print(f"\n{script_path.name} needs an input audio file (--input).")
        if audio_files:
            print("Available audio files (newest first):")
            for index, audio_file in enumerate(audio_files, start=1):
                print(f"{index}. {audio_file.relative_to(get_project_root())}")
        else:
            print("No audio files found under project root.")

        print("M. Enter a file path manually")
        print("B. Back to scripts menu")

        choice = input("Select audio file: ").strip().lower()
        if choice == 'b':
            return None
        if choice == 'm':
            manual_path = input("Enter full audio file path: ").strip()
            if not manual_path:
                print("Path cannot be empty.")
                continue
            candidate = Path(manual_path).expanduser()
            if candidate.exists() and candidate.is_file():
                return candidate
            print("File does not exist. Please try again.")
            continue
        if choice.isdigit():
            selected_index = int(choice) - 1
            if 0 <= selected_index < len(audio_files):
                return audio_files[selected_index]

        print("Invalid option. Please try again.")


def prompt_transcript_session_for_script(script_path):
    """Ask user to pick one transcript session folder for script input."""
    sessions = list_transcript_sessions()
    if not sessions:
        logger.warning(
            f"Script {script_path.name} needs a transcript/session folder, but no folders were found in transcripts/."
        )
        return None

    while True:
        print(f"\n{script_path.name} needs a transcript/session folder.")
        print("Available transcript sessions:")
        for index, session in enumerate(sessions, start=1):
            print(f"{index}. {session.name}")
        print("B. Back to scripts menu")

        choice = input("Select transcript session: ").strip().lower()
        if choice == 'b':
            return None
        if choice.isdigit():
            selected_index = int(choice) - 1
            if 0 <= selected_index < len(sessions):
                return sessions[selected_index]

        print("Invalid option. Please try again.")

