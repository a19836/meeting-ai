# Meeting AI - Current File Index
## 📋 Overview
This document lists all files in the Meeting AI project with their purposes and descriptions.
---
## 🐍 Python Application Code
### Core Entry Point
- **src/meeting_ai/main.py**
  - Application entry point
  - Imports CLI main function
### Audio Capture System (`src/meeting_ai/shared/audio/`)
- **src/meeting_ai/shared/audio/__init__.py**
  - Package initialization with exports
- **src/meeting_ai/shared/audio/recorder.py** ⭐ KEY MODULE
  - Main recording orchestrator
  - Multi-threaded microphone + system audio capture
  - Audio buffering and queuing
  - Functions: `start()`, `stop()`, `get_audio_chunk()`
- **src/meeting_ai/shared/audio/devices.py**
  - Audio device detection and enumeration
  - Microphone auto-detection
  - Loopback device discovery
  - Functions: `list_devices()`, `find_microphone()`, `find_loopback_device()`
- **src/meeting_ai/shared/audio/mixer.py**
  - Multi-source audio mixing
  - Stereo to mono conversion
  - Audio normalization
  - Class: `AudioMixer`
- **src/meeting_ai/shared/audio/pipewire.py**
  - PipeWire system integration
  - Audio source discovery
  - Class: `PipeWireManager`
### Transcription Engine (`src/meeting_ai/shared/whisper/`)
- **src/meeting_ai/shared/whisper/__init__.py**
  - Package initialization with exports
- **src/meeting_ai/shared/whisper/engine.py** ⭐ KEY MODULE
  - Whisper model wrapper
  - Audio transcription
  - Configurable model sizes
  - Class: `Engine`
- **src/meeting_ai/shared/whisper/file_transcriber.py** ⭐ KEY MODULE
  - Sequential file-backed transcription worker
  - Handles pending/processing/failed chunk queue
  - Applies language detection, diarization, and speaker mapping
  - Class: `SequentialFileTranscriber`
- **src/meeting_ai/shared/whisper/streaming.py** ⭐ KEY MODULE
  - Real-time streaming transcriber
  - Background transcription thread
  - Audio buffering and processing
  - Class: `StreamingTranscriber`
### Output Management (`src/meeting_ai/shared/transcript/`)
- **src/meeting_ai/shared/transcript/__init__.py**
  - Package initialization with exports
- **src/meeting_ai/shared/transcript/writer.py** ⭐ KEY MODULE
  - Markdown output generation
  - JSON export functionality
  - Session management
  - Transcript statistics
  - Class: `Writer`
- **src/meeting_ai/shared/transcript/formatter.py**
  - Text cleaning and normalization
  - Timestamp formatting
  - Markdown/JSON formatting
  - Class: `Formatter`
- **src/meeting_ai/shared/transcript/timestamps.py**
  - Recording timing management
  - Segment timestamp generation
  - Elapsed time tracking
  - Class: `TimestampManager`
### User Interface (`src/meeting_ai/cli/`)
- **src/meeting_ai/cli/__init__.py**
  - Package initialization with exports
- **src/meeting_ai/cli/main.py** ⭐ KEY MODULE
  - Interactive CLI menu
  - Recording session management
  - Device listing
  - Session statistics
  - Class: `MeetingRecorder`
### Utilities (`src/meeting_ai/shared/log/`)
- **src/meeting_ai/shared/log/__init__.py**
  - Package initialization with exports
- **src/meeting_ai/shared/log/logger.py**
  - Centralized logging
  - Console output formatting
  - Function: `setup_logger()`
### Application Initialization
- **src/meeting_ai/__init__.py**
  - Marks meeting_ai as Python package
---
## 🔧 Utility Scripts
- **scripts/diagnose.py** ⭐ IMPORTANT
  - System diagnostics tool
  - Audio device checking
  - Configuration validation
  - Troubleshooting helper
  - Run: `python3 scripts/diagnose.py`
- **scripts/manage_transcripts.py** ⭐ IMPORTANT
  - Transcript listing and management
  - Session searching
  - Export functionality
  - Statistics generation
  - Run: `python3 scripts/manage_transcripts.py <command>`
- **scripts/process_pending_audio.py**
  - Resume transcription for pending chunk files
  - Run: `python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>`
- **scripts/transcribe_file.py**
  - Transcribe one standalone audio file into a new transcript session
  - Run: `python3 scripts/transcribe_file.py --input /path/to/audio.wav`
- **scripts/setup_audio.py**
  - Interactive helper for loopback/system-audio setup
  - Run: `python3 scripts/setup_audio.py`
- **scripts/validate_speaker_consistency.py**
  - Analyze speaker-label consistency in saved transcripts
  - Run: `python3 scripts/validate_speaker_consistency.py ../transcripts/<session_name>`
- **scripts/inspect_audio_chunks.py**
  - Inspect chunk durations and source balance in a session
  - Run: `python3 scripts/inspect_audio_chunks.py ../transcripts/<session_name>`
- **scripts/verify_fix.py**
  - Project-specific verification helper script
  - Run: `python3 scripts/verify_fix.py`
