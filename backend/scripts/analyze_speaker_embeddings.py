#!/usr/bin/env python3
"""
Analyze speaker embeddings in a session to understand why speakers are being merged.
Shows embedding similarities between stored speaker profiles.
"""

import sys
import json
from pathlib import Path
import numpy as np

def cosine_similarity(a, b):
    """Compute cosine similarity between two vectors."""
    a = np.array(a, dtype=np.float32)
    b = np.array(b, dtype=np.float32)

    if a.size == 0 or b.size == 0:
        return 0.0

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(np.dot(a, b) / (norm_a * norm_b))

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/analyze_speaker_embeddings.py <session_dir>")
        print("\nExample:")
        print("  python3 scripts/analyze_speaker_embeddings.py transcripts/jp1")
        sys.exit(1)

    session_dir = Path(sys.argv[1])
    speaker_map_file = session_dir / 'speaker_map.json'

    if not speaker_map_file.exists():
        print(f"❌ Speaker map not found: {speaker_map_file}")
        sys.exit(1)

    with open(speaker_map_file, 'r') as f:
        data = json.load(f)

    profiles = data.get('speaker_profiles', {})

    if not profiles:
        print("No speaker profiles found")
        sys.exit(0)

    print(f"\n{'='*80}")
    print(f"Speaker Embedding Analysis: {session_dir.name}")
    print(f"{'='*80}\n")

    print(f"Found {len(profiles)} speakers:\n")

    for speaker_id, profile in sorted(profiles.items()):
        source = profile.get('source', 'unknown')
        has_pyannote = profile.get('pyannote_embedding') is not None
        has_fallback = profile.get('fallback_embedding') is not None

        print(f"  {speaker_id} (source={source})")
        print(f"    - pyannote embedding: {'✓' if has_pyannote else '✗'}")
        print(f"    - fallback embedding: {'✓' if has_fallback else '✗'}")

    # Compute similarity matrix
    print(f"\n{'='*80}")
    print("Embedding Similarity Matrix (cosine similarity)")
    print(f"{'='*80}\n")

    speaker_list = sorted(profiles.keys())

    # PyAnnote similarities
    pyannote_embeddings = {
        sid: np.array(p.get('pyannote_embedding'), dtype=np.float32)
        for sid, p in profiles.items()
        if p.get('pyannote_embedding') is not None
    }

    if len(pyannote_embeddings) > 1:
        print("PyAnnote Embeddings:\n")
        print(f"{'Speaker':<15} ", end='')
        for sid in speaker_list:
            if sid in pyannote_embeddings:
                print(f"{sid:<12} ", end='')
        print()

        for sid1 in speaker_list:
            if sid1 not in pyannote_embeddings:
                continue
            print(f"{sid1:<15} ", end='')
            for sid2 in speaker_list:
                if sid2 not in pyannote_embeddings:
                    continue
                if sid1 == sid2:
                    print(f"{'1.0000':<12} ", end='')
                else:
                    sim = cosine_similarity(
                        pyannote_embeddings[sid1],
                        pyannote_embeddings[sid2]
                    )
                    print(f"{sim:<12.4f} ", end='')
            print()
    else:
        print("PyAnnote: Only 1 or fewer speakers with embeddings (no matrix to show)")

    # Fallback similarities
    fallback_embeddings = {
        sid: np.array(p.get('fallback_embedding'), dtype=np.float32)
        for sid, p in profiles.items()
        if p.get('fallback_embedding') is not None
    }

    print()
    if len(fallback_embeddings) > 1:
        print("Fallback Embeddings:\n")
        print(f"{'Speaker':<15} ", end='')
        for sid in speaker_list:
            if sid in fallback_embeddings:
                print(f"{sid:<12} ", end='')
        print()

        for sid1 in speaker_list:
            if sid1 not in fallback_embeddings:
                continue
            print(f"{sid1:<15} ", end='')
            for sid2 in speaker_list:
                if sid2 not in fallback_embeddings:
                    continue
                if sid1 == sid2:
                    print(f"{'1.0000':<12} ", end='')
                else:
                    sim = cosine_similarity(
                        fallback_embeddings[sid1],
                        fallback_embeddings[sid2]
                    )
                    print(f"{sim:<12.4f} ", end='')
            print()
    else:
        print("Fallback: Only 1 or fewer speakers with embeddings (no matrix to show)")

    print(f"\n{'='*80}")
    print("Analysis Summary")
    print(f"{'='*80}\n")

    print("Interpretation:")
    print("  - Values close to 1.0 = very similar speakers (likely merged correctly)")
    print("  - Values close to 0.5 = moderately different speakers")
    print("  - Values close to 0.0 = very different speakers (false merge if same ID)\n")

    print("Current Thresholds:")
    print(f"  - PyAnnote similarity min: 0.94 (primary), 0.98 (fallback)")
    print(f"  - Chunk similarity min: 0.97")
    print()

if __name__ == '__main__':
    main()

