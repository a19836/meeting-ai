#!/usr/bin/env python3
"""Unit test for mapping diarization turns to transcription segments."""

from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber


def test_speaker_diarization_assignment():
    speaker_turns = [
        {'start': 0.0, 'end': 1.0, 'speaker': 'SPEAKER_00'},
        {'start': 1.0, 'end': 2.0, 'speaker': 'SPEAKER_01'},
        {'start': 2.0, 'end': 3.0, 'speaker': 'SPEAKER_00'},
    ]

    segments = [
        {'text': 'hello there', 'start_time': 0.1, 'end_time': 0.8},
        {'text': 'how are you', 'start_time': 1.1, 'end_time': 1.8},
        {'text': 'i am fine', 'start_time': 2.1, 'end_time': 2.9},
    ]

    enriched = SequentialFileTranscriber._attach_speakers_to_segments(segments, speaker_turns)

    assert enriched[0]['speaker'] == 'SPEAKER_00', enriched[0]
    assert enriched[1]['speaker'] == 'SPEAKER_01', enriched[1]
    assert enriched[2]['speaker'] == 'SPEAKER_00', enriched[2]


if __name__ == '__main__':
    test_speaker_diarization_assignment()
    print('✅ speaker diarization assignment test passed')
