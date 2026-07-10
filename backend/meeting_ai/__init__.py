"""Source-checkout compatibility package for the backend src layout.

This lets commands like ``python3 -m meeting_ai.main`` and direct
``python3 scripts/...`` execution work from the backend directory without
requiring an editable install first.
"""

from pathlib import Path

_src_package_dir = Path(__file__).resolve().parent.parent / "src" / "meeting_ai"

# Expose the real package implementation that lives under src/meeting_ai.
__path__ = [str(_src_package_dir)]

