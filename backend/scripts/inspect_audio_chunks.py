#!/usr/bin/env python3
"""Inspect audio chunks to debug capture issues."""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf


def inspect_audio_chunks(session_dir):
    """Analyze all audio chunks in a session directory."""
    session_path = Path(session_dir)
    audio_chunks_dir = session_path / 'audio_chunks'

    if not audio_chunks_dir.exists():
        print(f"❌ Audio chunks directory not found: {audio_chunks_dir}")
        return

    # Collect all chunks by source
    chunks_by_source = {}

    for wav_file in sorted(audio_chunks_dir.glob('**/*.wav')):
        # Parse chunk name: chunk_XXXXXX_SOURCE.wav
        name_parts = wav_file.stem.split('_')
        if len(name_parts) >= 3:
            source = '_'.join(name_parts[2:])  # Handle multi-part sources
        else:
            source = 'unknown'

        if source not in chunks_by_source:
            chunks_by_source[source] = []

        try:
            audio, sr = sf.read(str(wav_file), dtype='float32')
            duration = len(audio) / sr if sr else 0
            rms = float(np.sqrt(np.mean(audio ** 2)))

            # Load corresponding metadata
            meta_file = wav_file.with_suffix('.json')
            metadata = {}
            if meta_file.exists():
                with open(meta_file) as f:
                    metadata = json.load(f)

            chunks_by_source[source].append({
                'file': wav_file.name,
                'duration': duration,
                'rms': rms,
                'samples': len(audio),
                'sample_rate': sr,
                'is_partial': metadata.get('is_partial', False),
                'start_time': metadata.get('start_time_seconds'),
                'end_time': metadata.get('end_time_seconds'),
            })
        except Exception as e:
            print(f"⚠️  Error reading {wav_file.name}: {e}")

    # Print summary
    print("\n" + "="*80)
    print("AUDIO CHUNK ANALYSIS")
    print("="*80)

    for source in sorted(chunks_by_source.keys()):
        chunks = chunks_by_source[source]
        total_duration = sum(c['duration'] for c in chunks)
        avg_rms = np.mean([c['rms'] for c in chunks])
        silent_count = sum(1 for c in chunks if c['rms'] < 0.01)

        print(f"\n📊 Source: {source}")
        print(f"   Chunks: {len(chunks)}")
        print(f"   Total Duration: {total_duration:.2f}s")
        print(f"   Average RMS: {avg_rms:.6f}")
        print(f"   Silent Chunks (<0.01 RMS): {silent_count}")

        print(f"\n   Details:")
        for chunk in chunks:
            partial_tag = "[PARTIAL]" if chunk['is_partial'] else "[COMPLETE]"
            loud_tag = "🔊 LOUD" if chunk['rms'] > 0.1 else ""
            quiet_tag = "🔇 SILENT" if chunk['rms'] < 0.01 else ""

            print(
                f"   - {chunk['file']}: {chunk['duration']:.2f}s "
                f"({chunk['samples']} samples @ {chunk['sample_rate']}Hz) "
                f"RMS={chunk['rms']:.6f} {partial_tag} {loud_tag} {quiet_tag}"
            )

    # Check for imbalance
    print(f"\n" + "="*80)
    microphone_total = sum(c['duration'] for c in chunks_by_source.get('microphone', []))
    system_audio_total = sum(c['duration'] for c in chunks_by_source.get('system_audio', []))

    if microphone_total > 0 and system_audio_total > 0:
        ratio = system_audio_total / microphone_total
        print(f"Duration Ratio (system_audio / microphone): {ratio:.2f}x")
        if ratio < 0.5:
            print(f"⚠️  System audio is {(1-ratio)*100:.0f}% shorter than microphone!")
            print("   This might indicate:")
            print("   - Parec is not starting properly")
            print("   - Monitor source is not available/routed")
            print("   - Audio is being lost in the pipeline")
        elif ratio > 2.0:
            print(f"⚠️  System audio is {(ratio-1)*100:.0f}% longer than microphone!")
            print("   Possible issue with silence detection on system_audio")

    print("="*80 + "\n")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python scripts/inspect_audio_chunks.py <session_dir>")
        print("\nExample:")
        print("  python scripts/inspect_audio_chunks.py transcripts/jp")
        sys.exit(1)

    session_dir = sys.argv[1]
    inspect_audio_chunks(session_dir)

