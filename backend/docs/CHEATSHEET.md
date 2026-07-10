# Meeting AI - Cheat Sheet

## Installation & Setup

```bash
# Install dependencies
cd /var/www/html/projects/python/meeting_ai
bash install.sh

# Activate virtual environment
source venv/bin/activate

# Deactivate when done
deactivate
```

## Main Commands

### Start Recording
```bash
# Interactive CLI menu
python3 -m meeting_ai.main

# Or directly with Python
python3 -m meeting_ai.main
```

### CLI Menu Options

When you run `python3 -m meeting_ai.main`, the main menu options are:

1. Start recording meeting
2. List audio devices
3. Set transcription language
4. Run scripts (choose one script or run all scripts in `scripts/`)
5. Run all tests (runs test suite in `tests/`)
6. Exit

For scripts that require a session/audio folder argument, the CLI detects it and prompts you to choose from folders in `../transcripts/`.

### Utilities

```bash
# Transcribe one standalone audio file into a transcript session
python3 scripts/transcribe_file.py --input /path/to/audio.wav

# Check system audio configuration
python3 scripts/diagnose.py

# Guided setup for loopback/system audio capture
python3 scripts/setup_audio.py

# List audio devices
python3 -c "from meeting_ai.shared.audio import devices; devices.list_devices()"

# Resume pending chunk files for one session
python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>

# Inspect generated chunk files for one session
python3 scripts/inspect_audio_chunks.py ../transcripts/<session_name>

# Validate speaker consistency in transcripts
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>

# Deep-dive speaker embedding debug analysis
python3 scripts/analyze_speaker_embeddings.py

# Project-specific verification helper
python3 scripts/verify_fix.py

# Manage saved transcripts
python3 scripts/manage_transcripts.py list                          # List all sessions
python3 scripts/manage_transcripts.py show --session <name>         # View session
python3 scripts/manage_transcripts.py search --query "text"         # Search transcripts
python3 scripts/manage_transcripts.py export --session <name> --format json  # Export to JSON
python3 scripts/manage_transcripts.py stats                         # Overall statistics
```

## Common Tasks

### Setup System Audio Capture (Required for "Others' Voice")

```bash
# Create loopback device (if not exists)
pactl load-module module-loopback latency_msec=1

# Verify it's created
pactl list short sources
```

### Configure Whisper Model

Edit `config.yaml`:

```yaml
whisper:
  model: base.en        # Example: tiny.en | base.en | small.en | medium.en
  device: cpu           # Example: cpu | cuda
```

### Adjust Audio Quality

Edit `config.yaml`:

- `audio.sample_rate`: for example `8000`, `16000`, or `44100`
- `audio.channels`: for example `1` (mono) or `2` (stereo input)
- `audio.chunk_seconds`: legacy fallback used by rotation defaults
- `recording.rotate_min_seconds`: lower values rotate earlier
- `recording.rotate_force_max_seconds`: hard upper bound for chunk duration

### Change Output Directory

Edit `config.yaml`:

```yaml
recording:
  output_dir: /path/to/transcripts
```

Or pass to Writer:

```python
from meeting_ai.shared.transcript.writer import Writer
writer = Writer(output_dir='/my/custom/path')
```

## Viewing Transcripts

### View Latest Transcript

```bash
# Find latest session
ls -lt ../transcripts/ | head -2

# View markdown
cat ../transcripts/<session_name>/transcript.md | less

# View JSON
cat ../transcripts/<session_name>/transcript.json | python3 -m json.tool
```

### Search Transcripts

```bash
# Search across all sessions
python3 scripts/manage_transcripts.py search --query "important phrase"

# Or use grep
grep -r "phrase" ../transcripts/
```

### Export to Plain Text

```bash
# Use manage_transcripts
python3 scripts/manage_transcripts.py export --session <name> --format txt

# Or convert manually
pandoc ../transcripts/<session>/transcript.md -t plain -o output.txt
```

## Troubleshooting

### Validate Speaker Consistency

After recording a multi-speaker meeting, check if speakers are correctly identified:

```bash
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>
```

