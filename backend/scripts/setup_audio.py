#!/usr/bin/env python3
"""
Audio Setup Helper for Meeting AI
Helps configure system audio capture (headphones/speakers) for transcription
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from meeting_ai.shared.audio.devices import list_devices
from meeting_ai.shared.log.logger import logger

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80 + "\n")

def check_loopback():
    """Check if loopback device exists"""
    print_header("Checking for Loopback Device")

    try:
        result = subprocess.run(['pactl', 'list', 'sources'],
                              capture_output=True,
                              text=True,
                              timeout=5)

        output = result.stdout.lower()

        if 'loopback' in output or 'monitor' in output:
            print("✓ Loopback device found!")
            return True
        else:
            print("✗ No loopback device detected")
            print("\nYou need to create a loopback device to capture audio from headphones/speakers.")
            return False

    except Exception as e:
        logger.warning(f"Could not check loopback: {e}")
        return False

def create_loopback_pulseaudio():
    """Create loopback device in PulseAudio"""
    print_header("Creating PulseAudio Loopback Device")

    try:
        # Load loopback module
        result = subprocess.run(['pactl', 'load-module', 'module-loopback', 'latency_msec=1'],
                              capture_output=True,
                              timeout=5)

        if result.returncode == 0:
            print("✓ Loopback device created successfully!")
            print("\nYou can now record audio from your headphones/speakers.")
            return True
        else:
            print("✗ Failed to create loopback device")
            return False

    except FileNotFoundError:
        print("✗ 'pactl' command not found (PulseAudio not installed)")
        return False
    except Exception as e:
        print(f"✗ Error creating loopback: {e}")
        return False

def create_loopback_pipewire():
    """Create loopback device in PipeWire"""
    print_header("Creating PipeWire Loopback Device")

    try:
        # PipeWire uses pw-cli to create loopback
        result = subprocess.run(['pw-cli', 'create-node', 'PipeWire:Interface:Node',
                               'node.name=Loopback',
                               'node.description=Loopback',
                               'media.class=Audio/Sink'],
                              capture_output=True,
                              timeout=5)

        if result.returncode == 0:
            print("✓ PipeWire loopback created successfully!")
            return True
        else:
            print("✗ Failed to create PipeWire loopback")
            return False

    except FileNotFoundError:
        print("✗ 'pw-cli' command not found")
        return False
    except Exception as e:
        print(f"✗ Error creating PipeWire loopback: {e}")
        return False

def main():
    """Main setup routine"""
    print("\n" + "="*80)
    print("  Meeting AI - Audio Setup Helper")
    print("  Configure system audio capture from headphones/speakers")
    print("="*80 + "\n")

    # Step 1: List current devices
    print("Step 1: Current Audio Devices")
    print("-" * 80)
    list_devices()

    # Step 2: Check for loopback
    print("\nStep 2: Checking for Loopback Device")
    print("-" * 80)
    has_loopback = check_loopback()

    if has_loopback:
        print("\n✓ Your system is already configured to capture system audio!")
        print("  The application will now record audio from:")
        print("  • Your microphone (your voice)")
        print("  • Your headphones/speakers (others' voices)")
        return 0

    # Step 3: Offer to create loopback
    print("\n" + "="*80)
    print("Step 3: Setup Loopback Device")
    print("="*80)
    print("""
To record audio from your headphones/speakers (other people in the call),
you need to create a loopback device. This will feed system audio to the
recording application.

Options:
  1. Create PulseAudio loopback (most common)
  2. Create PipeWire loopback (newer systems)
  3. Skip (only record microphone)
  4. Exit
""")

    choice = input("Select option (1-4): ").strip()

    if choice == '1':
        if create_loopback_pulseaudio():
            print("\n✓ Setup complete! Your system can now capture audio from headphones.")
            print("\nNote: Run 'python3 -m meeting_ai.main' to start recording both your")
            print("      microphone and system audio.")
            return 0
        else:
            print("\n✗ Failed to create loopback. See errors above.")
            return 1

    elif choice == '2':
        if create_loopback_pipewire():
            print("\n✓ Setup complete!")
            return 0
        else:
            print("\n✗ Failed to create PipeWire loopback.")
            return 1

    elif choice == '3':
        print("\n⚠ Loopback skipped. The application will only record your microphone.")
        print("   Audio from headphones/speakers will NOT be captured.")
        return 0

    else:
        print("\nExiting...")
        return 0

if __name__ == '__main__':
    sys.exit(main())

