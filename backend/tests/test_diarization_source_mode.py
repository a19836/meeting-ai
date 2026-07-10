#!/usr/bin/env python3
"""Unit test for source targeting mode used by diarization."""

from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber


def test_diarization_source_mode():
    obj = SequentialFileTranscriber.__new__(SequentialFileTranscriber)

    obj.diarization_source = 'all'
    assert obj._should_diarize_source('system_audio') is True
    assert obj._should_diarize_source('microphone') is True

    obj.diarization_source = 'system_audio'
    assert obj._should_diarize_source('system_audio') is True
    assert obj._should_diarize_source('microphone') is False

    obj.diarization_source = 'none'
    assert obj._should_diarize_source('system_audio') is False


if __name__ == '__main__':
    test_diarization_source_mode()
    print('✅ diarization source mode test passed')
