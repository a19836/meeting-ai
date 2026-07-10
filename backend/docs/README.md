nl# Meeting AI - Real-time Meeting Transcription

A Python application that captures and transcribes meetings in real-time, capturing both your microphone input and system audio (what others say to you). Perfect for recording online meetings, calls, and conferences with automatic transcription.

## Features

✅ **Real-time Audio Capture**
- Records both microphone input (your voice) and system audio (others speaking)
- Works with or without headphones
- Automatically detects and uses available audio devices
- Supports multiple audio sources simultaneously

✅ **Durable File-Backed Transcription Pipeline**
- Saves closed audio chunk files to disk before transcription
- Transcribes chunk files sequentially, one by one, in filename order
- Preserves processed chunk files by default for inspection and recovery (`delete_chunks_after_transcription: false`)
- Leaves pending files on disk for crash recovery if the app stops unexpectedly
- Records microphone and system audio as separate chunk files, then merges by timestamp
- Rotates chunk files at silence boundaries to reduce sentence cuts

✅ **Fast Whisper Integration**
- Uses OpenAI's Whisper for accurate transcription
- Optimized with faster-whisper for CPU efficiency
- Sequential chunk transcription with configurable chunk sizes
- Multilingual support with optional auto language detection

✅ **Smart Transcript Management**
- Saves transcripts in multiple formats (Markdown, JSON)
- Timestamped segments for easy reference
- Organized session folders with automatic naming
- Formatted and cleaned text output

✅ **User-Friendly CLI**
- Interactive menu interface
- Device management and configuration
- Real-time transcription display
- Session statistics and reporting

## System Requirements

- **OS**: Linux (optimized for systems using PipeWire/PulseAudio)
- **Python**: 3.8+
- **RAM**: 4GB minimum (8GB recommended for better performance)
- **Audio Setup**: Microphone and system audio routing configured

## Installation

If you need a focused Ubuntu/Linux package install guide, use `docs/LINUX_SETUP.md`.

### 1. Prerequisites

Install system dependencies:

```bash
# For Debian/Ubuntu
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-dev \
    portaudio19-dev \
    pipewire \
    pipewire-audio-client-libraries

# For Fedora
sudo dnf install -y \
    python3 \
    python3-devel \
    portaudio-devel \
    pipewire \
    pipewire-libs
```

### 2. Clone and Setup Project

```bash
cd /var/www/html/projects/python/meeting_ai

# Install Python dependencies
pip install -r requirements.txt

# Or use the installation script
bash install.sh
```

### Quick Start Commands

After installation, run these commands in order:

```bash
source venv/bin/activate
python3 scripts/diagnose.py
python3 -m meeting_ai.main
```

### Quick Commands Reference

```bash
# Setup
bash install.sh
source venv/bin/activate

# Audio checks
python3 scripts/diagnose.py
python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"

# Recording
python3 -m meeting_ai.main

# Transcript management
python3 scripts/manage_transcripts.py list
python3 scripts/manage_transcripts.py show --session <name>
python3 scripts/manage_transcripts.py search --query "text"
python3 scripts/manage_transcripts.py stats
```

### Docker (Linux host) Quick Start Commands

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build backend
docker compose up -d backend
curl http://127.0.0.1:8000/health
```

### Docker Audio Checks and Other Checks

```bash
# Host audio checks
pactl info
pactl list short sources
pactl list short sources | grep -i monitor

# Container audio checks
docker compose exec backend pactl info
docker compose exec backend pactl list short sources
docker compose exec backend python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"

# Other checks
docker compose ps
docker compose logs --tail 100 backend
docker compose exec backend sh -lc "test -w /app/transcripts && echo transcripts_writable"
```

For full container instructions, see `docs/DOCKER_LINUX.md`.

### 3. Configure Audio Devices

Before first use, identify your audio devices:

```bash
python3 -m meeting_ai.main
# Select option 2 to list audio devices
```

The output will show:
- Device ID (in brackets)
- Device name
- Input/Output channels
- Default devices (marked with >>>)

**Important**: Ensure you have:
1. A microphone or input device selected
2. System audio loopback device available (for capturing system audio)

## Configuration

Edit `config.yaml` to customize:

```yaml
audio:
  sample_rate: 16000        # Audio sample rate (Hz)
  channels: 2               # 2 for stereo, 1 for mono
  chunk_seconds: 300        # Legacy fallback value used by rotation defaults
  
whisper:
  model: base.en           # Model size: tiny.en, base.en, small.en, medium.en
  language: auto           # auto (detect from first spoken chunk) or fixed code like en/pt/es
  device: cpu              # cpu or cuda (if GPU available)
  compute_type: int8       # int8, int16, float16, float32
  
recording:
  output_dir: ../transcripts  # Where to save transcripts (repo root)
  delete_chunks_after_transcription: false
  separate_source_files: true   # true: one file per source; false: one mixed file
  rotate_min_seconds: 60.0
  rotate_silence_seconds: 0.8
  rotate_force_max_seconds: 120.0
