"""CLI script execution helpers."""

import sys

from meeting_ai.services import maintenance_service
from meeting_ai.shared.log.logger import logger

from meeting_ai.cli.prompts import (
    prompt_audio_file_for_script,
    prompt_transcript_session_for_script,
)


def _print_command_result(result):
    stdout = result.get('stdout') or ''
    stderr = result.get('stderr') or ''
    if stdout:
        print(stdout, end='' if stdout.endswith('\n') else '\n')
    if stderr:
        print(stderr, end='' if stderr.endswith('\n') else '\n', file=sys.stderr)


def build_script_command(script_path):
    """Build command for script, prompting for required session-dir style input."""
    command = [sys.executable, str(script_path)]
    input_mode = maintenance_service.detect_script_input_mode(script_path)

    if not input_mode:
        return command

    if input_mode == 'session_dir_flag':
        selected_session = prompt_transcript_session_for_script(script_path)
        if selected_session is None:
            return None
        command.extend(['--session-dir', str(selected_session)])
    elif input_mode == 'session_dir_positional':
        selected_session = prompt_transcript_session_for_script(script_path)
        if selected_session is None:
            return None
        command.append(str(selected_session))
    elif input_mode == 'audio_input_flag':
        selected_audio = prompt_audio_file_for_script(script_path)
        if selected_audio is None:
            return None
        command.extend(['--input', str(selected_audio)])

    return command


def execute_script(script_path):
    """Execute one script and stream output to terminal."""
    command = build_script_command(script_path)
    if command is None:
        logger.info(f"Cancelled execution of script: {script_path.name}")
        return

    logger.info(f"Running script: {script_path.name}")
    result = maintenance_service.run_subprocess(command, cwd=maintenance_service.get_project_root())
    _print_command_result(result)

    if result['returncode'] == 0:
        logger.info(f"Script finished successfully: {script_path.name}")
    else:
        logger.error(f"Script failed ({result['returncode']}): {script_path.name}")


def prompt_and_run_scripts(list_available_scripts):
    """Show script selection menu and run selected script(s)."""
    scripts = list_available_scripts()
    if not scripts:
        logger.warning("No scripts found in scripts/ directory.")
        return

    while True:
        print("\nAvailable scripts:")
        for index, script in enumerate(scripts, start=1):
            print(f"{index}. {script.name}")
        print("A. Run all scripts")
        print("B. Back to main menu")

        choice = input("Select script to run: ").strip().lower()

        if choice == 'b':
            return
        if choice == 'a':
            for script in scripts:
                execute_script(script)
            return
        if choice.isdigit():
            selected_index = int(choice) - 1
            if 0 <= selected_index < len(scripts):
                execute_script(scripts[selected_index])
                return

        print("Invalid option. Please try again.")


def build_subprocess_env():
    return maintenance_service.build_subprocess_env()