---
## ⚙️ Configuration & Setup (3 files)
- **config.yaml** (22 lines) 🎯 MUST REVIEW
  - Audio settings (sample_rate, channels, chunk_seconds)
  - Recording rotation controls (`rotate_min_seconds`, `rotate_force_max_seconds`, etc.)
  - Whisper model configuration (model, language, device, compute_type)
  - Speaker matching + cross-source dedup settings
  - Logging configuration
  - Edit to customize behavior
- **requirements.txt** (8 packages)
  - Python dependencies specification
  - faster-whisper>=0.10.0
  - sounddevice>=0.4.5
  - soundfile>=0.12.1
  - numpy>=1.24.0
  - pyyaml>=6.0
  - scipy>=1.11.0
  - python-dateutil>=2.8.2
  - rich>=13.0.0
- **install.sh** (44 lines) 🎯 RUN FIRST
  - Automated installation script
  - Virtual environment setup
  - Dependency verification
  - Directory creation
  - Run: `bash install.sh`
---
## 📚 Documentation Files
### Essential Reading
- **README.md** 📖 START HERE
  - Complete user documentation
  - Installation instructions
  - Configuration guide
  - Usage examples
  - Troubleshooting section
  - Performance tips
  - Architecture overview
- **QUICKSTART.md** ⚡ 5-MINUTE SETUP
  - Quick start guide
  - Step-by-step instructions
  - Common issues & solutions
  - Usage examples
  - Next steps
### Technical Documentation
- **ARCHITECTURE.md** 🏗️ FOR DEVELOPERS
  - Technical architecture overview
  - Module descriptions
  - Data flow diagrams
  - Threading model
  - Audio processing details
  - Performance optimization
  - Testing guide
- **IMPLEMENTATION.md** ✅ IMPLEMENTATION DETAILS
  - Complete implementation summary
  - Feature overview
  - Getting started guide
  - Troubleshooting
  - Project statistics
### Reference Documentation
- **CHEATSHEET.md** 📋 QUICK REFERENCE
  - Quick reference guide
  - Common commands
  - Configuration presets
  - Emergency procedures
  - API quick reference
  - File locations
- **AUDIO_HEADPHONES_SETUP.md**
  - Loopback and system-audio setup guidance
  - Headphones/speakers capture troubleshooting
---
## 📁 Output Directories
- **../transcripts/** (created after first recording)
  - Contains all recorded meeting sessions
  - Organized by session name or timestamp
  - Each session has:
    - `audio_chunks/pending` - closed chunks waiting for transcription
    - `audio_chunks/processing` - chunks currently in-flight
    - `audio_chunks/failed` - failed chunks for retry/inspection
    - `transcript.md` - Human-readable transcript
    - `transcript.json` - Machine-readable format
    - `summary.md` - Quick summary
---
## 🔍 File Relationships
### Startup Flow
```
main.py
  └─> ui/cli.py (MeetingRecorder)
       ├─> audio/recorder.py
       │   ├─> audio/devices.py
       │   └─> audio/chunk_writer.py
       ├─> whisper/file_transcriber.py
       │   └─> whisper/engine.py
       ├─> transcript/writer.py
       │   ├─> transcript/formatter.py
       │   └─> transcript/timestamps.py
       └─> utils/logger.py
```
### Dependencies
```
recorder.py
  ├─> devices.py
  ├─> pipewire.py
  └─> utils/logger.py
file_transcriber.py
  ├─> engine.py
  ├─> transcript/diarizer.py
  ├─> transcript/speaker_tracker.py
  └─> utils/logger.py
writer.py
  ├─> formatter.py
  ├─> timestamps.py
  └─> utils/logger.py
cli.py (depends on all above)
  ├─> audio/*
  ├─> whisper/*
  ├─> transcript/*
  └─> utils/logger.py
```
---
## 📊 Scope Snapshot
| Category | Scope |
|----------|-------|
| Python Modules | Application packages under `src/meeting_ai/` |
| Utility Scripts | Operational helpers under `scripts/` |
| Config Files | Runtime behavior and dependencies |
| Documentation | User + technical guides under `docs/` |
---
## 🎯 Key Files to Know
### Must-Read First
1. **README.md** - Complete guide
2. **QUICKSTART.md** - Get started fast
3. **config.yaml** - Customize settings
### Must-Run First
1. **install.sh** - Setup environment
2. **scripts/diagnose.py** - Check audio setup
3. **src/meeting_ai/main.py** - Start recording
### Most Important Modules
1. **recorder.py** - Audio capture
2. **file_transcriber.py** - Sequential file-backed transcription
3. **writer.py** - File output
4. **cli.py** - User interface
### For Troubleshooting
1. **scripts/diagnose.py** - System check
2. **scripts/manage_transcripts.py** - Manage output
3. **CHEATSHEET.md** - Quick answers
---
## 🚀 Quick Command Reference
```bash
# Setup
cd /var/www/html/projects/python/meeting_ai
bash install.sh
source venv/bin/activate
# Check system
python3 scripts/diagnose.py
# Run main app
python3 -m meeting_ai.main
# Manage transcripts
python3 scripts/manage_transcripts.py list
python3 scripts/manage_transcripts.py show --session <name>
python3 scripts/manage_transcripts.py search --query "text"
```
---
## 📝 Notes
This index documents the current project layout and where to find operational commands.