**Example Output:**
```
======================================================================
Speaker Consistency Analysis: my_meeting
======================================================================

📊 Found 3 speaker label(s):

  [Speaker-1] 5 segment(s) (~1.2m)
    • "Hello, this is the first speaker..."
    • "I'll say more later..."
  [Speaker-2] 3 segment(s) (~0.8m)
    • "Yes, I agree with you..."
  [Speaker-3] 2 segment(s) (~0.4m)
    • "What about this approach?..."

✅ All segments have speaker labels (diarization was active).

======================================================================
💡 To improve consistency:
   • Ensure PYANNOTE_AUTH_TOKEN or HF_TOKEN is set
   • Check config.yaml: whisper.pyannote_auth_token
   • Longer speaker turns = more distinctive profiles
======================================================================
```

**What to look for:**
- ✅ Multiple distinct `[Speaker-X]` labels = Diarization is working
- ⚠️ All segments under one speaker = Different people were merged (improve audio clarity or threshold)
- ⚠️ `[unlabeled]` segments = Diarization not enabled (set `PYANNOTE_AUTH_TOKEN`)

### Issue: "Only Recording My Voice"

```bash
# Check devices
python3 scripts/diagnose.py

# List devices manually
python3 -c "from meeting_ai.shared.audio import devices; devices.list_devices()"

# Restart audio system
systemctl --user restart pulseaudio
# or
systemctl --user restart pipewire
```

### Issue: "Only Recording My Voice"

```bash
# Create loopback device
pactl load-module module-loopback latency_msec=1

# Verify
pactl list short sources | grep -i loop
```

### Issue: High CPU Usage

```bash
# Use smaller model
# Edit config.yaml: model: tiny.en

# Or reduce chunk size
# Edit config.yaml: recording.rotate_min_seconds: 30
#                   recording.rotate_force_max_seconds: 60
```

### Issue: Out of Memory

```bash
# Reduce batch size or use smaller model
# Edit config.yaml:
whisper:
  model: tiny.en
  batch_size: 12
```

### Issue: Slow Transcription

```bash
# Use GPU if available
# Edit config.yaml: device: cuda

# Or reduce accuracy for speed
# Edit config.yaml: model: tiny.en
```

## Python API Quick Reference

### Basic Recording

```python
from meeting_ai.cli.main import MeetingRecorder

app = MeetingRecorder(model='base.en', use_system_audio=True)
app.start_recording(session_name='My Meeting')
```

### List Audio Devices

```python
from meeting_ai.shared.audio import list_devices, find_microphone, find_loopback_device

list_devices()
mic_id, mic_info = find_microphone()
loop_id, loop_info = find_loopback_device()
```

### Record and Transcribe

```python
from meeting_ai.cli.main import MeetingRecorder

app = MeetingRecorder(model='base.en', language='auto', use_system_audio=True)
app.start_recording(session_name='My Meeting')
```

### Save Transcripts

```python
from meeting_ai.shared.transcript.writer import Writer

writer = Writer(session_name='Meeting')
writer.add_segment("Hello everyone", start_time=0)
writer.save_json()

stats = writer.get_stats()
print(f"Segments: {stats['segment_count']}")
print(f"Words: {stats['word_count']}")
```

## Directory Structure Quick Reference

```
meeting_ai/
├── src/meeting_ai/
│   ├── shared/audio/       # Recording components
│   ├── shared/whisper/     # Transcription engine
│   ├── shared/transcript/  # Output management
│   ├── ui/            # User interface
│   └── utils/         # Helpers
├── transcripts/        # Saved meetings (auto-created)
├── config.yaml         # Settings
├── requirements.txt    # Dependencies
├── install.sh         # Setup script
├── scripts/diagnose.py        # System check
├── scripts/manage_transcripts.py  # Transcript manager
└── README.md          # Full documentation
```

## File Locations

```
User's current directory
├── transcripts/
│   └── YYYYMMDD_HHMMSS/  or  <custom_name>/
│       ├── transcript.md     ← Human-readable
│       ├── transcript.json   ← Machine-readable  
│       └── summary.md        ← Quick summary
```

