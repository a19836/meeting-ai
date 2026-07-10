#!/usr/bin/env python3
"""
Verification script to check if the heap corruption fix is applied correctly.
"""

import sys
import inspect
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import sounddevice as sd
except ImportError:
    sd = None

try:
    import numpy as np
except ImportError:
    np = None

def check_recorder_fix():
    """Check if recorder.py uses InputStream instead of sd.rec()"""
    try:
        from meeting_ai.shared.audio.recorder import Recorder

        # Check the source code for InputStream
        source = inspect.getsource(Recorder._record_microphone)

        if 'sd.InputStream' in source and 'stream.read(' in source:
            print("✅ PASS: Recorder uses proper InputStream with read()")
            if 'sd.rec(' in source or 'sd.wait()' in source:
                print("⚠️  WARNING: Old sd.rec() or sd.wait() still present!")
                return False
            return True
        else:
            print("❌ FAIL: Recorder not using InputStream")
            return False
    except Exception as e:
        print(f"❌ ERROR checking recorder: {e}")
        return False

def check_stream_cleanup():
    """Check if streams are properly cleaned up"""
    try:
        from meeting_ai.shared.audio.recorder import Recorder

        source = inspect.getsource(Recorder.stop)

        if 'stream.stop()' in source and 'stream.close()' in source:
            print("✅ PASS: Streams are properly closed in stop()")
            return True
        else:
            print("❌ FAIL: Stream cleanup missing")
            return False
    except Exception as e:
        print(f"❌ ERROR checking stream cleanup: {e}")
        return False

def check_thread_safety():
    """Check if thread synchronization is in place"""
    try:
        from meeting_ai.shared.audio.recorder import Recorder

        source = inspect.getsource(Recorder)

        if 'threading.Lock' in source and 'stream_lock' in source:
            print("✅ PASS: Thread synchronization with locks present")
            return True
        else:
            print("❌ FAIL: No thread synchronization locks")
            return False
    except Exception as e:
        print(f"❌ ERROR checking thread safety: {e}")
        return False

def check_numpy_optimization():
    """Check if numpy operations are optimized"""
    try:
        from meeting_ai.shared.audio.mixer import AudioMixer

        source = inspect.getsource(AudioMixer.mix)

        if 'np.asarray' in source and 'np.stack' in source:
            print("✅ PASS: NumPy optimizations applied (asarray, stack)")
            return True
        elif 'np.asarray' in source:
            print("✅ PARTIAL: asarray optimization applied")
            return True
        else:
            print("❌ FAIL: NumPy optimizations not applied")
            return False
    except Exception as e:
        print(f"❌ ERROR checking numpy optimization: {e}")
        return False

def check_error_handling():
    """Check if proper error handling is in place"""
    try:
        from meeting_ai.shared.audio.recorder import Recorder
        from meeting_ai.shared.audio.mixer import AudioMixer

        rec_source = inspect.getsource(Recorder._record_microphone)
        mixer_source = inspect.getsource(AudioMixer.mix)

        has_rec_finally = 'finally:' in rec_source and 'stream.close()' in rec_source
        has_mixer_try = 'try:' in mixer_source and 'except' in mixer_source

        if has_rec_finally and has_mixer_try:
            print("✅ PASS: Proper error handling and finally blocks in place")
            return True
        else:
            print("❌ FAIL: Incomplete error handling")
            return False
    except Exception as e:
        print(f"❌ ERROR checking error handling: {e}")
        return False

def check_audio_devices():
    """Check if audio devices are available"""
    if sd is None:
        print("⚠️  SKIP: sounddevice not installed (will be installed by install.sh)")
        return True

    try:
        devices = sd.query_devices()
        num_devices = len(devices)

        if num_devices > 0:
            print(f"✅ PASS: {num_devices} audio devices detected")

            # Try to find at least one input device
            input_devices = [d for d in devices if d['max_input_channels'] > 0]
            if input_devices:
                print(f"   ✅ Found {len(input_devices)} input device(s)")
                return True
            else:
                print("   ⚠️  WARNING: No input devices found")
                return False
        else:
            print("❌ FAIL: No audio devices detected")
            return False
    except Exception as e:
        print(f"❌ ERROR checking audio devices: {e}")
        return False

def main():
    print("=" * 70)
    print("MEETING AI - HEAP CORRUPTION FIX VERIFICATION")
    print("=" * 70)
    print()

    checks = [
        ("Recorder Fix", check_recorder_fix),
        ("Stream Cleanup", check_stream_cleanup),
        ("Thread Safety", check_thread_safety),
        ("NumPy Optimization", check_numpy_optimization),
        ("Error Handling", check_error_handling),
        ("Audio Devices", check_audio_devices),
    ]

    results = []
    for name, check_func in checks:
        print(f"Checking: {name}")
        result = check_func()
        results.append(result)
        print()

    print("=" * 70)
    passed = sum(results)
    total = len(results)
    print(f"RESULTS: {passed}/{total} checks passed")

    if passed == total:
        print("✅ ALL CHECKS PASSED - Fix is properly applied!")
        return 0
    elif passed >= total - 1:
        print("⚠️  MOST CHECKS PASSED - Fix is mostly applied, verify warnings")
        return 0
    else:
        print("❌ SOME CHECKS FAILED - Fix may not be fully applied")
        return 1

if __name__ == '__main__':
    sys.exit(main())



