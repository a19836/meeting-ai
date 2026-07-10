#!/usr/bin/env python3
"""Regression harness for silence-driven source chunk rotation."""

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


def make_block(value, n=10):
    return np.ones(n, dtype=np.float32) * value


def test_silence_rotation():
    app = MeetingRecorder(model='base.en', use_system_audio=True)
    app.chunk_writer = FakeChunkWriter()
    app.chunk_sample_rate = 10
    app.rotate_min_seconds = 3.0
    app.rotate_silence_seconds = 1.0
    app.rotate_force_max_seconds = 20.0
    app.silence_threshold = 0.01
    app.source_states = {}
    app.chunk_index = 0

    # 3s speech on microphone: should not rotate yet (needs trailing silence)
    for _ in range(3):
        app._append_source_block({'source': 'microphone', 'audio': make_block(0.2)})
    assert len(app.chunk_writer.calls) == 0

    # 1s silence triggers rotation for microphone
    app._append_source_block({'source': 'microphone', 'audio': make_block(0.0)})
    assert len(app.chunk_writer.calls) == 1
    first = app.chunk_writer.calls[0]
    assert first['payload']['source'] == 'microphone'
    assert abs(first['start_time_seconds'] - 0.0) < 1e-6

    # System audio rotates independently
    for _ in range(3):
        app._append_source_block({'source': 'system_audio', 'audio': make_block(0.15)})
    assert len(app.chunk_writer.calls) == 1

    app._append_source_block({'source': 'system_audio', 'audio': make_block(0.0)})
    assert len(app.chunk_writer.calls) == 2
    second = app.chunk_writer.calls[1]
    assert second['payload']['source'] == 'system_audio'


if __name__ == '__main__':
    test_silence_rotation()
    print('✅ silence rotation test passed')
