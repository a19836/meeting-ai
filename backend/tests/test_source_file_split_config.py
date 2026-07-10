#!/usr/bin/env python3
"""Regression tests for source-split chunk file configuration."""

from unittest.mock import patch

import numpy as np

from meeting_ai.cli.main import MeetingRecorder


class FakeChunkWriter:
    def __init__(self):
        self.calls = []

    def write_chunk(self, payload, chunk_index, start_time_seconds):
        self.calls.append(
            {
                'payload': payload,
                'chunk_index': chunk_index,
                'start_time_seconds': start_time_seconds,
            }
        )


def _config_get_factory(separate_source_files):
    values = {
        'audio.sample_rate': 16000,
        'audio.chunk_seconds': 300,
        'recording.rotate_min_seconds': 60.0,
        'recording.rotate_silence_seconds': 0.8,
        'recording.rotate_force_max_seconds': 120.0,
        'recording.stream_block_seconds': 0.5,
        'recording.separate_source_files': separate_source_files,
    }

    def _get(key_path, default=None):
        return values.get(key_path, default)

    return _get


def test_separate_source_files_true_keeps_independent_states():
    with patch('meeting_ai.cli.main.Config.get', side_effect=_config_get_factory(True)):
        app = MeetingRecorder(model='base.en', use_system_audio=True)

    app._append_source_block({'source': 'microphone', 'audio': np.ones(800, dtype=np.float32)})
    app._append_source_block({'source': 'system_audio', 'audio': np.ones(800, dtype=np.float32)})

    assert 'microphone' in app.source_states
    assert 'system_audio' in app.source_states
    assert 'mixed' not in app.source_states


def test_separate_source_files_false_writes_single_mixed_chunk():
    with patch('meeting_ai.cli.main.Config.get', side_effect=_config_get_factory(False)):
        app = MeetingRecorder(model='base.en', use_system_audio=True)

    app.chunk_writer = FakeChunkWriter()
    app.rotate_min_seconds = 9999.0
    app.rotate_force_max_seconds = 9999.0

    app._append_source_block(
        {
            'source': 'microphone',
            'audio': np.full(1600, 0.2, dtype=np.float32),
            'captured_at': 10.0,
        }
    )
    app._append_source_block(
        {
            'source': 'system_audio',
            'audio': np.full(1600, 0.4, dtype=np.float32),
            'captured_at': 10.0,
        }
    )

    assert 'mixed' in app.source_states
    assert 'microphone' not in app.source_states
    assert 'system_audio' not in app.source_states

    app._flush_source_chunk('mixed', is_partial=True)

    assert len(app.chunk_writer.calls) == 1
    payload = app.chunk_writer.calls[0]['payload']
    assert payload['source'] == 'mixed'
    assert len(payload['audio']) == 1600


if __name__ == '__main__':
    test_separate_source_files_true_keeps_independent_states()
    test_separate_source_files_false_writes_single_mixed_chunk()
    print('✅ source split config tests passed')