```

### Source File Mode

- `recording.separate_source_files: true` (default) saves separate chunk files per source (for example `microphone` and `system_audio`).
- `recording.separate_source_files: false` saves a single mixed chunk file (`mixed`) combining active sources.

Example for single-file mode:

```yaml
recording:
  separate_source_files: false
```

**Model Sizes** (larger = more accurate but slower):
- `tiny.en`: ~39M, fastest
- `base.en`: ~140M, good balance (default)
- `small.en`: ~483M, better accuracy
- `medium.en`: ~1.5G, best accuracy

## Usage

### Basic Usage

```bash
python3 -m meeting_ai.main
```

This opens an interactive menu:

```
============================================================
Meeting AI - Real-time Meeting Transcription
============================================================
1. Start recording meeting
2. List audio devices
3. Set transcription language (current: auto)
4. Run scripts
5. Run all tests
6. Exit
============================================================
```

Menu options **4** and **5** are maintenance shortcuts:
- **Run scripts** opens a sub-menu with all files in `scripts/`, so you can run one script or all scripts. If the selected script needs a session/audio folder input, the CLI shows available folders from `../transcripts/` and lets you choose one.
- **Run all tests** executes the full test suite in `tests/`.

### Starting a Recording

1. Select option **1** to start recording
2. Optionally enter a session name (or press Enter for auto-generated timestamp)
3. Audio will be captured into on-disk chunk files first, then transcribed chunk-by-chunk
4. Press **Ctrl+C** to stop recording (the app then drains pending transcription work before exit)

### Output

Transcripts are saved in `../transcripts/` directory organized by session:

```
../transcripts/
├── 20240629_143022/              # Auto-generated session folder
│   ├── audio_chunks/
│   │   ├── pending/              # Closed WAV chunks waiting for transcription
│   │   ├── processing/           # Chunk currently being transcribed
│   │   └── failed/               # Chunks that failed and need inspection
│   ├── transcript.md             # Formatted transcript with timestamps
│   ├── transcript.json           # Structured data
│   └── summary.md                # Session summary
└── my_meeting/                   # Custom named session
    ├── transcript.md
    ├── transcript.json
    └── summary.md
```

### Example Transcript Output

**transcript.md**:
```markdown
# Meeting Transcript
Generated: 2024-06-29 14:30:22
Session: 20240629_143022

---

## Transcription

[00:00:05] Hello, can you hear me?

[00:00:08] Yes, I can hear you clearly.

[00:00:12] Great! Let's start with the agenda.
```

## Troubleshooting

### No audio devices found

```bash
# Check if PipeWire/PulseAudio is running
pactl list short devices

# Restart audio service
systemctl --user restart pulseaudio
# or
systemctl --user restart pipewire
```

### No system audio captured

System audio capture requires proper loopback device setup:

```bash
# Create loopback device (PipeWire)
pactl load-module module-loopback latency_msec=1