## Performance Tips

1. **Faster transcription**:
   - Use `model: tiny.en`
   - Use `recording.rotate_min_seconds: 30`
   - Use `recording.rotate_force_max_seconds: 60`
   - Enable GPU: `device: cuda`

2. **Better accuracy**:
   - Use `model: small.en` or `medium.en`
   - Use larger rotation windows (for example `120/240`)
   - Ensure quiet environment

3. **Lower memory usage**:
   - Use `model: tiny.en`
   - Reduce `batch_size` in config
   - Close other applications

4. **Capture both voices**:
   - Must have loopback device
   - Set `use_system_audio: true`
   - Both channels will be recorded

## Configuration Presets

### High-Speed (Fastest Transcription)
```yaml
whisper:
  model: tiny.en
  device: cpu
  compute_type: int8
recording:
  rotate_min_seconds: 30.0
  rotate_force_max_seconds: 60.0
```

### Balanced (Default)
```yaml
whisper:
  model: base.en
  device: cpu
  compute_type: int8
recording:
  rotate_min_seconds: 60.0
  rotate_force_max_seconds: 120.0
```

### High-Accuracy (Best Quality)
```yaml
whisper:
  model: medium.en
  device: cuda
  compute_type: float16
recording:
  rotate_min_seconds: 120.0
  rotate_force_max_seconds: 240.0
```

### GPU Optimized (CUDA)
```yaml
whisper:
  model: base.en
  device: cuda
  compute_type: int8
```

## Environment Variables

```bash
# Force CPU usage (ignores GPU)
CUDA_VISIBLE_DEVICES="" python3 -m meeting_ai.main

# Increase logging verbosity
LOG_LEVEL=DEBUG python3 -m meeting_ai.main

# Set different transcripts directory
TRANSCRIPTS_DIR=/path/to/transcripts python3 -m meeting_ai.main
```

## Database of Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| No input | Mic not detected | Run `scripts/diagnose.py` |
| No system audio | Loopback missing | `pactl load-module module-loopback` |
| Slow | CPU bottleneck | Use smaller model or GPU |
| OOM error | Too much buffering | Reduce batch_size |
| Missing module | Incomplete install | Run `bash install.sh` |
| Permission denied | Wrong permissions | `chmod +x *.py *.sh` |

## Keyboard Shortcuts

- **Ctrl+C** - Stop recording and drain pending transcription before exit
- **Enter** - Confirm selection in menu
- **Ctrl+Z** - Background (not recommended)

## File Extensions

- `.md` - Markdown transcript (human-readable)
- `.json` - JSON transcript (machine-readable)
- `.md` - Markdown summary (generated summary text)
- `.yaml` - Configuration file
- `.py` - Python source code

## Getting Help

```bash
# Full help
python3 -m meeting_ai.main
# Select option 2 to see devices

# System diagnostics
python3 scripts/diagnose.py

# Transcript management help
python3 scripts/manage_transcripts.py --help

# Check documentation
cat README.md | less
cat QUICKSTART.md | less
cat ARCHITECTURE.md | less
```

## Emergency Restart Audio System

```bash
# Kill audio services (CAREFUL!)
killall pulseaudio

# Or restart PipeWire
systemctl --user restart pipewire

# Wait and try again
sleep 2
python3 -m meeting_ai.main
```

## Uninstall / Cleanup

```bash
# Remove virtual environment
rm -rf venv/

# Remove transcripts (CAUTION!)
rm -rf transcripts/

# Clear Python cache
find . -type d -name __pycache__ -exec rm -r {} +
find . -name "*.pyc" -delete
```

---

**Quick Links:**
- 📖 Full Documentation: `docs/README.md`
- ⚡ Quick Start: `docs/QUICKSTART.md`
- 🏗️ Architecture: `docs/ARCHITECTURE.md`
- ✅ Implementation: `docs/IMPLEMENTATION.md`
- 🔧 This Cheat Sheet: `docs/CHEATSHEET.md`

Use this file as a command and troubleshooting reference. 📋

