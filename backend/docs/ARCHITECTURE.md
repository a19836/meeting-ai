# Meeting AI - Architecture & Implementation Guide

## Overview

Meeting AI is a Python-based real-time meeting transcription system that captures audio from multiple sources (microphone + system audio) and transcribes them using OpenAI's Whisper model.

## Architecture

### Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                   MeetingRecorder (Main App)                 │
└────────────┬────────────────────────────────────────────────┘
             │
     ┌───────┴────────┬──────────────────┬──────────────┐
     │                │                  │              │
┌────▼───┐    ┌──────▼──────┐    ┌──────▼─────┐    ┌──▼───────┐
│Recorder│    │Transcriber  │    │   Writer   │    │Timestamps│
└────┬───┘    └──────┬──────┘    └──────┬─────┘    └──────────┘
     │               │                  │
┌────▼───────────────────────────────────────────────┐
│           Audio Processing Pipeline                │
├────────────────────────────────────────────────────┤
│ 1. Audio Input  → Microphone + System Audio       │
│ 2. Mixing       → Combine sources                 │
│ 3. Buffering    → Queue audio chunks              │
│ 4. Transcription→ Whisper Engine                  │
│ 5. Output       → File storage + Console          │
└────────────────────────────────────────────────────┘
```

### Module Structure

#### 1. **src/meeting_ai/shared/audio/** - Audio Capture
- `devices.py` - Device detection and enumeration
- `recorder.py` - Main recorder managing audio streams
- `mixer.py` - Combines audio from multiple sources
- `pipewire.py` - PipeWire/PulseAudio integration

**Key Classes:** `Recorder` (main recording orchestrator), `AudioMixer` (multi-source audio combining), `PipeWireManager` (audio device management).

#### 2. **src/meeting_ai/shared/whisper/** - Transcription Engine
- `engine.py` - Whisper model wrapper
- `streaming.py` - Real-time streaming transcription

**Key Classes:** `Engine` (Whisper initialization/transcription), `SequentialFileTranscriber` (file-backed queue worker), `StreamingTranscriber` (optional in-memory helper).

#### 3. **src/meeting_ai/shared/transcript/** - Output Processing
- `writer.py` - File output management
- `formatter.py` - Text formatting and cleaning
- `timestamps.py` - Timestamp management

**Key Classes:** `Writer` (Markdown/JSON output), `Formatter` (text formatting), `TimestampManager` (recording timing).

#### 4. **src/meeting_ai/cli/** - User Interface
- `main.py` - Command-line interface

**Key Classes:** `MeetingRecorder` (main application controller).

## Data Flow

### Recording Session Flow

```
User starts recording
    ↓
Recorder initialized & starts audio capture
    ├─ Microphone stream (Thread 1)
    └─ System audio stream (Thread 2)
    ↓
Source-tagged blocks placed in recorder queue
    ↓
MeetingRecorder rotates per-source chunks to disk
    ↓
SequentialFileTranscriber claims files from pending/
    ↓
Whisper transcribes file + optional diarization
    ↓
Writer saves to file
    ↓
Display to console
    ↓
User stops (Ctrl+C)
    ↓
Final files saved (Markdown + JSON)
    ↓
Statistics displayed
```

## Threading Model

The application uses **multi-threading** for real-time audio processing:
- Main thread: CLI/UI coordination
- Microphone recording thread: reads from `sounddevice`
- System-audio recording thread: reads from loopback/monitor input
- Audio mixing/rotation work: combines sources and manages chunk boundaries
- Transcription thread: runs Whisper processing

**Thread Safety:**
- Uses Python's `queue.Queue` for thread-safe communication
- Audio buffers use `threading.Lock` where needed
- Flag-based synchronization for start/stop

## Configuration System

Configuration is managed through `config.yaml`:

```yaml
audio:
  sample_rate: 16000          # Hz
  channels: 2                 # Stereo
  chunk_seconds: 300          # Legacy fallback for rotation defaults
  dtype: float32              # Audio format

recording:
  auto_start: false           # Auto-start on launch
  output_dir: ../transcripts  # Transcript directory (repo root)
  delete_chunks_after_transcription: false
  audio_chunks_subdir: audio_chunks
  stream_block_seconds: 0.5
  rotate_min_seconds: 60.0
  rotate_silence_seconds: 0.8
  rotate_force_max_seconds: 120.0

whisper:
  model: base.en              # Model size
  language: auto              # auto or fixed language code
  device: cpu                 # Compute device
  compute_type: int8          # Quantization
  batch_size: 24
  diarization_source: all     # all | system_audio | microphone | none

speaker_matching:
  pyannote_similarity_threshold: 0.95
  fallback_similarity_threshold: 0.90
  chunk_similarity_threshold: 0.95

transcript:
  cross_source_dedup_enabled: true
  cross_source_dedup_window_seconds: 12.0
  cross_source_dedup_similarity: 0.92
  cross_source_dedup_min_chars: 16

logging:
  level: INFO                 # Log level
  format: "custom format"     # Log format
```

## Audio Processing Details

### Sample Chain

1. **Capture**: Raw PCM blocks from microphone + system audio threads
2. **Per-source Buffering**: Queue source-tagged mono float32 blocks
3. **Rotation**: Flush chunk file when `rotate_min_seconds` and trailing silence threshold are met
4. **Force Cap**: Flush at `rotate_force_max_seconds` even without silence
5. **Transcription**: Sequentially process closed files from `pending/`

### Audio Format

- **Sample Rate**: 16,000 Hz (16 kHz) - Whisper optimized
- **Channels**: 2 (stereo) for recording, converted to mono for Whisper
- **Bit Depth**: 32-bit float (float32)
- **Chunk Rotation**: min 60s, silence threshold 0.8s, force max 120s (configurable)
- **Recorder Block Size**: derived from `stream_block_seconds` (default 0.5s)

### File Queue Layout

Closed chunks are written to:

```text
../transcripts/<session>/audio_chunks/
  pending/      # ready for transcription
  processing/   # currently being transcribed
  failed/       # moved here after transcription failure
