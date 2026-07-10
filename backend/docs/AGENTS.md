# AGENTS.md - Meeting AI Coding Guidelines

## Project Overview

**Meeting AI** is a Python real-time meeting transcription system that captures audio from multiple sources (microphone + system audio) and transcribes them using OpenAI's Whisper. The architecture prioritizes durability through a file-backed chunk pipeline—audio is saved to disk first, then transcribed sequentially, enabling crash recovery.

## Core Architecture

### The File-Backed Chunk Pipeline (Critical Pattern)

The application does NOT do live in-memory transcription. Instead:

1. **Capture Phase**: Audio from microphone and system audio flows into separate per-source buffers via threading
2. **Rotation Phase**: When silence thresholds are met (configurable: `rotate_min_seconds` + `rotate_silence_seconds`), buffers flush as closed WAV files to disk
3. **File Queue Phase**: `SequentialFileTranscriber` watches `../transcripts/<session>/audio_chunks/pending/` in filename order
4. **Transcription Phase**: Files are moved to `processing/`, transcribed, then optionally deleted or left as backups
5. **Output Phase**: Transcripts merged by timestamp, formatted as Markdown + JSON

**Key files**: `src/meeting_ai/cli/main.py` (MeetingRecorder orchestrates steps 2-4), `src/meeting_ai/shared/audio/chunk_writer.py` (writes chunks), `src/meeting_ai/shared/whisper/file_transcriber.py` (processes queue)

### Threading Model

- **Main Thread**: CLI menu, session management
- **Microphone Thread**: Reads from sounddevice, puts source-tagged blocks into recorder queue
- **System Audio Thread**: Uses PulseAudio monitor source or sounddevice loopback device
- **Mixing/Rotation Thread** (implicit in `_append_source_block`): Per-source buffering, silence detection, file rotation
- **Transcription Thread**: `SequentialFileTranscriber` claims files from `pending/` sequentially

Thread safety is handled via `queue.Queue` and `threading.Lock` on stream management.

### Configuration System

All settings are in `config.yaml`. Access via `Config.get(key_path, default)`:

```python
from meeting_ai.config import Config
rotate_min = Config.get('recording.rotate_min_seconds', 60.0)
```

**Critical config sections for agents**:
- `recording.separate_source_files` (true): enables per-source chunk files; false uses single mixed file
- `recording.rotate_*_seconds`: controls when chunks close and rotation happens
- `whisper.diarization_source`: which source(s) get speaker labels (all, system_audio, microphone, none)
- `speaker_matching.*`: thresholds for grouping speaker embeddings across chunks
- `transcript.cross_source_dedup_*`: duplicate removal settings for merging multi-source segments

## Key Code Patterns

### 1. Source-Tagged Audio Blocks

Audio is always tagged with source during recording:

```python
block = {
    'source': 'microphone',  # or 'system_audio'
    'audio': np.ndarray(dtype=float32),
    'timestamp': float
}
recorder.audio_queue.put(block)
```

This enables per-source buffering, separate file rotation, and source-aware transcription.

### 2. Config Getters (Handle Defaults + Validation)

When reading config, always validate in `MeetingRecorder` using a helper patterned like:
- read via `Config.get(key_path, default)`
- coerce to the expected type
- catch invalid values and fall back to the default
- reject non-positive values when the setting must be positive

Prevents invalid config from crashing the app.

### 3. Device Detection with Graceful Fallback

Audio device setup attempts multiple strategies before failing:
- Primary: PulseAudio monitor source via `find_default_monitor_source()`
- Fallback 1: sounddevice loopback via `find_loopback_device()`
- Fallback 2: generic system input such as `pulse` or `default`
- Fallback 3: disable system audio and continue with microphone only

**Pattern**: Try primary method, log reason for fallback, continue instead of crashing.

### 4. Test Fixtures Use Fake Objects

Tests inject fake objects instead of real I/O. A common pattern is:
- define a fake writer with a `calls` list
- append each `write_chunk(...)` invocation into that list
- assign the fake to `app.chunk_writer`
- assert on the captured calls after exercising the behavior

This is preferred over mocking libraries for this codebase.

### 5. Silence Detection for Rotation

Chunk rotation uses an RMS amplitude threshold, effectively: compute `sqrt(mean(audio_block ** 2))` and treat blocks below the threshold as silence.

Chunks close when: (1) min duration reached AND (2) trailing silence detected, OR (3) forced max duration exceeded. Config keys: `rotate_min_seconds`, `rotate_silence_seconds`, `rotate_force_max_seconds`.

### 6. Speaker Matching with Fallback

PyAnnote embeddings are matched across chunks using configurable similarity thresholds in `speaker_matching`, including:
- `pyannote_similarity_threshold` for the primary match path
- `fallback_similarity_threshold` when PyAnnote is unavailable
- `chunk_similarity_threshold` for within-chunk consistency

If PyAnnote auth token is missing/invalid, falls back to simpler diarization. Config key: `whisper.diarization_source` controls which sources get speaker labels.

## Critical Workflows & Commands

### Starting a Recording Session

