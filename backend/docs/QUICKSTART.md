# Quick Start Guide

Get Meeting AI up and running in 5 minutes!

## 1. Installation (2 minutes)

```bash
cd /var/www/html/projects/python/meeting_ai

# Run installation script
bash install.sh

# Activate virtual environment
source venv/bin/activate

# Run setup script to configure loopback
python3 scripts/setup_audio.py

# Check system audio configuration
python3 scripts/diagnose.py
```

## 2. Check Audio Devices (1 minute)

```bash
python3 -m meeting_ai.main
```

When prompted, select option **2** to list available audio devices.

You should see output like:

```
[0] Built-in Audio Analog Stereo
    Channels: In=2, Out=0
    Sample Rate: 48000 Hz

[1] Microphone USB Audio Device
    Channels: In=2, Out=0
    Sample Rate: 44100 Hz
    >>> DEFAULT INPUT DEVICE <<<

[2] Speakers (HDMI)
    Channels: In=0, Out=2
    Sample Rate: 48000 Hz
    >>> DEFAULT OUTPUT DEVICE <<<

[3] Loopback
    Channels: In=2, Out=0
    Sample Rate: 48000 Hz
```

**Key things to note:**
- Find a device with input channels (your microphone) - usually marked as DEFAULT INPUT
- Look for "Loopback" device (captures system audio - what others say)
- Devices with In>0 are for recording, Out>0 are for playback

## 3. First Recording (2 minutes)

```bash
python3 -m meeting_ai.main
```

Select option **1** to start recording:

```
Select option (1-6): 1
Enter session name (or press Enter for auto-generated): My First Meeting
```

Optional before recording: choose option **3** to set language.

```
Select option (1-6): 3
Language [en]: auto
```

If you set `auto`, Meeting AI detects the spoken language from the first interventions.

### Optional: Run utility scripts from menu

Use option **4** in the main menu to open the scripts list. Then choose:
- A script number to execute one script
- `A` to execute all scripts
- `B` to return to the main menu

If the selected script expects a session/audio folder argument, the CLI automatically shows available folders from `../transcripts/` so you can select the correct one.

### Optional: Run scripts directly from command line

```bash
# Transcribe one standalone audio or video file (video audio is extracted automatically)
python3 scripts/transcribe_file.py --input /path/to/audio.wav
python3 scripts/transcribe_file.py --input /path/to/video.mp4

# Process pending chunks for an existing session
python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>

# Inspect chunk files for a session
python3 scripts/inspect_audio_chunks.py ../transcripts/<session_name>

# Validate speaker consistency
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>

# Diagnose/setup helpers
python3 scripts/diagnose.py
python3 scripts/setup_audio.py

# Transcript management
python3 scripts/manage_transcripts.py list

# Advanced diagnostics
python3 scripts/analyze_speaker_embeddings.py
python3 scripts/verify_fix.py
```

### Optional: Run all tests from menu

Use option **5** in the main menu to run the full test suite from `tests/`.

The app will start recording. You'll see output like:

```
[00:00:05] Hello, can you hear me?
[00:00:12] Yes, I can hear you
[00:00:20] Let's start the meeting
```

### To stop recording:
Press **Ctrl+C**

### To review your transcript:
```bash
# List saved sessions
ls -la ../transcripts/

# View markdown transcript
cat ../transcripts/My_First_Meeting/transcript.md

# View JSON data
cat ../transcripts/My_First_Meeting/transcript.json
```

The generated `transcript.md` header now includes:
- Session language (manual or auto-detected)
- Microphone device used
- System audio capture source used (or disabled reason)

## Common Issues & Solutions

### "No audio devices found"
- Check audio system is running
- Run: `pactl list short devices`
- Restart PulseAudio: `systemctl --user restart pulseaudio`

### "Only recording my voice, not others"
- You need a loopback device configured
- System audio won't be captured without it
- The app will still work, just recording only your input

### "Recording is very slow / CPU at 100%"
- Use a smaller model: edit `config.yaml`
- Change `model: base.en` to `model: tiny.en`

### "Python module not found"
- Make sure you activated venv: `source venv/bin/activate`
- Reinstall: `bash install.sh`

## Next Steps

1. **Customize Settings**: Edit `config.yaml`
   - Change model size for speed/accuracy tradeoff
   - Adjust audio sample rate
   - Configure output directory

2. **Automate Recording**: Create a wrapper script
   - Schedule regular meetings
   - Auto-save to specific directory

3. **Process Transcripts**: Use the output files
   - `transcript.md` for human reading
   - `transcript.json` for programmatic access

## Tips for Best Results

✓ **Quiet environment**: Less background noise = better transcription
✓ **Clear speech**: Speak clearly and not too fast
✓ **Stable connection**: For meetings, ensure good internet
✓ **Headphones optional**: Works with or without them
✓ **First use**: Allow time for Whisper model to download (~140MB for base.en)

## Need Help?

- Check **docs/README.md** for detailed documentation
- Review **config.yaml** comments for all options
- Check **transcripts/** folder for sample output

You are ready to run recording sessions with the current setup.

