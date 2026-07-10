#!/usr/bin/env python3
"""Regression harness for transcript markdown header metadata."""

import shutil
import tempfile
from pathlib import Path

from meeting_ai.shared.transcript.writer import Writer


def test_transcript_header_metadata():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_header_meta_test_'))
    try:
        writer = Writer(session_dir=base_dir / 'session_meta')
        writer.set_language('es')
        writer.set_audio_devices(
            microphone='USB Mic',
            system_audio='alsa_output.pci-0000_00_1f.3.analog-stereo.monitor (pulse_monitor)',
        )
        writer.add_segment('hola equipo', start_time=0.0, source='microphone')
        writer.save_json()

        markdown = (writer.session_dir / 'transcript.md').read_text(encoding='utf-8')
        assert 'Language: es' in markdown, markdown
        assert '- Microphone: USB Mic' in markdown, markdown
        assert '- System Audio: alsa_output.pci-0000_00_1f.3.analog-stereo.monitor (pulse_monitor)' in markdown, markdown
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


def test_summary_markdown_contains_narrative_summary():
    base_dir = Path(tempfile.mkdtemp(prefix='meeting_ai_summary_meta_test_'))
    try:
        writer = Writer(session_dir=base_dir / 'session_summary')
        writer.add_segment('Today we reviewed open bugs and prioritized the API stability work for this sprint.', start_time=0.0, source='microphone')
        writer.add_segment('We agreed to ship the authentication fix first, then finalize the dashboard cleanup.', start_time=10.0, source='system_audio')
        writer.add_segment('Action items were assigned to the backend and frontend teams with a Friday follow-up.', start_time=20.0, source='microphone')

        writer.save_json()
        writer.save_summary()

        summary_md = (writer.session_dir / 'summary.md').read_text(encoding='utf-8')
        assert 'reviewed open bugs' in summary_md.lower(), summary_md
        assert '## ' not in summary_md, summary_md
        assert '# ' not in summary_md, summary_md
        assert '- ' not in summary_md, summary_md
        assert 'No spoken segments were captured for a narrative summary.' not in summary_md, summary_md
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)


if __name__ == '__main__':
    test_transcript_header_metadata()
    test_summary_markdown_contains_narrative_summary()
    print('✅ transcript header metadata test passed')
