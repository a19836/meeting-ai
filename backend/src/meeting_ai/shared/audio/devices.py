import sounddevice as sd
import json
import subprocess
from meeting_ai.shared.log.logger import logger

def list_devices():
    """List all available audio devices"""
    devices = sd.query_devices()
    print("\n" + "="*80)
    print("AVAILABLE AUDIO DEVICES")
    print("="*80)
    for i, device in enumerate(devices):
        print(f"\n[{i}] {device['name']}")
        print(f"    Channels: In={device['max_input_channels']}, Out={device['max_output_channels']}")
        print(f"    Sample Rate: {device['default_samplerate']} Hz")
        if i == sd.default.device[0]:
            print(f"    >>> DEFAULT INPUT DEVICE <<<")
        if i == sd.default.device[1]:
            print(f"    >>> DEFAULT OUTPUT DEVICE <<<")

    pulse_sources = list_pulseaudio_sources()
    if pulse_sources:
        print("\nPULSEAUDIO / PIPEWIRE SOURCES")
        print("-"*80)
        for source in pulse_sources:
            monitor_tag = " (monitor/system audio)" if source['is_monitor'] else ""
            print(f"- {source['name']}{monitor_tag}")
    print("\n" + "="*80)


def _run_pactl(*args):
    """Run pactl and return stdout, or None when unavailable."""
    try:
        result = subprocess.run(
            ['pactl', *args],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        logger.debug(f"Unable to run pactl {' '.join(args)}: {exc}")
        return None

    if result.returncode != 0:
        stderr = (result.stderr or '').strip()
        if stderr:
            logger.debug(f"pactl {' '.join(args)} failed: {stderr}")
        return None

    return result.stdout


def list_pulseaudio_sources():
    """Return PulseAudio/PipeWire sources known to pactl."""
    stdout = _run_pactl('list', 'short', 'sources')
    if not stdout:
        return []

    sources = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 5:
            parts = line.split()
        if len(parts) < 2:
            continue

        name = parts[1].strip()
        sources.append(
            {
                'index': parts[0].strip(),
                'name': name,
                'driver': parts[2].strip() if len(parts) > 2 else '',
                'sample_spec': parts[3].strip() if len(parts) > 3 else '',
                'state': parts[4].strip() if len(parts) > 4 else '',
                'is_monitor': name.endswith('.monitor') or '.monitor' in name,
            }
        )

    return sources


def find_default_monitor_source():
    """Find the current default sink monitor source for system-audio capture."""
    sources = list_pulseaudio_sources()
    if not sources:
        return None, None

    info_stdout = _run_pactl('info') or ''
    default_sink = None
    for line in info_stdout.splitlines():
        if line.startswith('Default Sink:'):
            default_sink = line.split(':', 1)[1].strip()
            break

    if default_sink:
        preferred_monitor = f"{default_sink}.monitor"
        for source in sources:
            if source['name'] == preferred_monitor:
                return source['name'], source

    for source in sources:
        if source['is_monitor']:
            return source['name'], source

    return None, None

def find_device_by_name(name_pattern):
    """Find a device by name pattern"""
    devices = sd.query_devices()
    for i, device in enumerate(devices):
        if name_pattern.lower() in device['name'].lower():
            return i, device
    return None, None

def find_microphone():
    """Find microphone device - prefer built-in mic or external USB mic"""
    devices = sd.query_devices()

    # Try to find USB microphone first
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            if 'USB' in device['name'].upper() or 'usb' in device['name'].lower():
                logger.info(f"Found USB microphone: {device['name']}")
                return i, device

    # Fall back to default input device
    default_in = sd.default.device[0]
    if default_in is not None and devices[default_in]['max_input_channels'] > 0:
        logger.info(f"Using default input device: {devices[default_in]['name']}")
        return default_in, devices[default_in]

    # Otherwise find first device with input channels
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            logger.info(f"Found microphone: {device['name']}")
            return i, device

    return None, None

def find_loopback_device():
    """Find a loopback device for capturing system audio (headphones/speakers)"""
    devices = sd.query_devices()

    # Priority 1: Look for explicit loopback devices
    for i, device in enumerate(devices):
        name_lower = device['name'].lower()
        if any(x in name_lower for x in ['loopback', 'monitor', 'stereo mix', 'wave out mix', 'what u hear']):
            if device['max_input_channels'] > 0:
                logger.info(f"Found loopback device: {device['name']}")
                return i, device

    # Priority 2: Look for PipeWire outputs that can be used as inputs
    # This captures audio from PipeWire output nodes (speakers/headphones)
    for i, device in enumerate(devices):
        name_lower = device['name'].lower()
        if 'pipewire' in name_lower and 'monitor' in name_lower:
            if device['max_input_channels'] > 0:
                logger.info(f"Found PipeWire monitor device: {device['name']}")
                return i, device

    # Priority 3: Look for Jack audio system devices
    for i, device in enumerate(devices):
        name_lower = device['name'].lower()
        if 'jack' in name_lower and any(x in name_lower for x in ['playback', 'capture', 'monitor']):
            if device['max_input_channels'] > 0:
                logger.info(f"Found Jack device: {device['name']}")
                return i, device

    # No suitable loopback device found - return None instead of falling back to suboptimal devices
    logger.warning("No loopback device found for system audio capture. System audio recording disabled.")
    return None, None

def get_default_devices():
    """Get default input and output devices"""
    return sd.default.device
