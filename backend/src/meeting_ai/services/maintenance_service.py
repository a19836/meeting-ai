from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from meeting_ai.shared.log.logger import logger


def build_default_session_name():
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def get_project_root():
    current_file = Path(__file__).resolve()
    for parent in current_file.parents:
        if (parent / 'pyproject.toml').exists() and (parent / 'src').exists():
            return parent
    return current_file.parents[3]


def list_available_scripts():
    scripts_dir = get_project_root() / 'scripts'
    if not scripts_dir.exists():
        return []

    return sorted(
        path for path in scripts_dir.glob('*.py')
        if path.is_file() and not path.name.startswith('_')
    )


def list_transcript_sessions():
    transcripts_dir = get_transcripts_root()
    if not transcripts_dir.exists():
        return []

    sessions = [path for path in transcripts_dir.iterdir() if path.is_dir()]
    return sorted(sessions, key=lambda item: item.stat().st_mtime, reverse=True)


def get_transcripts_root():
    return get_project_root().parent / 'transcripts'


def _ensure_within_root(root: Path, candidate: Path):
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve()

    try:
        candidate_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError('Requested transcript path is outside the transcripts directory') from exc

    return candidate_resolved


def resolve_transcript_session(session_name):
    transcripts_root = get_transcripts_root()
    session_dir = _ensure_within_root(transcripts_root, transcripts_root / session_name)
    if not session_dir.exists() or not session_dir.is_dir():
        raise FileNotFoundError(f'Transcript session not found: {session_name}')
    return session_dir


def list_transcript_session_entries(session_name, prefix=''):
    session_dir = resolve_transcript_session(session_name)
    browse_dir = _ensure_within_root(session_dir, session_dir / (prefix or ''))
    if not browse_dir.exists() or not browse_dir.is_dir():
        raise FileNotFoundError(f'Transcript folder not found: {prefix or session_name}')

    entries = []
    for path in browse_dir.iterdir():
        relative_path = path.relative_to(session_dir).as_posix()
        entries.append(
            {
                'name': path.name,
                'relative_path': relative_path,
                'is_dir': path.is_dir(),
                'size': None if path.is_dir() else path.stat().st_size,
                'modified_at': datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
            }
        )

    return sorted(entries, key=lambda item: (not item['is_dir'], item['name'].lower()))


def resolve_transcript_session_file(session_name, relative_path):
    session_dir = resolve_transcript_session(session_name)
    file_path = _ensure_within_root(session_dir, session_dir / relative_path)
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f'Transcript file not found: {relative_path}')
    return file_path


def detect_script_input_mode(script_path):
    try:
        source = Path(script_path).read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return None

    normalized = source.lower()

    if "add_argument('--session-dir'" in normalized:
        return 'session_dir_flag'

    if "add_argument('--input'" in normalized:
        return 'audio_input_flag'

    positional_markers = (
        "add_argument('session_dir'",
        'sys.argv[1]',
    )
    if any(marker in normalized for marker in positional_markers) and 'session_dir' in normalized:
        return 'session_dir_positional'

    return None


def list_audio_files_for_script(max_items=50):
    project_root = get_project_root()
    audio_extensions = {'.wav', '.mp3', '.m4a', '.flac', '.ogg', '.aac', '.webm', '.mp4', '.mkv'}
    ignored_dirs = {'venv', '__pycache__', '.git'}

    candidates = []
    for path in project_root.rglob('*'):
        if not path.is_file():
            continue
        if path.suffix.lower() not in audio_extensions:
            continue
        if any(part in ignored_dirs for part in path.parts):
            continue
        candidates.append(path)

    candidates.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return candidates[:max_items]


def build_subprocess_env():
    env = os.environ.copy()
    project_root = str(get_project_root())
    current_pythonpath = env.get('PYTHONPATH', '')
    env['PYTHONPATH'] = f"{project_root}:{current_pythonpath}" if current_pythonpath else project_root
    return env


def build_script_command(script_path, session_dir=None, input_file=None):
    script_path = Path(script_path)
    command = [sys.executable, str(script_path)]
    input_mode = detect_script_input_mode(script_path)

    if input_mode == 'session_dir_flag':
        if not session_dir:
            raise ValueError(f"Script {script_path.name} requires --session-dir")
        command.extend(['--session-dir', str(session_dir)])
    elif input_mode == 'session_dir_positional':
        if not session_dir:
            raise ValueError(f"Script {script_path.name} requires a session directory argument")
        command.append(str(session_dir))
    elif input_mode == 'audio_input_flag':
        if not input_file:
            raise ValueError(f"Script {script_path.name} requires --input")
        command.extend(['--input', str(input_file)])

    return command


def run_subprocess(command, cwd=None):
    result = subprocess.run(
        command,
        cwd=str(cwd or get_project_root()),
        env=build_subprocess_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        'command': [str(part) for part in command],
        'returncode': int(result.returncode),
        'stdout': result.stdout or '',
        'stderr': result.stderr or '',
        'success': result.returncode == 0,
    }


def execute_script(script_path, session_dir=None, input_file=None):
    command = build_script_command(script_path, session_dir=session_dir, input_file=input_file)
    logger.info(f"Running script: {Path(script_path).name}")
    return run_subprocess(command)


def run_all_scripts(session_dir=None, input_file=None, skip_missing_inputs=True):
    results = []
    for script in list_available_scripts():
        try:
            result = execute_script(script, session_dir=session_dir, input_file=input_file)
        except ValueError as exc:
            if not skip_missing_inputs:
                raise
            result = {
                'command': [sys.executable, str(script)],
                'returncode': None,
                'stdout': '',
                'stderr': '',
                'success': False,
                'skipped': True,
                'reason': str(exc),
            }
        result['script_name'] = script.name
        results.append(result)
    return results


def run_all_tests():
    runner_name = 'pytest'
    command = [sys.executable, '-m', 'pytest', 'tests']

    if importlib.util.find_spec('pytest') is None:
        runner_name = 'unittest'
        logger.warning(
            "pytest is not installed in the current environment. "
            "Falling back to unittest discovery. "
            "Install pytest for full compatibility: pip install pytest"
        )
        command = [
            sys.executable,
            '-m',
            'unittest',
            'discover',
            '-s',
            'tests',
            '-p',
            'test_*.py',
        ]

    result = run_subprocess(command)
    result['runner'] = runner_name
    return result


