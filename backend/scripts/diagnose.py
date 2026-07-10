#!/usr/bin/env python3
"""
Audio device diagnostic tool for Meeting AI
Helps troubleshoot audio capture issues
"""

import sys
import subprocess
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from meeting_ai.shared.audio.devices import list_devices, find_microphone, find_loopback_device, find_default_monitor_source
from meeting_ai.shared.audio.pipewire import PipeWireManager
from meeting_ai.shared.log.logger import logger

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70 + "\n")

def check_python_version():
    """Check Python version"""
    print_header("Python Version Check")
    version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    print(f"Python version: {version}")
    if sys.version_info >= (3, 8):
        print("✓ Python version is compatible (3.8+)")
        return True
    else:
        print("✗ Python version is too old (need 3.8+)")
        return False

def check_dependencies():
    """Check if required Python packages are installed"""
    print_header("Python Dependencies Check")

    required = {
        'sounddevice': 'sounddevice',
        'soundfile': 'soundfile',
        'numpy': 'numpy',
        'faster_whisper': 'faster_whisper',
        'yaml': 'PyYAML'
    }

    all_ok = True
    for module, package in required.items():
        try:
            __import__(module)
            print(f"✓ {package:20} installed")
        except ImportError:
            print(f"✗ {package:20} NOT FOUND")
            all_ok = False

    return all_ok

def check_audio_system():
    """Check audio system status"""
    print_header("Audio System Check")

    # Check PulseAudio
    try:
        result = subprocess.run(['pactl', 'info'], capture_output=True, timeout=2)
        if result.returncode == 0:
            print("✓ PulseAudio is running")
            return True
    except Exception as e:
        logger.debug(f"PulseAudio check failed: {e}")

    # Check PipeWire
    if PipeWireManager.is_pipewire_running():
        print("✓ PipeWire is running")
        return True

    print("✗ No audio system detected (PulseAudio or PipeWire required)")
    return False

def check_devices():
    """Check available audio devices"""
    print_header("Audio Devices Check")

    try:
        import sounddevice as sd
        devices = sd.query_devices()
        print(f"Total audio devices: {len(devices)}\n")

        # Find key devices
        mic, mic_info = find_microphone()
        monitor_source, monitor_info = find_default_monitor_source()
        loopback, loop_info = find_loopback_device()

        if mic is not None:
            print(f"✓ Microphone found: {mic_info['name']}")
            print(f"  - Device ID: {mic}")
            print(f"  - Input channels: {mic_info['max_input_channels']}")
        else:
            print("✗ No microphone device found")

        has_system_audio = False

        if monitor_source is not None:
            print(f"\n✓ System audio monitor source found: {monitor_source}")
            print(f"  - Backend: PulseAudio / PipeWire monitor source")
            print(f"  - State: {monitor_info.get('state', 'unknown')}")
            has_system_audio = True
        elif loopback is not None:
            print(f"\n✓ System audio (loopback) found: {loop_info['name']}")
            print(f"  - Device ID: {loopback}")
            print(f"  - Input channels: {loop_info['max_input_channels']}")
            has_system_audio = True
        else:
            print("\n✗ No loopback device found (system audio recording unavailable)")
            print("  No PulseAudio monitor source or PortAudio loopback device was detected.")
            print("  To enable system audio capture, ensure your default sink exposes a .monitor source.")

        return mic is not None and has_system_audio

    except Exception as e:
        print(f"✗ Error checking devices: {e}")
        return False

def list_all_devices():
    """List all audio devices in detail"""
    print_header("All Audio Devices (Detailed)")

    try:
        import sounddevice as sd
        devices = sd.query_devices()
        default_in, default_out = sd.default.device

        for i, device in enumerate(devices):
            print(f"[{i}] {device['name']}")
            print(f"    Input channels:  {device['max_input_channels']}")
            print(f"    Output channels: {device['max_output_channels']}")
            print(f"    Sample rate: {device['default_samplerate']} Hz")

            if i == default_in:
                print("    *** DEFAULT INPUT DEVICE ***")
            if i == default_out:
                print("    *** DEFAULT OUTPUT DEVICE ***")

            print()

    except Exception as e:
        print(f"✗ Error listing devices: {e}")

def check_pipewire():
    """Check PipeWire status"""
    print_header("PipeWire Check")

    if PipeWireManager.is_pipewire_running():
        print("✓ PipeWire is running")

        sources = PipeWireManager.find_audio_sources()
        if sources:
            print("\nDetected audio sources:")
            if sources['microphone']:
                print(f"  ✓ Microphone: {sources['microphone']}")
            if sources['system_audio']:
                print(f"  ✓ System audio: {sources['system_audio']}")
        return True
    else:
        print("✗ PipeWire is not running")
        print("  Try: systemctl --user start pipewire")
        return False

def check_config():
    """Check configuration file"""
    print_header("Configuration Check")

    config_file = Path(__file__).parent.parent / 'config.yaml'
    if config_file.exists():
        print(f"✓ Config file found: {config_file}")
        try:
            import yaml
            with open(config_file) as f:
                config = yaml.safe_load(f)
            print(f"\nConfiguration:")
            print(f"  Sample rate: {config['audio']['sample_rate']} Hz")
            print(f"  Channels: {config['audio']['channels']}")
            print(f"  Whisper model: {config['whisper']['model']}")
            print(f"  Compute type: {config['whisper']['compute_type']}")
            return True
        except Exception as e:
            print(f"✗ Error reading config: {e}")
            return False
    else:
        print(f"✗ Config file not found: {config_file}")
        return False

def main():
    """Run all diagnostic checks"""
    print("\n" + "="*70)
    print("  Meeting AI - Audio Diagnostic Tool")
    print("="*70)

    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Audio System", check_audio_system),
        ("Audio Devices", check_devices),
        ("Configuration", check_config),
        ("PipeWire", check_pipewire),
    ]

    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            logger.error(f"Error in {name} check: {e}")
            results.append((name, False))

    # Summary
    print_header("Diagnostic Summary")

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} {name}")

    # Recommendations
    print_header("Recommendations")

    if all(r for _, r in results):
        print("✓ All checks passed! Your system should be ready for Meeting AI.")
    else:
        print("⚠ Some checks failed. Review the errors above for fixes.")
        print("\nCommon fixes:")
        print("1. Install Python 3.8+")
        print("2. Run: bash install.sh")
        print("3. Check audio system: pactl info")
        print("4. Enable loopback: pactl load-module module-loopback latency_msec=1")

    print("\nDetailed device listing:")
    list_all_devices()

    print("="*70)

if __name__ == '__main__':
    main()

