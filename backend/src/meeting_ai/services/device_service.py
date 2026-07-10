from __future__ import annotations

import sounddevice as sd

from meeting_ai.shared.audio.devices import list_pulseaudio_sources


def get_audio_device_snapshot():
    """Return structured audio device information for CLI and API consumers."""
    devices = []
    default_input, default_output = sd.default.device

    for index, device in enumerate(sd.query_devices()):
        devices.append(
            {
                'index': index,
                'name': device.get('name', ''),
                'max_input_channels': int(device.get('max_input_channels', 0) or 0),
                'max_output_channels': int(device.get('max_output_channels', 0) or 0),
                'default_samplerate': float(device.get('default_samplerate', 0) or 0),
                'is_default_input': index == default_input,
                'is_default_output': index == default_output,
            }
        )

    return {
        'devices': devices,
        'pulse_sources': list_pulseaudio_sources(),
    }


def render_audio_devices(snapshot):
    """Render structured audio device information in the legacy CLI format."""
    lines = ["", "=" * 80, "AVAILABLE AUDIO DEVICES", "=" * 80]

    for device in snapshot.get('devices', []):
        lines.append(f"\n[{device['index']}] {device['name']}")
        lines.append(
            "    Channels: "
            f"In={device['max_input_channels']}, Out={device['max_output_channels']}"
        )
        lines.append(f"    Sample Rate: {device['default_samplerate']} Hz")
        if device.get('is_default_input'):
            lines.append("    >>> DEFAULT INPUT DEVICE <<<")
        if device.get('is_default_output'):
            lines.append("    >>> DEFAULT OUTPUT DEVICE <<<")

    pulse_sources = snapshot.get('pulse_sources', [])
    if pulse_sources:
        lines.extend(["\nPULSEAUDIO / PIPEWIRE SOURCES", "-" * 80])
        for source in pulse_sources:
            monitor_tag = " (monitor/system audio)" if source.get('is_monitor') else ""
            lines.append(f"- {source.get('name', '')}{monitor_tag}")

    lines.extend(["", "=" * 80])
    return "\n".join(lines)