# Check available devices
pactl list short sources
```

### High CPU usage

- Use a smaller Whisper model (tiny.en or base.en)
- Reduce `recording.rotate_min_seconds` / `recording.rotate_force_max_seconds` in config.yaml
- Enable GPU if available (change device to cuda)

### Why this pipeline is safer than direct live transcription

The default flow is:

1. Record audio
2. Save each finished chunk to disk
3. Transcribe the finished file
4. Keep files by default (or delete after success if enabled)

This is slightly more delayed than pure in-memory streaming, but it is much
safer when your priority is **not losing audio**.

If the app stops unexpectedly and leaves chunk files behind, you can process
them later with:

```bash
source venv/bin/activate
python scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>
```

### Whisper model download issues

Models are downloaded automatically on first use. If it fails:

```bash
# Download model manually
python3 -c "from faster_whisper import WhisperModel; \
WhisperModel('base.en', device='cpu', compute_type='int8')"
```

## Architecture

```
meeting_ai/
├── src/meeting_ai/
│   ├── audio/          # Audio capture and mixing
│   │   ├── recorder.py    # Main audio recorder
│   │   ├── devices.py     # Device detection
│   │   ├── mixer.py       # Audio mixing
│   │   └── pipewire.py    # PipeWire integration
│   ├── whisper/        # Transcription engine
│   │   ├── engine.py      # Whisper model wrapper
│   │   └── streaming.py   # Real-time transcription
│   ├── transcript/     # Output and formatting
│   │   ├── writer.py      # File writing
│   │   ├── formatter.py   # Text formatting
│   │   └── timestamps.py  # Timestamp management
│   ├── ui/            # User interface
│   │   └── cli.py         # Command-line interface
│   └── utils/         # Utilities
│       └── logger.py      # Logging setup
├── config.yaml        # Configuration file
└── ../transcripts/    # Output directory at repo root (auto-created)
```

## How It Works

1. **Audio Capture**: Records microphone and system audio as separate source streams
2. **Chunk Rotation**: Buffers per source and writes silence-aware chunk files to disk
3. **File Queue**: Processes chunk files from `pending/` sequentially in filename order
4. **Transcription**: Whisper transcribes each closed chunk (with optional diarization)
5. **Output**: Saves merged, timestamped segments to Markdown and JSON

## Performance Tips

- **Use GPU**: If you have NVIDIA GPU, install CUDA and set device to `cuda`
- **Smaller Model**: Use `tiny.en` or `base.en` for real-time transcription
- **Reduce Chunk Size**: Decrease `chunk_seconds` for faster transcription
- **Disable System Audio**: If only recording yourself, set `use_system_audio: false`

## Limitations

- Language: Currently optimized for English (.en models)
- Real-time accuracy: First segment may be incomplete
- Continuous recording: Long sessions may require periodic cleanup

## Utilities & Tools

### Script Reference

All script commands below assume you are in the project root with the virtualenv active.

```bash
source venv/bin/activate
```

- `scripts/transcribe_file.py` - transcribe one standalone audio file into a session folder. It also accepts common video files (`.mp4`, `.avi`, `.mkv`, `.mov`, `.flv`, `.wmv`) and auto-extracts audio before transcription.

```bash
python3 scripts/transcribe_file.py --input /path/to/audio.wav
python3 scripts/transcribe_file.py --input /path/to/video.mp4
python3 scripts/transcribe_file.py --input /path/to/audio.wav --session-name my_import --language auto --model base.en
```

- `scripts/process_pending_audio.py` - resume/finish chunk transcription for an existing recorded session.

```bash
python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>
```

- `scripts/inspect_audio_chunks.py` - inspect chunk durations/source balance for one session.

```bash
python3 scripts/inspect_audio_chunks.py ../transcripts/<session_name>
```

- `scripts/validate_speaker_consistency.py` - review speaker-label consistency and distribution.

```bash
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>
```

- `scripts/manage_transcripts.py` - list/search/export transcript sessions.

```bash
python3 scripts/manage_transcripts.py list
python3 scripts/manage_transcripts.py show --session <name>
python3 scripts/manage_transcripts.py search --query "text"
python3 scripts/manage_transcripts.py export --session <name> --format json
python3 scripts/manage_transcripts.py stats
```

- `scripts/diagnose.py` - run environment/audio diagnostics.

```bash
python3 scripts/diagnose.py
```

- `scripts/setup_audio.py` - guided loopback/system-audio setup helper.

```bash
python3 scripts/setup_audio.py
```

- `scripts/analyze_speaker_embeddings.py` - debug/inspect speaker embedding similarity behavior.

```bash
python3 scripts/analyze_speaker_embeddings.py
```

- `scripts/verify_fix.py` - project-specific verification helper for troubleshooting sessions.

```bash
python3 scripts/verify_fix.py
```

### Validate Speaker Consistency

After recording a meeting, validate how well the system identified different speakers:

```bash
python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>
```

This script analyzes your transcript and shows:
- Number of distinct speakers detected
- How many segments each speaker contributed
- Sample text from each speaker
- Whether diarization was active (speaker labels present)

**Example usage:**
```bash
# After recording "my_meeting"
python3 scripts/validate_speaker_consistency.py ../transcripts/my_meeting

# Output:
# Speaker-1: 5 segments (~1.2 minutes)
# Speaker-2: 3 segments (~0.8 minutes)
# Speaker-3: 2 segments (~0.4 minutes)
# ✅ All segments have speaker labels (diarization was active)
```

### Manage Transcripts

List, search, and export all saved meetings:

```bash
# List all sessions
python3 scripts/manage_transcripts.py list

# Show detailed info about a session
python3 scripts/manage_transcripts.py show --session <name>

# Search across all transcripts
python3 scripts/manage_transcripts.py search --query "important phrase"

# Export to different format
python3 scripts/manage_transcripts.py export --session <name> --format json

# Get overall statistics
python3 scripts/manage_transcripts.py stats
```

### Diagnose Audio Setup

Check your audio system configuration:

```bash
# Full system diagnostics
python3 scripts/diagnose.py

# Or list devices only
python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"
```

## Current Capabilities

- Multi-source recording (microphone and system audio)
- File-backed chunk transcription pipeline with crash-safe recovery
- Speaker diarization support (token/license access required)
- Source-aware segment handling and transcript formatting
- Transcript export in Markdown and JSON
- Operational scripts for diagnostics and transcript management

## Getting Started Checklist

1. Run `bash install.sh`
2. Run `source venv/bin/activate`
3. Run `python3 scripts/diagnose.py` to verify audio setup
4. Run `python3 -m meeting_ai.main` to start recording
5. Check `../transcripts/` for output files

## License

This project is provided as-is for personal and commercial use.

## Support

For issues or questions, check the troubleshooting section or examine log output for more details.