```

On startup, orphan files left in `processing/` are moved back to `pending/` for recovery.

## Output Formats

### 1. Markdown Transcript (transcript.md)
```markdown
# Meeting Transcript
Generated: 2024-06-29 14:30:22
Session: 20240629_143022

---

## Transcription

[00:00:05] Hello, can you hear me?
[00:00:12] Yes, I can hear you clearly.
```

**Features:**
- Human-readable format
- Timestamps for each segment
- Standard markdown formatting
- Easy to share and search

### 2. JSON Transcript (transcript.json)
```json
[
  {
    "text": "Hello, can you hear me?",
    "start_time": 5.23,
    "end_time": 8.45,
    "timestamp": "2024-06-29T14:30:27.123456",
    "confidence": 0.95
  }
]
```

**Features:**
- Structured data format
- Machine-readable
- Programmatic access
- API-friendly

## Usage Examples

### Basic Recording

```python
from meeting_ai.cli.main import MeetingRecorder

app = MeetingRecorder()
app.start_recording(session_name="Board Meeting")
# Press Ctrl+C to stop
```

### Programmatic Usage

```python
from meeting_ai.cli.main import MeetingRecorder

app = MeetingRecorder(model='base.en', language='auto', use_system_audio=True)
app.start_recording(session_name='Meeting_001')
# Press Ctrl+C to stop; pending chunk transcription is drained before exit.
```

### Device Management

```python
from meeting_ai.shared.audio.devices import list_devices, find_microphone, find_loopback_device

# List all devices
list_devices()

# Find specific devices
mic_id, mic_info = find_microphone()
loop_id, loop_info = find_loopback_device()

print(f"Microphone: {mic_info['name']}")
print(f"System Audio: {loop_info['name']}")
```

## Error Handling

The application includes robust error handling:

```python
try:
    recorder.start()
except Exception as e:
    logger.error(f"Failed to start recorder: {e}")
    # Graceful degradation
    recorder.use_system_audio = False
    recorder.start()  # Try with microphone only
```

## Performance Optimization

### CPU Usage
1. **Model Selection**:
   - `tiny.en`: ~39M params, fastest
   - `base.en`: ~140M params, balanced (default)
   - `small.en`: ~483M params, better quality
   - `medium.en`: ~1.5B params, best quality

2. **Quantization**:
   - `int8`: Most aggressive, fastest
   - `int16`: Balanced
   - `float16`: Better quality
   - `float32`: Best quality, slowest

3. **Batch Processing**:
   - Larger batches = better GPU utilization
   - Smaller batches = lower latency

### Memory Usage
- Recorder block buffer: ~32 KB per block (0.5 sec × 16 kHz × 4 bytes)
- Whisper model (base.en): ~280 MB
- Processing overhead: ~200 MB
- **Total**: ~500 MB typical

## Troubleshooting

### Common Issues

1. **No audio captured**
   - Check device list: `python3 scripts/diagnose.py`
   - Verify microphone permissions
   - Check PulseAudio/PipeWire running

2. **Only microphone, no system audio**
   - Loopback device not available
   - Run: `pactl load-module module-loopback latency_msec=1`
   - Or use hardware loopback if available

3. **High CPU / Slow transcription**
   - Reduce rotation windows (`rotate_min_seconds`, `rotate_force_max_seconds`)
   - Use smaller model (tiny.en)
   - Enable GPU if available

4. **Out of memory**
   - Reduce batch_size in config
   - Use smaller model
   - Lower diarization load (`whisper.diarization_source`)

## Testing

### Unit Testing
```bash
# Test audio devices
python3 -c "from meeting_ai.shared.audio import devices; devices.list_devices()"

# Test Whisper engine
python3 -c "from meeting_ai.shared.whisper.engine import Engine; e = Engine(); print('Loaded')"

# Test recording (requires audio input)
python3 -c "from meeting_ai.shared.audio import Recorder; r = Recorder(); r.start()"
```

### Diagnostic Tool
```bash
python3 scripts/diagnose.py
```

### Transcript Management
```bash
python3 scripts/manage_transcripts.py list
python3 scripts/manage_transcripts.py show --session <name>
python3 scripts/manage_transcripts.py search --query "important words"
python3 scripts/manage_transcripts.py export --session <name> --format json
python3 scripts/manage_transcripts.py stats
```

## Current Capability Snapshot

- Multi-source recording (microphone + system audio)
- File-backed chunk pipeline with safe pending/processing handling
- Whisper transcription with configurable model/device settings
- Speaker diarization support when pyannote credentials are configured
- Transcript output in Markdown and JSON formats
- CLI-based session flow with diagnostics and transcript utilities

## Dependencies

- **Core Audio**: sounddevice, soundfile, scipy
- **ML**: faster-whisper, numpy
- **Config**: pyyaml
- **Logging**: Python's built-in logging
- **System**: PulseAudio or PipeWire

## License

This project is provided as-is for personal and commercial use.

---

**For more information:**
- See `docs/README.md` for user documentation
- See `docs/QUICKSTART.md` for getting started
- Run `python3 scripts/diagnose.py` for system diagnostics

