#!/usr/bin/env python3
"""Regression test for forced split mode when pyannote embeddings are unavailable."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import numpy as np

from meeting_ai.shared.transcript.speaker_tracker import SpeakerIdentityTracker


def test_force_new_system_audio_without_pyannote() -> None:
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_force_split_'))
    try:
        tracker = SpeakerIdentityTracker(
            base_dir,
            force_new_system_audio_without_pyannote=True,
        )

        fallback = np.array([0.1, 0.2, 0.3, 0.4, 1.0, 0.5, 0.6, 0.7], dtype=np.float32)

        first = tracker._match_or_create_speaker_id(
            embedding=None,
            fallback_embedding=fallback,
            source='system_audio',
            allow_existing_match=False,
        )
        second = tracker._match_or_create_speaker_id(
            embedding=None,
            fallback_embedding=fallback,
            source='system_audio',
            allow_existing_match=False,
        )

        assert first != second, (first, second)

        # For microphone source, matching stays allowed by default path.
        third = tracker._match_or_create_speaker_id(
            embedding=None,
            fallback_embedding=fallback,
            source='microphone',
            allow_existing_match=True,
            fallback_similarity_threshold=0.50,
        )
        fourth = tracker._match_or_create_speaker_id(
            embedding=None,
            fallback_embedding=fallback,
            source='microphone',
            allow_existing_match=True,
            fallback_similarity_threshold=0.50,
        )
        assert third == fourth, (third, fourth)
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_force_new_system_audio_without_pyannote()
    print('✅ force-new system_audio fallback test passed')
