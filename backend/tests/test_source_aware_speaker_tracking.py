#!/usr/bin/env python3
"""Regression test: speaker IDs must not be shared across audio sources."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import numpy as np

from meeting_ai.shared.transcript.speaker_tracker import SpeakerIdentityTracker


def test_source_aware_speaker_tracking() -> None:
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_source_aware_'))
    try:
        tracker = SpeakerIdentityTracker(base_dir)

        emb = np.array([1.0, 0.0, 0.0], dtype=np.float32)

        system_speaker = tracker._match_or_create_speaker_id(
            embedding=emb,
            fallback_embedding=None,
            source='system_audio',
            similarity_threshold=0.70,
            fallback_similarity_threshold=0.70,
        )

        mic_speaker = tracker._match_or_create_speaker_id(
            embedding=emb,
            fallback_embedding=None,
            source='microphone',
            similarity_threshold=0.70,
            fallback_similarity_threshold=0.70,
        )

        assert system_speaker != mic_speaker, (system_speaker, mic_speaker)

        # Same source should still match existing profile.
        system_speaker_again = tracker._match_or_create_speaker_id(
            embedding=np.array([0.99, 0.01, 0.0], dtype=np.float32),
            fallback_embedding=None,
            source='system_audio',
            similarity_threshold=0.70,
            fallback_similarity_threshold=0.70,
        )
        assert system_speaker_again == system_speaker, (system_speaker_again, system_speaker)
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_source_aware_speaker_tracking()
    print('✅ source-aware speaker tracking test passed')
