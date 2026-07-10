# Meeting AI Implementation Reference

This document describes the current implementation of Meeting AI for recording and transcribing meetings.

## Current Implementation

### 1. **Audio Capture System**
- **Microphone Recording**: Captures your voice with device auto-detection
- **System Audio Recording**: Captures what others say to you
- **Loopback Support**: Integrates with PipeWire/PulseAudio for system audio
- **Audio Mixing**: Intelligently combines multiple audio sources
- **Device Management**: Automatic detection and configuration

**Files:**
- `app/audio/recorder.py` - Main audio recording orchestrator
- `app/audio/devices.py` - Audio device detection and enumeration
- `app/audio/mixer.py` - Audio source mixing
- `app/audio/pipewire.py` - PipeWire system integration

### 2. **Transcription Engine**
- **Whisper Integration**: Uses faster-whisper for fast transcription
- **Sequential File Transcription**: Processes closed chunk files from disk in order
- **Efficient Processing**: CPU-optimized with int8 quantization
- **Crash Recovery**: Pending/processing queue persisted on disk

**Files:**
- `app/whisper/engine.py` - Whisper model wrapper
- `app/whisper/file_transcriber.py` - Sequential file transcriber

### 3. **Transcript Management**
- **Multi-format Output**: Markdown and JSON formats
- **Timestamped Segments**: Every transcription includes precise timing
- **Session Organization**: Automatic session folders with timestamps
- **File Management**: Structured output directory

**Files:**
- `app/transcript/writer.py` - Transcript file writing
- `app/transcript/formatter.py` - Text formatting and cleaning
- `app/transcript/timestamps.py` - Timing management

### 4. **User Interface**
- **Interactive CLI**: User-friendly command-line menu
- **Real-time Display**: Live transcription output during recording
- **Session Management**: Named or auto-generated sessions
- **Device Listing**: Easy audio device discovery
- **Statistics**: Recording summary and statistics

**Files:**
- `app/ui/cli.py` - Main CLI application

### 5. **Utility Tools**
- **Diagnostic Tool**: System health checks and audio device analysis
- **Transcript Manager**: Browse, search, and manage saved transcripts
- **Standalone File Transcription**: Transcribe one audio file from CLI
- **Pending Queue Processing**: Resume unfinished transcription work
- **Chunk Inspection & Speaker Diagnostics**: Analyze chunking and speaker behavior
- **Installation Script**: Automated setup with dependency checking

**Files:**
- `scripts/transcribe_file.py` - Transcribe a standalone audio file
- `scripts/process_pending_audio.py` - Resume pending chunk transcription
- `scripts/inspect_audio_chunks.py` - Inspect chunk files and timing
- `scripts/validate_speaker_consistency.py` - Validate speaker-label consistency
- `scripts/analyze_speaker_embeddings.py` - Speaker embedding diagnostics
- `scripts/diagnose.py` - System diagnostics
- `scripts/manage_transcripts.py` - Transcript management
- `scripts/setup_audio.py` - Audio setup helper
- `scripts/verify_fix.py` - Project verification helper
- `install.sh` - Installation automation

### 6. **Documentation**
- **README.md** - Complete user guide with troubleshooting
- **QUICKSTART.md** - 5-minute quick start guide
- **ARCHITECTURE.md** - Technical design and developer guide
- **This file** - Implementation summary

## Features Overview

| Feature | Availability | Details |
|---------|--------------|---------|
| Record microphone | Available | Captures your voice |
| Record system audio | Available | Captures others' voices |
| Real-time transcription | Available | Near-real-time file-backed queue |
| Markdown output | Available | Human-readable transcripts |
| JSON output | Available | Machine-readable transcripts |
| Device detection | Available | Auto-detect mic and loopback |
| Timestamping | Available | Every segment has timing |
| Session organization | Available | Organized folder structure |
| CLI interface | Available | Interactive user menu |
| Error handling | Available | Graceful error recovery |
| Logging | Available | Detailed logging system |
| Configuration | Available | YAML config with presets |

## Directory Structure

