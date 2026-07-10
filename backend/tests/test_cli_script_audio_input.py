#!/usr/bin/env python3
"""Tests for scripts menu audio input prompt wiring."""

from pathlib import Path
from unittest.mock import patch

from meeting_ai.cli import cli


def test_detect_script_input_mode_audio_flag(tmp_path):
    script_path = tmp_path / 'transcribe_file.py'
    script_path.write_text(
        """
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--input', required=True)
""",
        encoding='utf-8',
    )

    assert cli.detect_script_input_mode(script_path) == 'audio_input_flag'


def test_build_script_command_audio_input_flag():
    script_path = Path('/tmp/transcribe_file.py')
    selected_audio = Path('/tmp/sample.wav')

    with patch('meeting_ai.cli.main.detect_script_input_mode', return_value='audio_input_flag'):
        with patch('meeting_ai.cli.main.prompt_audio_file_for_script', return_value=selected_audio):
            command = cli.build_script_command(script_path)

    assert command == [
        cli.sys.executable,
        str(script_path),
        '--input',
        str(selected_audio),
    ]


if __name__ == '__main__':
    import tempfile

    with tempfile.TemporaryDirectory(prefix='meeting_ai_cli_audio_input_test_') as tmpdir:
        test_detect_script_input_mode_audio_flag(Path(tmpdir))
    test_build_script_command_audio_input_flag()
    print('✅ cli script audio input tests passed')


