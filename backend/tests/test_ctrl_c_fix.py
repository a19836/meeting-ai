#!/usr/bin/env python
"""
Test script to verify Ctrl+C handling and PulseAudio cleanup.
This is an integration test that spawns a subprocess; it may be slow (~10s).
"""
import subprocess
import sys
import time
import os
from pathlib import Path

# Resolve project root dynamically so the test works from any working directory.
PROJECT_ROOT = str(Path(__file__).resolve().parents[1])


def test_ctrl_c_handling():
    """Test that Ctrl+C properly returns to menu without PulseAudio assertion errors."""
    # Set PYTHONPATH to include src directory
    env = os.environ.copy()
    env['PYTHONPATH'] = os.path.join(PROJECT_ROOT, 'src')

    proc = subprocess.Popen(
        [sys.executable, "-m", "meeting_ai.main"],
        cwd=PROJECT_ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )

    try:
        # Wait for menu to appear
        time.sleep(1)

        # Select option 1 (start recording)
        proc.stdin.write("1\n")
        proc.stdin.flush()

        # Wait for session name prompt
        time.sleep(0.5)

        # Send session name
        proc.stdin.write("test_session\n")
        proc.stdin.flush()

        # Let it record for 3 seconds
        time.sleep(3)

        # Send Ctrl+C
        proc.send_signal(subprocess.signal.SIGINT)

        # Wait for shutdown
        time.sleep(5)

        # Terminate if still running
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=3)

        # Get output
        stdout, stderr = proc.communicate(timeout=1)

        assert "Assertion" not in stderr and "Aborted" not in stderr, (
            f"PulseAudio assertion error detected.\nstderr:\n{stderr}"
        )

    except subprocess.TimeoutExpired:
        proc.kill()
        raise AssertionError("Process timed out during Ctrl+C test")
    except Exception:
        if proc.poll() is None:
            proc.kill()
        raise


if __name__ == "__main__":
    test_ctrl_c_handling()
    print("✅ Ctrl+C handling test passed")
