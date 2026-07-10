import os
import sys
import importlib.util

# Suppress PulseAudio warnings and errors that can cause assertion failures
# during cleanup. These are benign and don't affect audio quality.
os.environ['PULSE_DEBUG'] = '0'
os.environ['LIBPULSE_DEBUG'] = '0'

from meeting_ai.config import Config
from meeting_ai.shared.log.logger import logger


def print_start_mode_menu():
    print("\n" + "=" * 60)
    print("Meeting AI Launcher")
    print("=" * 60)
    print("1. Command-line interface")
    print("2. Web server (FastAPI)")
    print("3. Exit")
    print("=" * 60)


def launch_web_server():
    if importlib.util.find_spec('fastapi') is None or importlib.util.find_spec('uvicorn') is None:
        logger.error(
            "Web mode requires FastAPI and Uvicorn. Install dependencies with: pip install -r requirements.txt"
        )
        return

    from meeting_ai.api.main import run as run_api_server

    default_host = str(Config.get('web.host', '0.0.0.0'))
    default_port = int(Config.get('web.port', 8000))

    host = input(f"Host [{default_host}]: ").strip() or default_host
    port_input = input(f"Port [{default_port}]: ").strip()
    try:
        port = int(port_input) if port_input else default_port
    except ValueError:
        logger.warning(f"Invalid port '{port_input}', using default {default_port}")
        port = default_port

    logger.info(f"Starting FastAPI server on http://{host}:{port}")
    run_api_server(host=host, port=port, reload=False)


def main():
    logger.info("Meeting AI starting...")

    while True:
        try:
            print_start_mode_menu()
            choice = input("Select mode (1-3): ").strip()

            if choice == '1':
                try:
                    from meeting_ai.cli.main import main as cli_main
                    cli_main()
                except ModuleNotFoundError as exc:
                    if exc.name == 'sounddevice':
                        logger.error(
                            "CLI mode requires the 'sounddevice' dependency. "
                            "Install backend requirements: pip install -r requirements.txt"
                        )
                        continue
                    raise
            elif choice == '2':
                launch_web_server()
            elif choice == '3':
                logger.info("Exiting Meeting AI")
                break
            else:
                print("Invalid option. Please try again.")
        except KeyboardInterrupt:
            print("\n")
            logger.info("Returning to launcher...")
        except EOFError:
            logger.info("EOF detected, exiting...")
            break


if __name__ == '__main__':
    main()