```
backend/
├── src/meeting_ai/
│   ├── __init__.py
│   ├── main.py                    # Entry point
│   ├── api/                       # FastAPI app and routes
│   ├── cli/                       # CLI menus and prompts
│   ├── controllers/               # Coordinator logic
│   ├── models/                    # API/data models
│   ├── services/                  # Shared services
│   └── shared/
│       ├── audio/                 # Recorder, devices, mixing, PipeWire helpers
│       ├── log/                   # Logging
│       ├── transcript/            # File output and diarization
│       └── whisper/               # Whisper wrapper/transcriber
├── tests/                         # Test suite
├── docs/                          # Project documentation
├── scripts/                       # Operational utilities
├── ../transcripts/                # Output directory at repo root (auto-created)
├── config.yaml                    # Configuration
├── requirements.txt               # Dependencies
├── install.sh                     # Setup script
├── pyproject.toml                 # Packaging and tool config
└── setup.py                       # Backward-compatible setup entry
```

## Getting Started

### Quick Setup (3 steps)

```bash
# 1. Install dependencies
cd /var/www/html/projects/python/meeting_ai/backend
bash install.sh

# 2. Activate environment
source venv/bin/activate

# 3. Check audio devices
python3 scripts/diagnose.py
```

### First Recording

```bash
python3 -m meeting_ai.main
# Select option 1 and start recording!
```

## Key Implementation Details

### Audio Processing Pipeline

1. **Input**: Microphone + System Audio captured in separate recorder threads
2. **Conversion**: Each source converted to mono float32 blocks
3. **Buffering**: Per-source blocks pushed to in-memory queue
4. **Rotation**: Silence-aware chunk flush writes WAV + metadata to `pending/`
5. **Queueing**: Sequential transcriber claims files (`pending/` -> `processing/`)
6. **Transcription**: Whisper + optional diarization/speaker mapping
7. **Output**: Segments merged by timestamp and saved to transcript files

### Threading Model

- **Main Thread**: CLI and coordination
- **Microphone Thread**: Captures microphone input
- **System Audio Thread**: Captures system audio
- **Transcriber Thread**: Sequentially processes closed chunk files

### Audio Format

- **Sample Rate**: 16 kHz (Whisper optimized)
- **Channels**: 2 stereo input → 1 mono processing
- **Bit Depth**: 32-bit float (float32)
- **Chunk Rotation**: default `min=60s`, `silence=0.8s`, `force_max=120s`
- **Recorder Block Duration**: default `0.5s` (`stream_block_seconds`)

### Output Organization

```
../transcripts/
├── 20240629_143022/              # Auto-named session
│   ├── audio_chunks/
│   │   ├── pending/              # Closed WAV chunks waiting for transcription
│   │   ├── processing/           # Claimed chunks in-flight
│   │   └── failed/               # Failed chunks for inspection/retry
│   ├── transcript.md             # Markdown with timestamps
│   └── transcript.json           # Structured data
└── Board_Meeting/                # Custom-named session
    ├── audio_chunks/
    ├── transcript.md
    └── transcript.json
```

## Configuration

Edit `config.yaml` to customize:

```yaml
# Audio settings
audio:
  sample_rate: 16000              # Hz
  channels: 2
  chunk_seconds: 300              # Legacy fallback for rotation defaults
  dtype: float32

# Whisper model
whisper:
  model: base.en                  # tiny.en, small.en, medium.en
  language: auto                  # auto-detect or fixed language code
  device: cpu                     # cpu or cuda
  compute_type: int8              # int8, int16, float16, float32

# Recording
recording:
  output_dir: ../transcripts      # Output directory (repo root)
  auto_start: false               # Auto-start on launch
  delete_chunks_after_transcription: false
  rotate_min_seconds: 60.0
  rotate_silence_seconds: 0.8
  rotate_force_max_seconds: 120.0
```

## Usage Examples

### Script Command Reference

```bash
# Standalone file transcription
python3 scripts/transcribe_file.py --input /path/to/audio.wav

# Resume pending chunks in a session
python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>

# Inspect chunk files
python3 scripts/inspect_audio_chunks.py ../transcripts/<session_name>

# Validate speaker consistency
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>

# Manage transcripts
python3 scripts/manage_transcripts.py list

# Diagnose / setup audio
python3 scripts/diagnose.py
python3 scripts/setup_audio.py

# Advanced diagnostics
python3 scripts/analyze_speaker_embeddings.py
python3 scripts/verify_fix.py
```

