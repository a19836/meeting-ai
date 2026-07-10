"""Compatibility module for legacy imports.

The CLI implementation now lives in `app.cli.main`, but some tests and
callers still import `app.cli.cli`. This module keeps those imports working.
"""

from meeting_ai.cli.main import *  # noqa: F401,F403

