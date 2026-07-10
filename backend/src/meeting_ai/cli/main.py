import sys
import time

from meeting_ai.config import Config
from meeting_ai.controllers.meeting_controller import MeetingController as BaseMeetingController
from meeting_ai.controllers.maintenance_controller import MaintenanceController
from meeting_ai.services import maintenance_service
from meeting_ai.services.device_service import render_audio_devices
from meeting_ai.shared.log.logger import logger
from meeting_ai.cli.menu import print_menu
from meeting_ai.cli.prompts import prompt_language_selection, prompt_audio_file_for_script, prompt_transcript_session_for_script
from meeting_ai.cli.scripts import (
    build_script_command as _scripts_build_script_command,
    build_subprocess_env,
    prompt_and_run_scripts,
    _print_command_result,
)


maintenance_controller = MaintenanceController()


class MeetingRecorder(BaseMeetingController):
    """CLI compatibility facade over the shared meeting controller."""

    config_provider = Config


def build_default_session_name():
    """Build a default transcript folder name from current full timestamp."""
    return maintenance_controller.build_default_session_name()


def get_project_root():
    """Resolve workspace root from this file location."""
    return maintenance_controller.get_project_root()


def list_available_scripts():
    """Return executable Python utility scripts in scripts/ folder."""
    return maintenance_controller.list_available_scripts()


def list_transcript_sessions():
    """List transcript session directories, newest first."""
    return maintenance_controller.list_transcript_sessions()


def detect_script_input_mode(script_path):
    """Infer whether the script expects a session directory argument."""
    return maintenance_controller.detect_script_input_mode(script_path)


def list_audio_files_for_script(max_items=50):
    """Return candidate audio files in project root, newest first."""
    return maintenance_controller.list_audio_files_for_script(max_items=max_items)


# These are re-exported from prompts module for mockability in tests
# (Already imported at the top from meeting_ai.cli.prompts)


def build_script_command(script_path):
    """Build command for script with support for mocking detection and prompt functions.

    This uses the mockable functions from this module
    (detect_script_input_mode, prompt_audio_file_for_script, prompt_transcript_session_for_script).
    """
    command = [sys.executable, str(script_path)]
    input_mode = detect_script_input_mode(script_path)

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


def run_all_tests():
    """Run the complete test suite in tests/ folder."""
    logger.info("Running all tests in tests/ ...")
    result = maintenance_controller.run_all_tests()
    _print_command_result(result)

    if result['success']:
        logger.info(f"All tests passed ({result.get('runner', 'unknown')}).")
    else:
        logger.error(
            "Test run finished with failures "
            f"(runner={result.get('runner', 'unknown')}, exit code {result.get('returncode')})."
        )


def main():
    """Main CLI entry point"""
    logger.info("Meeting AI CLI starting...")

    try:
        whisper_model = Config.get('whisper.model', 'base.en')
        whisper_language = Config.get('whisper.language', 'en')
        app = MeetingRecorder(model=whisper_model, language=whisper_language, use_system_audio=True)

        while True:
            try:
                print_menu(language_mode=app.language_mode)
                choice = input("Select option (1-6): ").strip()

                if choice == '1':
                    default_session_name = build_default_session_name()
                    session_name = input(
                        f"Enter session name (or press Enter for default: {default_session_name}): "
                    ).strip()
                    if not session_name:
                        session_name = default_session_name
                    app.start_recording(session_name=session_name)

                elif choice == '2':
                    print(render_audio_devices(app.list_audio_devices()))

                elif choice == '3':
                    language = prompt_language_selection(app.language_mode)
                    app.set_language_mode(language)

                elif choice == '4':
                    prompt_and_run_scripts(list_available_scripts)

                elif choice == '5':
                    run_all_tests()

                elif choice == '6':
                    logger.info("Exiting Meeting AI CLI")
                    break

                else:
                    print("Invalid option. Please try again.")

            except KeyboardInterrupt:
                print("\n")
                logger.info("Returning to menu...")
            except EOFError:
                logger.info("EOF detected, exiting...")
                break
            except Exception as exc:
                logger.error(f"Error in menu loop: {exc}")
                print("An error occurred. Returning to menu...")

    except KeyboardInterrupt:
        logger.info("\nExiting...")
    except Exception as exc:
        logger.error(f"Fatal error: {exc}")
        sys.exit(1)
    finally:
        logger.debug("Waiting for audio resources to clean up...")
        time.sleep(0.5)




if __name__ == '__main__':
    main()
