#!/usr/bin/env python3
"""Test hallucination filtering in Whisper engine."""

from meeting_ai.shared.whisper.engine import Engine


def test_hallucination_filtering():
    """Verify that known hallucinations are filtered out."""
    engine = Engine(model='base.en')

    # Mock segment objects
    class MockSegment:
        def __init__(self, text, no_speech_prob=0.1, avg_logprob=-0.3):
            self.text = text
            self.no_speech_prob = no_speech_prob
            self.avg_logprob = avg_logprob

    # Test cases
    test_cases = [
        # (segment, should_keep, reason)
        (MockSegment("You"), False, "single-word hallucination"),
        (MockSegment("Okay"), False, "single-word hallucination"),
        (MockSegment("Um"), False, "common filler"),
        (MockSegment("Hello world"), True, "valid multi-word"),
        (MockSegment("I am here"), True, "valid sentence"),
        (MockSegment("You", no_speech_prob=0.99), False, "high silence prob"),
        (MockSegment("Hello", avg_logprob=-1.5), False, "very low confidence"),
        (MockSegment("a"), False, "too short"),
    ]

    for segment, should_keep, reason in test_cases:
        result = engine._build_transcription_result([segment], None)
        kept = result is not None
        status = "✓" if kept == should_keep else "✗"
        print(f"{status} '{segment.text}' ({reason}): kept={kept}, expected={should_keep}")
        assert kept == should_keep, f"Failed: {segment.text} - {reason}"

    print("\n✅ all hallucination filtering tests passed")


if __name__ == '__main__':
    test_hallucination_filtering()

