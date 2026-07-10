#!/usr/bin/env python3
"""Regression test for scripts/transcribe_file.py."""

from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import subprocess

import numpy as np
import soundfile as sf


SCRIPT_PATH = Path(__file__).resolve().parents[1] / 'scripts' / 'transcribe_file.py'


class FakeEngine:
    def __init__(self, *args, **kwargs):
        pass

    def transcribe_file(self, file_path, language=None):
        return {
            'segments': [
                SimpleNamespace(text='hello world', start=0.0, end=0.8),
            ],
            'text': 'hello world',
            'detected_language': 'en',
            'language_probability': 0.95,
            'info': None,
        }


def _load_script_module():
    spec = importlib.util.spec_from_file_location('transcribe_file_script', SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_transcription(module, input_path: Path, tmpdir_path: Path):
    with patch.object(module, 'Engine', FakeEngine):
        session_path = Path(
            module.transcribe_audio_file(
                input_path=input_path,
                output_dir=tmpdir_path,
                session_name='single_file_test',
                model='base.en',
                language='auto',
                device='cpu',
                compute_type='int8',
                source_label='file_input',
            )
        )
    return session_path


def test_transcribe_file_script_generates_transcript_outputs():
    with tempfile.TemporaryDirectory(prefix='meeting_ai_transcribe_file_test_') as tmpdir:
        tmpdir_path = Path(tmpdir)
        audio_path = tmpdir_path / 'sample.wav'

        # Create a tiny valid WAV input.
        sf.write(audio_path, np.ones(1600, dtype=np.float32) * 0.1, 16000)

        module = _load_script_module()

        session_path = _run_transcription(module, audio_path, tmpdir_path)

        transcript_json_path = session_path / 'transcript.json'
        transcript_md_path = session_path / 'transcript.md'
        summary_md_path = session_path / 'summary.md'

        assert transcript_json_path.exists()
        assert transcript_md_path.exists()
        assert summary_md_path.exists()

        transcript = json.loads(transcript_json_path.read_text(encoding='utf-8'))
        assert len(transcript) == 1
        assert transcript[0]['text'] == 'hello world'
        assert transcript[0]['source'] == 'file_input'


def test_transcribe_file_script_extracts_video_audio_before_transcribing():
    with tempfile.TemporaryDirectory(prefix='meeting_ai_transcribe_file_test_video_') as tmpdir:
        tmpdir_path = Path(tmpdir)
        video_path = tmpdir_path / 'sample.mp4'
        extracted_audio_path = tmpdir_path / 'extracted.wav'

        video_path.write_bytes(b'fake video data')

        module = _load_script_module()

        def fake_run(cmd, capture_output, text, check):
            output_path = Path(cmd[-1])
            sf.write(output_path, np.ones(1600, dtype=np.float32) * 0.1, 16000)
            return subprocess.CompletedProcess(cmd, 0, stdout='', stderr='')

        with patch.object(module, 'Engine', FakeEngine), patch.object(module.subprocess, 'run', side_effect=fake_run) as run_mock:
            session_path = _run_transcription(module, video_path, tmpdir_path)

        transcript_json_path = session_path / 'transcript.json'
        summary_md_path = session_path / 'summary.md'
        assert transcript_json_path.exists()
        assert summary_md_path.exists()
        assert run_mock.called
        assert not extracted_audio_path.exists()


if __name__ == '__main__':
    test_transcribe_file_script_generates_transcript_outputs()
    test_transcribe_file_script_extracts_video_audio_before_transcribing()
    print('✅ transcribe_file script test passed')

