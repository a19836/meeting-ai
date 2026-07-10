#!/usr/bin/env python3
"""Regression harness for overlap-aware chunk writing and transcription timing."""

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
        self.calls = 0

    def transcribe_file(self, file_path, language=None):
        self.calls += 1
        if self.calls == 1:
            return {
                'segments': [
                    SimpleNamespace(text='hello there', start=3.8, end=4.8),
                ],
                'text': 'hello there',
                'info': None,
            }

        return {
            'segments': [
                SimpleNamespace(text='hello there again', start=0.2, end=0.8),
                SimpleNamespace(text='new words after boundary', start=1.1, end=2.0),
            ],
            'text': 'hello there again new words after boundary',
            'info': None,
        }


def test_chunk_overlap_pipeline():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_overlap_test_'))
    try:
        session_dir = base_dir / 'session_1'
        writer = Writer(session_dir=session_dir)
        chunk_writer = AudioChunkWriter(session_dir=session_dir, sample_rate=16000)

        chunk_writer.write_chunk(
            {
                'audio': np.ones(80000, dtype=np.float32) * 0.1,
                'advance_samples': 64000,
                'leading_overlap_samples': 0,
                'is_partial': False,
            },
            chunk_index=1,
            start_time_seconds=0.0,
        )
        chunk_writer.write_chunk(
            {
                'audio': np.ones(80000, dtype=np.float32) * 0.1,
                'advance_samples': 64000,
                'leading_overlap_samples': 16000,
                'is_partial': False,
            },
            chunk_index=2,
            start_time_seconds=4.0,
        )

        with patch('meeting_ai.shared.whisper.file_transcriber.Engine', FakeEngine):
            transcriber = SequentialFileTranscriber(
                audio_chunk_dir=chunk_writer.base_dir,
                writer=writer,
                delete_after_success=True,
            )
            while transcriber.has_pending_work():
                transcriber.process_next_chunk()

        writer.save_json()
        data = json.loads((session_dir / 'transcript.json').read_text())
        texts = [item['text'] for item in data]
        assert texts == ['hello there', 'new words after boundary'], texts
        assert abs(data[0]['start_time'] - 3.8) < 1e-6, data[0]
        assert abs(data[1]['start_time'] - 5.1) < 1e-6, data[1]
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_chunk_overlap_pipeline()
    print('✅ overlap-aware chunk pipeline test passed')