### Using the CLI (Easiest)

```bash
python3 -m meeting_ai.main
# Interactive menu with options to record, list devices, exit
```

### Programmatic Usage

```python
from meeting_ai.cli.main import MeetingRecorder

app = MeetingRecorder()
app.start_recording(session_name="My Meeting")
```

### Advanced - Direct Component Usage

```python
from meeting_ai.cli.main import MeetingRecorder

# Production path: recorder + file-backed chunk queue + sequential transcriber.
app = MeetingRecorder(model='base.en', language='auto', use_system_audio=True)
app.start_recording(session_name='Meeting')
```

## Troubleshooting

### System Audio Not Recording

System audio capture requires a loopback device. Set up with:

```bash
# Create loopback device
pactl load-module module-loopback latency_msec=1

# Or check if it exists
pactl list short sources
```

### High CPU Usage

1. Use smaller model: Edit `config.yaml`
   ```yaml
   whisper:
     model: tiny.en  # Faster than base.en
   ```

2. Reduce chunk size
3. Enable GPU if available

### Audio Devices Not Found

```bash
# Run diagnostic tool
python3 scripts/diagnose.py

# Check PulseAudio
pactl list short devices
```

## Dependencies

All automatically installed by `install.sh`:

```
faster-whisper>=0.10.0    # Fast Whisper transcription
sounddevice>=0.4.5        # Audio capture
soundfile>=0.12.1         # Audio file I/O
numpy>=1.24.0             # Numerical operations
pyyaml>=6.0               # YAML configuration
scipy>=1.11.0             # Scientific computing
python-dateutil>=2.8.2    # Date utilities
rich>=13.0.0              # Rich console output
```

## Performance Characteristics

| Aspect | Performance |
|--------|-------------|
| Startup time | ~5-10 seconds (Whisper model loading) |
| Transcription latency | Depends on chunk duration/model/device; lower with smaller rotation windows |
| CPU usage | ~40-60% (base.en on CPU) |
| Memory usage | ~500 MB typical |
| Audio quality | 16 kHz mono |

**Optimization Tips:**
- Use `tiny.en` model for faster transcription
- Use `cuda` device if GPU available
- Reduce `recording.rotate_min_seconds`/`rotate_force_max_seconds` for lower latency
- Increase rotation windows for fewer, larger files

## Testing

### Verify Installation

```bash
python3 -c "from meeting_ai.shared.audio.recorder import Recorder; from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber; print('✓ All imports successful')"
```

### Run Diagnostics

```bash
python3 scripts/diagnose.py  # Full system check
```

### List Audio Devices

```bash
python3 -m meeting_ai.main
# Select option 2
```

### Manage Saved Transcripts

```bash
python3 scripts/manage_transcripts.py list              # List sessions
python3 scripts/manage_transcripts.py show --session <name>  # View transcript
python3 scripts/manage_transcripts.py search --query "text"  # Search
python3 scripts/manage_transcripts.py stats             # Overall stats
```

## Supported Models

- **tiny.en** (39M) - Fastest, lower accuracy
- **base.en** (140M) - **Default**, good balance ⭐
- **small.en** (483M) - Better accuracy
- **medium.en** (1.5B) - Best accuracy, slowest

## Next Steps

1. **Install dependencies**: `bash install.sh`
2. **Check audio devices**: `python3 scripts/diagnose.py`
3. **Start recording**: `python3 -m meeting_ai.main`
4. **Review transcripts**: In `transcripts/` folder

## Current Behavior

- Captures audio channels from the local machine during meetings
- Records both microphone input and system audio (when loopback/monitor is available)
- Transcribes to Markdown and JSON transcript files
- Operates with or without headphones
- Provides a CLI workflow plus diagnostic and transcript utilities

## Reference Docs

- `docs/README.md` - complete user documentation
- `docs/QUICKSTART.md` - quick operational setup
- `docs/ARCHITECTURE.md` - technical deep dive

