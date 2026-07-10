#!/usr/bin/env python3
"""Regression test: drop delayed duplicate text across microphone/system_audio."""

import shutil
import tempfile
from pathlib import Path

from meeting_ai.config import Config
from meeting_ai.shared.transcript.writer import Writer


def test_cross_source_dedup():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_cross_source_dedup_'))
    try:
        Config.reset()
        writer = Writer(session_dir=base_dir / 'session')

        writer.add_segment(
            'Can you please count again?',
            start_time=24.0,
            end_time=25.0,
            source='microphone',
        )
        # Delayed near-duplicate from the other source should be filtered.
        writer.add_segment(
            'can you please count again one two three four five thank',
            start_time=32.0,
            end_time=34.0,
            source='system_audio',
        )

        writer.save_json()
        kept = [s for s in writer.segments if s.get('source') in ('microphone', 'system_audio')]
        assert len(kept) == 1, kept
        assert kept[0]['source'] == 'system_audio', kept
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_cross_source_dedup()
    print('✅ cross-source dedup test passed')
