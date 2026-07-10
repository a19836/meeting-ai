#!/usr/bin/env python3
"""Validate speaker consistency and identify potential mis-labeled speakers in a transcript."""

import json
import sys
from pathlib import Path
from collections import defaultdict

def analyze_transcript(session_dir):
    """Analyze speaker labels and text to detect potential duplicate speakers."""
    session_path = Path(session_dir)
    json_file = session_path / 'transcript.json'

    if not json_file.exists():
        print(f"❌ No transcript.json found in {session_dir}")
        return

    with open(json_file, 'r') as f:
        segments = json.load(f)

    print("=" * 70)
    print(f"Speaker Consistency Analysis: {session_path.name}")
    print("=" * 70)

    # Group by speaker
    speakers = defaultdict(list)
    for seg in segments:
        speaker = seg.get('speaker', 'unknown')
        source = seg.get('source', 'unknown')
        text = seg.get('text', '')
        start = seg.get('start_time', 0)
        speakers[speaker].append({
            'text': text,
            'source': source,
            'start_time': start,
        })

    print(f"\n📊 Found {len(speakers)} speaker label(s):\n")
    for speaker, segs in sorted(speakers.items(), key=lambda x: (x[0] is None, x[0])):
        speaker_label = speaker if speaker else "[unlabeled]"
        total_time = sum(seg['start_time'] for seg in segs) / 60.0  # rough estimate
        print(f"  [{speaker_label}] {len(segs)} segment(s) (~{total_time:.1f}m)")
        for i, seg in enumerate(segs[:2]):  # Show first 2
            preview = seg['text'][:50].replace('\n', ' ')
            print(f"    • \"{preview}...\"")
        if len(segs) > 2:
            print(f"    ... and {len(segs) - 2} more")

    # Check for unlabeled segments (fallback indicator)
    unlabeled = [s for s in segments if not s.get('speaker')]
    if unlabeled:
        print(f"\n⚠️  {len(unlabeled)} segment(s) have no speaker label (not diarized):")
        for seg in unlabeled[:3]:
            preview = seg.get('text', '')[:40]
            print(f"    • \"{preview}...\"")
    else:
        print("\n✅ All segments have speaker labels (diarization was active).")

    print("\n" + "=" * 70)
    print("💡 To improve consistency:")
    print("   • Ensure PYANNOTE_AUTH_TOKEN or HF_TOKEN is set")
    print("   • Check config.yaml: whisper.pyannote_auth_token")
    print("   • Longer speaker turns = more distinctive profiles")
    print("=" * 70)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/validate_speaker_consistency.py <session_dir>")
        print("\nExample:")
        print("  python3 scripts/validate_speaker_consistency.py transcripts/jp")
        sys.exit(1)

    analyze_transcript(sys.argv[1])



