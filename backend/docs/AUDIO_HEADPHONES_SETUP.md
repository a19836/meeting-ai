# Audio from Headphones/Speakers - Setup Guide

## The Issue You Identified ✓

You're correct! The application **cannot capture audio from headphones** by default because:

### What The App CAN Capture
✅ **Microphone input** - Your voice through your microphone
✅ **System audio (with loopback)** - Audio played through speakers/headphones

### What The App CANNOT Capture Without Setup
❌ **Headphone audio** - Without a loopback device configured
❌ **System audio from other applications** - Like Zoom, Skype, Google Meet calls

### Why This Happens
When someone talks to you through headphones (e.g., in a Zoom call):
- The audio plays through your **headphones/speaker output**
- Your **microphone only picks up your voice**, not what plays through headphones
- To capture it, you need **"system audio loopback"** - a virtual cable that feeds audio output back to recording input

---

## Solution: Create a Loopback Device

### Automatic Setup (Recommended)
Run the audio setup helper:

```bash
source venv/bin/activate
python3 scripts/setup_audio.py
```

This script will:
1. Show your current audio devices
2. Check if loopback exists
3. Automatically create one if needed
4. Verify the setup works

### Manual Setup (PulseAudio)

```bash
# Create loopback device (temporary - lasts until reboot)
pactl load-module module-loopback latency_msec=1

# To make it permanent, edit ~/.config/pulse/default.pa:
# Add this line at the end:
load-module module-loopback latency_msec=1
```

### Manual Setup (PipeWire)

```bash
# List PipeWire nodes
pw-dump

# Create a loopback node
pw-link -l  # List ports
pw-link [output port] [input port]
```

---

## How Audio Capture Works

### With Microphone Only (Current)
```
Voice Call (Zoom, Skype, etc)
         ↓
    Headphones
         ↓
    [Loopback Missing]
         ↓
    Audio NOT captured
         ↓
    Your microphone
         ↓
    Meeting AI records ONLY YOUR VOICE
```

### With Loopback Device (Configured)
```
Voice Call (Zoom, Skype, etc)
         ↓
    Headphones/Speakers
         ↓
    Loopback Device (virtual cable)
         ↓
    System Audio Input
         ↓
    ┌─────────────────┐
    │  Meeting AI     │
    ├─────────────────┤
    │ Mixer           │
    └─────────────────┘
         ↓       ↓
    Mic + System Audio
         ↓
    Transcription
         ↓
    BOTH voices captured ✓
```

---

## Verification

### Check If Loopback Exists
```bash
# PulseAudio
pactl list sources | grep -i loopback

# PipeWire  
pw-dump | grep -i loopback

# Or use our diagnostic
source venv/bin/activate
python3 scripts/diagnose.py
```

### Test Audio Capture
```bash
source venv/bin/activate
python3 -m meeting_ai.main
# Select option 2 to list audio devices
# Look for devices with "loopback", "monitor", "stereo mix", etc.
```

---

## System Audio Sources by Name

Different systems use different names for system audio:

**PulseAudio/PipeWire:**
- `Loopback`
- `Monitor of Built-in Audio`
- `Stereo Mix`
- `Wave Out Mix`
- `What U Hear`
- `System Audio`

**Windows:**
- `Stereo Mix`
- `Wave Out Mix`
- `Line In`

**macOS:**
- `Multi-output Device`
- `BlackHole` (third-party)

---

## Troubleshooting

### Loopback Device Not Working

**Issue:** Created loopback but still no audio from headphones

**Solutions:**
1. Restart PulseAudio:
   ```bash
   systemctl --user restart pulseaudio
   ```

2. Restart PipeWire:
   ```bash
   systemctl --user restart pipewire
   ```

3. Unload and reload loopback:
   ```bash
   pactl unload-module module-loopback
   pactl load-module module-loopback latency_msec=1
   ```

4. Check device levels:
   ```bash
   pavucontrol  # PulseAudio volume control
   ```

### Audio Levels Too Low

Make sure:
1. Call volume is not muted
2. System volume is sufficient
3. Loopback device recording level is set to 100%

Check with:
```bash
alsamixer  # ALSA mixer
pavucontrol  # PulseAudio
qpwgraph    # PipeWire
```

### Multiple Audio Devices

If you have multiple output devices (speakers + headphones):
- The loopback captures from **default output only**
- To capture from both, you may need **multiple loopbacks** or **routing configuration**

---

## Relevant Components

`src/meeting_ai/shared/audio/devices.py` handles system audio device detection with:
- More search keywords for loopback detection
- Fallback to speaker/headphone devices
- Better logging of found devices

`scripts/setup_audio.py` provides automatic loopback setup for supported systems

---

## For Your Recording Sessions

Now that you understand how audio capture works:

### To Record Both Voices
1. Make sure loopback device is created:
   ```bash
   python3 scripts/setup_audio.py
   ```

2. Start the application:
   ```bash
   python3 -m meeting_ai.main
   ```

3. The transcripts include:
   - ✅ Your voice (microphone)
   - ✅ Others' voices (loopback from headphones)

### To Record Only Your Voice
- Don't set up loopback
- Or configure app to not use system audio
- Only microphone will be recorded

---

## Advanced: No Audio from Calls at All?

If loopback is set up but you're still not capturing others' voices, the issue might be:

1. **Application playing audio directly** (not through system audio)
   - Some apps bypass PulseAudio/PipeWire
   - No solution except capturing the app's audio stream directly

2. **Different audio output device**
   - Call audio goes to headphones
   - Loopback captures from speakers
   - Solution: Set all audio to use same device

3. **Muted or very low**
   - Check call app volume
   - Check system volume
   - Check loopback recording level

---

## Quick Reference

| Task | Command |
|------|---------|
| Check devices | `python3 scripts/diagnose.py` |
| List audio devices | `pactl list short sources` |
| Create loopback (PulseAudio) | `pactl load-module module-loopback latency_msec=1` |
| Setup audio (auto) | `python3 scripts/setup_audio.py` |
| Record with both voices | `python3 -m meeting_ai.main` (with loopback) |
| Check audio levels | `pavucontrol` or `alsamixer` |
| Restart PulseAudio | `systemctl --user restart pulseaudio` |

---

## Summary

- Without loopback, headphone/speaker output is not captured
- Loopback setup enables system-audio capture
- Automatic setup is available with `python3 scripts/setup_audio.py`
- With loopback configured, transcripts include microphone + system audio