```bash
python3 -m meeting_ai.main
# Menu option 1: Start recording → meeting_ai.cli.main.MeetingRecorder.start_recording()
# → Recorder threads start → MeetingRecorder._append_source_block() loop
# → chunk_writer.write_chunk() saves files
# → file_transcriber.run() transcribes pending files
# Ctrl+C → graceful shutdown, drains transcription queue
```

### Running All Tests

```bash
# From project root with venv active:
python3 -m pytest tests/
# Or from CLI menu: option 5
```

Tests are in `tests/test_*.py`. Use patterns from `test_silence_rotation.py` as template.

### Recovery After Crash

If the app crashes with pending chunk files:

```bash
python3 scripts/process_pending_audio.py --session-dir ../transcripts/<session_name>
```

Orphaned files in `processing/` are moved back to `pending/` automatically.

### Transcribe a Standalone Audio File

```bash
python3 scripts/transcribe_file.py --input /path/to/audio.wav --session-name my_import --language auto
```

Creates a new session and queues file for transcription.

## Common Agent Tasks & Patterns

### Adding a New Config Option

1. Add to `config.yaml` with default value
2. In affected component, use `Config.get()` with validation (see pattern #2 above)
3. Test with both valid and invalid values

Example: Adding a new rotation threshold

```yaml
# config.yaml
recording:
  rotate_custom_seconds: 45.0  # new option
```

```python
# src/meeting_ai/cli/main.py or affected module
self.rotate_custom = self._get_positive_float_config(
    'recording.rotate_custom_seconds',
    45.0  # fallback default
)
```

### Fixing Speaker Detection

Speaker matching is in `src/meeting_ai/shared/transcript/speaker_tracker.py`. Edit similarity thresholds in:
- `config.yaml` (global and per-source overrides)
- Fallback logic if PyAnnote missing

Common issues:
- Same speaker split into multiple IDs → **lower** `pyannote_similarity_threshold`
- Different speakers merged → **raise** `pyannote_similarity_threshold`
- Test with `scripts/validate_speaker_consistency.py ../transcripts/<session_name>`

### Adding Audio Source Support

1. Modify `find_*_device()` in `src/meeting_ai/shared/audio/devices.py` to detect new source
2. Add source tag in `Recorder._setup_devices()` or recording thread
3. Ensure `_append_source_block()` receives blocks with `'source': 'new_source'` tag
4. Update per-source chunk rotation in `MeetingRecorder.source_states`
5. Test with test file following `test_source_aware_speaker_tracking.py` pattern

## Debugging & Diagnostics

**Always run first**:
```bash
python3 scripts/diagnose.py
```

This checks:
- Audio devices available
- PipeWire/PulseAudio status
- Whisper model downloadable
- PyAnnote credentials (if configured)

**For specific issues**:
- Chunk rotation: inspect `test_silence_rotation.py`, check `rotate_*_seconds` config
- Missing system audio: run `pactl list short sources` to verify loopback device
- Speaker labels missing: check `diarization_source` config and PyAnnote token
- Slow transcription: reduce `rotate_force_max_seconds` or use smaller model (`tiny.en`)

## Dependencies & Environment

**Key external libraries** (from `requirements.txt`):
- `faster-whisper`: Optimized Whisper inference
- `pyannote.audio`: Speaker diarization
- `sounddevice`, `soundfile`: Audio I/O
- `pyyaml`: Config parsing
- `torch`, `omegaconf`: ML dependencies (required by pyannote)

**System dependencies**:
- PipeWire or PulseAudio for audio routing
- PortAudio (via `portaudio19-dev` on Debian/Ubuntu)

**Environment variables** (suppress debug spam):
```python
os.environ['PULSE_DEBUG'] = '0'
os.environ['LIBPULSE_DEBUG'] = '0'
```

## File Organization Quick Reference

```
src/meeting_ai/
  shared/audio/
    devices.py         # Device detection, fallback logic
    recorder.py        # Threading, audio I/O, per-source buffering
    chunk_writer.py    # WAV file writing to pending/
    mixer.py           # (Optional) mixing utilities
  shared/whisper/
    engine.py          # Whisper model wrapper
    file_transcriber.py # SequentialFileTranscriber (processes pending/ queue)
  shared/transcript/
    writer.py          # Output file writing (Markdown, JSON)
    speaker_tracker.py # Speaker diarization matching
    formatter.py       # Text cleaning
    timestamps.py      # Segment timing
  cli/
    main.py            # MeetingRecorder main app controller
  config.py            # Config.get() interface
  
scripts/
  diagnose.py          # System diagnostics
  process_pending_audio.py  # Resume crashed sessions
  transcribe_file.py   # Standalone audio transcription
  validate_speaker_consistency.py # Audit speaker detection
  manage_transcripts.py # Query saved transcripts
```

## Testing Checklist Before Committing

- [ ] Run `python3 -m pytest tests/ -v` (all tests pass)
- [ ] Run `python3 scripts/diagnose.py` (no errors)
- [ ] Manual test: start recording, stop with Ctrl+C, verify transcript created
- [ ] Manual test: run `process_pending_audio.py` on a crashed session
- [ ] Verify no hardcoded paths (use Path / relative paths + config)
- [ ] Check for new config keys → validate with `_get_*_config()` patterns

