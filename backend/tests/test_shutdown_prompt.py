#!/usr/bin/env python3
"""Small regression harness for the shutdown prompt flow."""

import builtins
from types import SimpleNamespace

from meeting_ai.cli.main import MeetingRecorder


class FakeRecorder:
    def __init__(self):
        self.stopped = False

    def stop(self):
        self.stopped = True

    def get_audio_chunk(self, timeout=0.05):
        return None


class FakeWriter:
    def __init__(self):
        self.saved = False
        self.summary_saved = False
        self.session_path = '../transcripts/test_session'

    def save_json(self):
        self.saved = True

    def save_summary(self, summary_text=None):
        self.summary_saved = True

    def get_stats(self):
        return {
            'segment_count': 1,
            'word_count': 3,
            'character_count': 12,
        }

    def get_session_path(self):
        return self.session_path


class FakeTranscriber:
    def __init__(self, status):
        self.status = dict(status)
        self.stop_calls = []

    def get_status(self):
        return dict(self.status)

    def stop(self, drain=True, join_timeout=None):
        self.stop_calls.append((drain, join_timeout))
        if drain:
            self.status['pending_count'] = 0
            self.status['processing_count'] = 0
            self.status['total_unfinished'] = 0

    def get_transcription(self, timeout=0):
        return None


class FakeTimestamps:
    def get_formatted_elapsed(self):
        return '00:00:10'


class DelayedChunkRecorder:
    def __init__(self, sequence):
        self._sequence = list(sequence)

    def get_audio_chunk(self, timeout=0.1):
        if not self._sequence:
            return None
        return self._sequence.pop(0)


def _run_case(user_choice):
    app = MeetingRecorder(model='base.en', use_system_audio=False)
    app.is_running = True
    app.recorder = FakeRecorder()
    app.transcriber = FakeTranscriber({
        'pending_count': 2,
        'processing_count': 1,
        'failed_count': 0,
        'processing_file': 'chunk_000003.wav',
        'total_unfinished': 3,
    })
    writer = FakeWriter()
    app.writer = writer
    app.timestamps = FakeTimestamps()

    answers = iter([user_choice])
    original_input = builtins.input
    builtins.input = lambda prompt='': next(answers)
    try:
        app.stop_recording()
    finally:
        builtins.input = original_input

    # Resources must be cleaned up regardless of user choice
    assert writer.saved is True
    assert writer.summary_saved is True
    assert app.recorder is None
    assert app.transcriber is None
    assert app.writer is None
    assert app.chunk_writer is None


def test_shutdown_prompt_with_drain():
    """Choosing 'y' at shutdown prompt should drain transcription queue."""
    _run_case('y')


def test_shutdown_prompt_without_drain():
    """Choosing 'n' at shutdown prompt should stop immediately."""
    _run_case('n')


def test_ctrl_c_shutdown_skips_prompt_and_drains():
    """Ctrl+C shutdown should not block on input and should still drain pending work."""
    app = MeetingRecorder(model='base.en', use_system_audio=False)
    app.is_running = True
    app._shutdown_requested = True
    app.recorder = FakeRecorder()
    transcriber = FakeTranscriber({
        'pending_count': 2,
        'processing_count': 1,
        'failed_count': 0,
        'processing_file': 'chunk_000003.wav',
        'total_unfinished': 3,
    })
    app.transcriber = transcriber
    app.writer = FakeWriter()
    app.timestamps = FakeTimestamps()

    original_input = builtins.input

    def _fail_if_prompted(prompt=''):
        raise AssertionError(f"Shutdown prompt should not be shown on Ctrl+C, got: {prompt}")

    builtins.input = _fail_if_prompted
    try:
        app.stop_recording()
    finally:
        builtins.input = original_input

    assert transcriber.stop_calls == [(True, None)]


def test_flush_recorder_audio_to_disk_captures_late_final_chunk():
    app = MeetingRecorder(model='base.en', use_system_audio=False)
    late_payload = {'source': 'system_audio', 'audio': [0.1, 0.2]}
    app.recorder = DelayedChunkRecorder([None, late_payload, None, None, None])
    app.chunk_writer = object()
    app.source_states = {}

    appended = []
    app._append_source_block = lambda payload: appended.append(payload)
    app._flush_pending_mixed_audio = lambda: None

    app._flush_recorder_audio_to_disk()

    assert appended == [late_payload]


if __name__ == '__main__':
    test_shutdown_prompt_with_drain()
    test_shutdown_prompt_without_drain()
    test_ctrl_c_shutdown_skips_prompt_and_drains()
    test_flush_recorder_audio_to_disk_captures_late_final_chunk()
    print('✅ shutdown prompt harness passed')
