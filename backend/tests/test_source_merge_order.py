#!/usr/bin/env python3
"""Ensure independently transcribed source segments are merged by timeline."""

import json
import shutil
import tempfile
from pathlib import Path

from meeting_ai.shared.transcript.writer import Writer


def test_source_merge_order():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_merge_order_'))
    try:
        session_dir = base_dir / 'session_1'
        writer = Writer(session_dir=session_dir)

        # Simulate out-of-order arrival from independent source transcribers.
        writer.add_segment('later system sentence', start_time=12.0, end_time=13.0, source='system_audio')
        writer.add_segment('earlier microphone sentence', start_time=3.0, end_time=4.0, source='microphone')
        writer.add_segment('middle microphone sentence', start_time=8.0, end_time=9.0, source='microphone')

        writer.save_json()

        data = json.loads((session_dir / 'transcript.json').read_text(encoding='utf-8'))
        starts = [item['start_time'] for item in data]
        assert starts == [3.0, 8.0, 12.0], starts

        md = (session_dir / 'transcript.md').read_text(encoding='utf-8')
        first = md.find('earlier microphone sentence')
        middle = md.find('middle microphone sentence')
        last = md.find('later system sentence')
        assert -1 not in (first, middle, last)
        assert first < middle < last, (first, middle, last)
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_source_merge_order()
    print('✅ source merge order test passed')
