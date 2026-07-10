#!/usr/bin/env python3
"""Regression harness for auto language detection from first chunk."""

import json
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from meeting_ai.shared.audio.chunk_writer import AudioChunkWriter
from meeting_ai.shared.transcript.writer import Writer
from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber



class FakeEngine:
    def __init__(self, *args, **kwargs):
        self.calls = []
        self.current_language = kwargs.get('language')

    def set_language(self, language):
        self.current_language = language

    def transcribe_file(self, file_path, language=None):
        self.calls.append(language)
        if len(self.calls) == 1:
            return {
                'segments': [
                    SimpleNamespace(text='hola equipo', start=0.0, end=0.8),
                ],
                'text': 'hola equipo',
                'detected_language': 'es',
                'language_probability': 0.93,
                'info': None,
            }

        return {
            'segments': [
                SimpleNamespace(text='seguimos con la reunion', start=0.0, end=1.2),
            ],
            'text': 'seguimos con la reunion',
            'detected_language': 'es',
            'language_probability': 0.93,
            'info': None,
        }


def test_auto_language_detection():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_lang_auto_test_'))
    try:
        session_dir = base_dir / 'session_auto_lang'
        writer = Writer(session_dir=session_dir)
        chunk_writer = AudioChunkWriter(session_dir=session_dir, sample_rate=16000)

        chunk_writer.write_chunk(
            {
                'audio': np.ones(80000, dtype=np.float32) * 0.1,
                'advance_samples': 80000,
                'leading_overlap_samples': 0,
                'is_partial': False,
            },
            chunk_index=1,
            start_time_seconds=0.0,
        )
        chunk_writer.write_chunk(
            {
                'audio': np.ones(80000, dtype=np.float32) * 0.1,
                'advance_samples': 80000,
                'leading_overlap_samples': 0,
                'is_partial': False,
            },
            chunk_index=2,
            start_time_seconds=5.0,
        )

        with patch('meeting_ai.shared.whisper.file_transcriber.Engine', FakeEngine):
            transcriber = SequentialFileTranscriber(
                audio_chunk_dir=chunk_writer.base_dir,
                writer=writer,
                language='auto',
                delete_after_success=True,
            )

            while transcriber.has_pending_work():
                transcriber.process_next_chunk()

            assert transcriber.detected_language == 'es', transcriber.detected_language
            assert transcriber.engine.calls == [None, 'es'], transcriber.engine.calls

        writer.save_json()
        transcript = json.loads((session_dir / 'transcript.json').read_text())
        assert len(transcript) == 2, transcript
        assert transcript[0]['text'] == 'hola equipo', transcript[0]
        assert transcript[1]['text'] == 'seguimos con la reunion', transcript[1]

        markdown = (session_dir / 'transcript.md').read_text()
        assert 'Language: es' in markdown, markdown
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_auto_language_detection()
    print('✅ auto language detection test passed')
