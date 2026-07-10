#!/usr/bin/env python3
"""Self-check for hybrid speaker matching."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

from meeting_ai.shared.transcript.speaker_tracker import SpeakerIdentityTracker


def test_speaker_tracker_hybrid_fallback() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        tracker = SpeakerIdentityTracker(tmpdir)

        # Simulate a legacy profile that only has the acoustic fallback vector.
        tracker.fallback_embeddings['Speaker-1'] = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        tracker.global_speaker_count = 1
        tracker._save_speaker_map()

        reloaded = SpeakerIdentityTracker(tmpdir)
        assert 'Speaker-1' in reloaded.fallback_embeddings, reloaded.fallback_embeddings

        # A similar fallback embedding should map back to the legacy speaker.
        matched = reloaded._match_or_create_speaker_id(
            None,
            fallback_embedding=np.array([0.98, 0.02, 0.0], dtype=np.float32),
            fallback_similarity_threshold=0.70,
        )
        assert matched == 'Speaker-1', matched

        # The structured map should include both the new profile container and
        # the compatibility keys.
        with open(Path(tmpdir) / 'speaker_map.json', 'r', encoding='utf-8') as handle:
            data = json.load(handle)
        assert 'speaker_profiles' in data, data.keys()
        assert 'fallback_embeddings' in data, data.keys()
        assert data['global_speaker_count'] == 1, data


if __name__ == '__main__':
    test_speaker_tracker_hybrid_fallback()
    print('✅ hybrid speaker tracking test passed')
