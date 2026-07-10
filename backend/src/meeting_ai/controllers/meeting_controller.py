from __future__ import annotations

import os
import signal
import threading
import time
import uuid
from collections import defaultdict, deque

import numpy as np

from meeting_ai.shared.audio.chunk_writer import AudioChunkWriter
from meeting_ai.shared.audio.recorder import Recorder
from meeting_ai.config import Config
from meeting_ai.services.device_service import get_audio_device_snapshot
from meeting_ai.services.summary_service import generate_meeting_summary
from meeting_ai.shared.transcript.timestamps import TimestampManager
from meeting_ai.shared.transcript.writer import Writer
from meeting_ai.shared.log.logger import logger
from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber
from meeting_ai.services.recording_session_registry import RecordingSessionRegistry


class MeetingController:
    """Reusable controller for recording sessions, shared by CLI and API views."""

    config_provider = Config

    def __init__(self, model='base.en', language='en', use_system_audio=True):
        self.model = model
        self.language_mode = str(language or 'en').strip().lower()
        self.use_system_audio = use_system_audio

        self.recorder = None
        self.transcriber = None
        self.chunk_writer = None
        self.writer = None
        self.timestamps = TimestampManager()
        self.chunk_index = 0
        self.chunk_start_seconds = 0.0
        self.chunk_sample_rate = self._get_positive_int_config('audio.sample_rate', 16000)
        self.rotate_min_seconds = self._get_positive_float_config(
            'recording.rotate_min_seconds',
            self._config_get('audio.chunk_seconds', 8.0),
        )
        self.rotate_silence_seconds = self._get_positive_float_config('recording.rotate_silence_seconds', 0.8)
        self.rotate_force_max_seconds = self._get_positive_float_config('recording.rotate_force_max_seconds', 90.0)
        self.stream_block_seconds = self._get_positive_float_config('recording.stream_block_seconds', 0.5)
        self.separate_source_files = self._get_bool_config('recording.separate_source_files', True)
        self.silence_threshold = 0.003
        self.source_states = {}
        self.pending_mixed_blocks = defaultdict(deque)

        self.is_running = False
        self._shutdown_requested = False
        self._stop_wait_override = None
        self._recording_thread = None
        self._lifecycle_lock = threading.RLock()
        self.session_registry = RecordingSessionRegistry()
        self._active_session_id = None
        self._last_error = None
        self._active_session_name = None
        self._last_session_path = None

    def _config_get(self, key_path, default=None):
        return self.config_provider.get(key_path, default)

    def _get_positive_float_config(self, key_path, default):
        value = self._config_get(key_path, default)
        try:
            value = float(value)
        except (TypeError, ValueError):
            return float(default)
        return value if value > 0 else float(default)

    def _get_positive_int_config(self, key_path, default):
        value = self._config_get(key_path, default)
        try:
            value = int(value)
        except (TypeError, ValueError):
            return int(default)
        return value if value > 0 else int(default)

    def _get_bool_config(self, key_path, default):
        value = self._config_get(key_path, default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ('1', 'true', 'yes', 'on')
        if isinstance(value, (int, float)):
            return value != 0
        return bool(default)

    def configure(self, model=None, language=None, use_system_audio=None):
        if self.is_running:
            raise RuntimeError('Cannot reconfigure while a recording session is active')
        if model:
            self.model = str(model).strip()
        if language:
            self.set_language_mode(language)
        if use_system_audio is not None:
            self.use_system_audio = bool(use_system_audio)

    def list_audio_devices(self):
        return get_audio_device_snapshot()

    def set_language_mode(self, language):
        normalized = str(language or '').strip().lower()
        if not normalized:
            return
        self.language_mode = normalized
        logger.info(f"Transcription language set to: {self.language_mode}")

    def _create_session(self, session_name=None, session_id=None):
        self._active_session_id = session_id or uuid.uuid4().hex
        self._active_session_name = session_name
        self.session_registry.create_session(
            session_id=self._active_session_id,
            session_name=session_name,
            session_path=None,
            status='starting',
        )
        return self._active_session_id

    def _publish_session_event(self, event_type, data=None):
        if not self._active_session_id:
            return None
        return self.session_registry.publish_event(self._active_session_id, event_type, data=data)

    def _handle_writer_segment_event(self, segment):
        if not self._active_session_id:
            return

        self._publish_session_event(
            'transcript.segment',
            data={
                'segment': segment,
                'session_name': self._active_session_name,
                'session_path': self._last_session_path,
            },
        )

    def get_current_session_id(self):
        return self._active_session_id

    def get_current_session(self):
        return self.session_registry.get_session(self._active_session_id)

    def get_session(self, session_id=None):
        return self.session_registry.get_session(session_id)

    def list_sessions(self):
        return self.session_registry.list_sessions()

    def subscribe_to_events(self, session_id=None, replay_history=True):
        session_id = session_id or self._active_session_id
        if not session_id:
            raise KeyError('No recording session is active')
        return self.session_registry.subscribe(session_id, replay_history=replay_history)

    def unsubscribe_from_events(self, session_id, subscriber):
        self.session_registry.unsubscribe(session_id, subscriber)

    def _sync_writer_audio_devices(self):
        if not self.writer or not self.recorder or not hasattr(self.writer, 'set_audio_devices'):
            return

        microphone_name = getattr(self.recorder, 'mic_device_name', None)
        if not microphone_name:
            microphone_name = str(getattr(self.recorder, 'mic_device', 'unknown'))

        if self.recorder.use_system_audio:
            system_name = getattr(self.recorder, 'system_source_name', None)
            if not system_name:
                system_name = str(getattr(self.recorder, 'system_device', 'unknown'))
            backend = getattr(self.recorder, 'system_backend', None)
            if backend and system_name:
                system_name = f"{system_name} ({backend})"
        else:
            disable_reason = getattr(self.recorder, 'system_audio_disabled_reason', None)
            system_name = f"disabled ({disable_reason})" if disable_reason else 'disabled'

        self.writer.set_audio_devices(
            microphone=microphone_name,
            system_audio=system_name,
        )

    def _handle_sigint(self, signum, frame):
        if self._shutdown_requested:
            logger.info("\n[SIGNAL] Shutdown already in progress; still waiting for transcription to finish...")
        else:
            logger.info("\n[SIGNAL] Ctrl+C detected, initiating shutdown...")
        self._shutdown_requested = True
        self.is_running = False

    def start_recording(self, session_name=None, install_signal_handler=True, session_id=None, create_new_session=True):
        with self._lifecycle_lock:
            if self.is_running:
                raise RuntimeError('Recording session is already running')
            if self._recording_thread and self._recording_thread.is_alive() and self._recording_thread is not threading.current_thread():
                raise RuntimeError('Recording thread is already active')
            if create_new_session or not self._active_session_id:
                self._create_session(session_name=session_name, session_id=session_id)
            self._last_error = None
            self._stop_wait_override = None

        original_handler = None
        if install_signal_handler:
            original_handler = signal.signal(signal.SIGINT, self._handle_sigint)
        self._shutdown_requested = False

        try:
            self._initialize_recording_components(session_name=session_name)
            self.recorder.start()
            self.transcriber.start()

            self.is_running = True
            logger.info("Recording started. Press Ctrl+C to stop...")
            logger.info(f"Transcript will be saved to: {self.writer.get_session_path()}")
            self._recording_loop()
        except KeyboardInterrupt:
            logger.info("\nRecording interrupted by user")
            if not self._shutdown_requested:
                self._shutdown_requested = True
        except Exception as exc:
            self._last_error = str(exc)
            logger.error(f"Error during recording: {exc}")
            if self._active_session_id:
                self.session_registry.close_session(self._active_session_id, status='failed', last_error=self._last_error)
                self._publish_session_event(
                    'session.failed',
                    data={'error': self._last_error, 'session_name': self._active_session_name},
                )
            raise
        finally:
            self.stop_recording(wait_for_transcription=self._stop_wait_override)
            if install_signal_handler and original_handler is not None:
                signal.signal(signal.SIGINT, original_handler)

    def start_recording_async(self, session_name=None, model=None, language=None, use_system_audio=None):
        with self._lifecycle_lock:
            if self.is_running or (self._recording_thread and self._recording_thread.is_alive()):
                raise RuntimeError('Recording session is already running')
            if model or language or use_system_audio is not None:
                self.configure(model=model, language=language, use_system_audio=use_system_audio)

            session_id = self._create_session(session_name=session_name)

            thread = threading.Thread(
                target=self._run_recording_thread,
                kwargs={'session_name': session_name, 'session_id': session_id},
                daemon=True,
                name='meeting-controller-recording',
            )
            self._recording_thread = thread
            thread.start()
        return self.get_runtime_status()

    def _run_recording_thread(self, session_name=None, session_id=None):
        try:
            self.start_recording(
                session_name=session_name,
                install_signal_handler=False,
                session_id=session_id,
                create_new_session=False,
            )
        except Exception as exc:
            self._last_error = str(exc)
            logger.error(f"Background recording session failed: {exc}")
        finally:
            with self._lifecycle_lock:
                self._recording_thread = None

    def request_stop(self, wait_for_transcription=True, join=True, timeout=None):
        self._stop_wait_override = wait_for_transcription
        self.is_running = False

        thread = self._recording_thread
        if join and thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=timeout)
        elif not thread and (self.recorder or self.transcriber or self.writer):
            self.stop_recording(wait_for_transcription=wait_for_transcription)

        return self.get_runtime_status()

    def get_runtime_status(self):
        transcriber_status = None
        if self.transcriber and hasattr(self.transcriber, 'get_status'):
            try:
                transcriber_status = self.transcriber.get_status()
            except Exception as exc:
                transcriber_status = {'error': str(exc)}

        transcript_path = None
        if self.writer:
            try:
                transcript_path = str(self.writer.get_session_path())
            except Exception:
                transcript_path = None
        elif self._last_session_path:
            transcript_path = str(self._last_session_path)

        thread_alive = bool(self._recording_thread and self._recording_thread.is_alive())

        return {
            'is_running': bool(self.is_running),
            'thread_alive': thread_alive,
            'shutdown_requested': bool(self._shutdown_requested),
            'session_id': self._active_session_id,
            'model': self.model,
            'language_mode': self.language_mode,
            'use_system_audio': bool(self.use_system_audio),
            'session_name': self._active_session_name,
            'transcript_path': transcript_path,
            'elapsed_seconds': self.timestamps.get_elapsed() if self.timestamps else 0.0,
            'transcriber_status': transcriber_status,
            'last_error': self._last_error,
        }

    def _initialize_recording_components(self, session_name=None):
        logger.info("=" * 80)
        logger.info("Starting Meeting Recording Session")
        logger.info("=" * 80)

        self.recorder = Recorder(
            sample_rate=self.chunk_sample_rate,
            block_size=max(int(self.chunk_sample_rate * self.stream_block_seconds), 1024),
            use_system_audio=self.use_system_audio,
        )

        if self.recorder.use_system_audio:
            backend = getattr(self.recorder, 'system_backend', None) or 'unknown'
            source_name = getattr(self.recorder, 'system_source_name', None) or str(self.recorder.system_device)
            logger.info(f"System audio capture enabled via {backend}: {source_name}")
        else:
            disable_reason = getattr(self.recorder, 'system_audio_disabled_reason', None)
            logger.warning(
                "System audio capture is disabled. The transcript will contain only microphone entries "
                "until a loopback/monitor source is available."
            )
            if disable_reason:
                logger.warning(f"System audio disable reason: {disable_reason}")

        self.writer = Writer(
            output_dir=self._config_get('recording.output_dir', '../transcripts'),
            session_name=session_name,
            segment_callback=self._handle_writer_segment_event,
        )
        self._last_session_path = self.writer.get_session_path()
        self.session_registry.update_session(
            self._active_session_id,
            session_name=session_name,
            session_path=self._last_session_path,
            status='recording',
        )
        self._sync_writer_audio_devices()
        self.chunk_writer = AudioChunkWriter(
            session_dir=self.writer.get_session_path(),
            sample_rate=self.chunk_sample_rate,
        )
        diarization_token = (
            os.getenv('PYANNOTE_AUTH_TOKEN')
            or os.getenv('HF_TOKEN')
            or self._config_get('whisper.pyannote_auth_token', '')
            or self._config_get('whisper.hf_token', '')
        )

        config_delete_audio = self._config_get('recording.delete_chunks_after_transcription', False)
        env_delete_audio = os.getenv('DELETE_AUDIO', '')
        if env_delete_audio:
            delete_audio = env_delete_audio.lower() in ('1', 'true', 'yes')
            logger.debug(f"DELETE_AUDIO env var override: {delete_audio}")
        else:
            delete_audio = config_delete_audio
            logger.debug(f"Using delete_chunks_after_transcription from config: {delete_audio}")

        speaker_similarity_threshold = self._config_get('speaker_matching.pyannote_similarity_threshold', 0.82)
        fallback_similarity_threshold = self._config_get('speaker_matching.fallback_similarity_threshold', 0.90)
        chunk_similarity_threshold = self._config_get('speaker_matching.chunk_similarity_threshold', 0.88)
        diarization_source = self._config_get('whisper.diarization_source', 'all')
        force_new_system_audio_without_pyannote = self._config_get(
            'speaker_matching.force_new_system_audio_without_pyannote',
            False,
        )

        self.transcriber = SequentialFileTranscriber(
            audio_chunk_dir=self.chunk_writer.base_dir,
            writer=self.writer,
            model=self.model,
            language=self.language_mode,
            delete_after_success=delete_audio,
            diarization_enabled=bool(diarization_token),
            diarization_source=diarization_source,
            diarization_token=diarization_token,
            speaker_similarity_threshold=speaker_similarity_threshold,
            fallback_similarity_threshold=fallback_similarity_threshold,
            chunk_similarity_threshold=chunk_similarity_threshold,
            force_new_system_audio_without_pyannote=force_new_system_audio_without_pyannote,
        )
        self._publish_session_event(
            'session.started',
            data={
                'session_name': session_name,
                'session_path': self._last_session_path,
                'model': self.model,
                'language_mode': self.language_mode,
                'use_system_audio': self.use_system_audio,
            },
        )

        if delete_audio:
            logger.info(
                "Audio files will be deleted after transcription (delete_chunks_after_transcription=true or DELETE_AUDIO=1)"
            )
        else:
            logger.info(
                "Audio files will be preserved for inspection (set delete_chunks_after_transcription=true or DELETE_AUDIO=1 to remove)"
            )

        if self.language_mode in ('auto', 'detect'):
            logger.info("Transcription language mode: auto-detect from first spoken chunk")
        else:
            logger.info(f"Transcription language mode: {self.language_mode}")

        if diarization_token:
            logger.info(f"Speaker diarization is enabled (source mode: {diarization_source})")
        else:
            logger.info(
                "Speaker diarization is disabled (set PYANNOTE_AUTH_TOKEN/HF_TOKEN or whisper.pyannote_auth_token in config.yaml)"
            )
        self.timestamps.start()
        self.chunk_index = 0
        self.chunk_start_seconds = 0.0
        self.source_states = {}
        self.pending_mixed_blocks = defaultdict(deque)

    def _recording_loop(self):
        last_status = 0

        try:
            while self.is_running:
                written = 0
                while True:
                    block_payload = self.recorder.get_audio_chunk(timeout=0.1)
                    if block_payload is None:
                        break
                    self._append_source_block(block_payload)
                    written += 1
                    if written >= 20:
                        break

                while True:
                    result = self.transcriber.get_transcription(timeout=0)
                    if result is None:
                        break
                    if result.get('text'):
                        elapsed = self.timestamps.get_formatted_elapsed()
                        source = result.get('source')
                        source_prefix = f"[{source}] " if source else ""
                        print(f"\n[{elapsed}] {source_prefix}{result['text']}")

                now = self.timestamps.get_elapsed()
                if int(now) // 10 != last_status:
                    last_status = int(now) // 10
                    logger.info(f"Recording... {self.timestamps.get_formatted_elapsed()} elapsed")

                time.sleep(0.1)

        except KeyboardInterrupt:
            raise
        except Exception as exc:
            logger.error(f"Error in recording loop: {exc}")
            raise

    def _flush_recorder_audio_to_disk(self):
        if not self.recorder or not self.chunk_writer:
            return

        consecutive_empty_reads = 0
        required_empty_reads = 3
        while True:
            block_payload = self.recorder.get_audio_chunk(timeout=0.1)
            if block_payload is None:
                consecutive_empty_reads += 1
                if consecutive_empty_reads >= required_empty_reads:
                    break
                continue
            consecutive_empty_reads = 0
            self._append_source_block(block_payload)

        self._flush_pending_mixed_audio()

        for source in list(self.source_states.keys()):
            self._flush_source_chunk(source, is_partial=True)

    def _get_source_state(self, source):
        if source not in self.source_states:
            self.source_states[source] = {
                'chunks': [],
                'duration_samples': 0,
                'trailing_silence_samples': 0,
                'chunk_start_seconds': 0.0,
            }
        return self.source_states[source]

    def _required_mix_sources(self):
        if self.recorder and self.recorder.use_system_audio:
            return ('microphone', 'system_audio')
        return ('microphone',)

    @staticmethod
    def _mix_audio_arrays(audio_arrays):
        if not audio_arrays:
            return None
        max_len = max(len(arr) for arr in audio_arrays if arr is not None)
        if max_len <= 0:
            return None

        padded = []
        for arr in audio_arrays:
            if arr is None:
                continue
            arr = np.asarray(arr, dtype=np.float32).flatten()
            if len(arr) < max_len:
                arr = np.pad(arr, (0, max_len - len(arr)))
            padded.append(arr)

        if not padded:
            return None

        mixed = np.mean(np.stack(padded, axis=0), axis=0, dtype=np.float32)
        peak = float(np.max(np.abs(mixed))) if len(mixed) else 0.0
        if peak > 1.0:
            mixed = (mixed / peak) * 0.95
        return mixed.astype(np.float32)

    def _append_state_audio(self, source, arr):
        state = self._get_source_state(source)
        state['chunks'].append(arr)
        state['duration_samples'] += len(arr)

        if self._is_silent(arr):
            state['trailing_silence_samples'] += len(arr)
        else:
            state['trailing_silence_samples'] = 0

        min_samples = int(self.rotate_min_seconds * self.chunk_sample_rate)
        silence_samples = int(self.rotate_silence_seconds * self.chunk_sample_rate)
        force_max_samples = int(self.rotate_force_max_seconds * self.chunk_sample_rate)

        should_rotate = (
            state['duration_samples'] >= min_samples
            and state['trailing_silence_samples'] >= silence_samples
        )
        force_rotate = state['duration_samples'] >= force_max_samples

        if should_rotate or force_rotate:
            if force_rotate and not should_rotate:
                logger.warning(f"Force-rotating {source} chunk at {self.rotate_force_max_seconds:.0f}s without silence")
            self._flush_source_chunk(source, is_partial=False)

    def _drain_mixed_blocks(self, force=False):
        required_sources = self._required_mix_sources()

        while True:
            if all(self.pending_mixed_blocks[src] for src in required_sources):
                mixed_inputs = []
                for src in required_sources:
                    captured_at, block = self.pending_mixed_blocks[src].popleft()
                    mixed_inputs.append(block)

                mixed = self._mix_audio_arrays(mixed_inputs)
                if mixed is not None and len(mixed) > 0:
                    self._append_state_audio('mixed', mixed)
                continue

            if not force:
                break

            oldest_source = None
            oldest_timestamp = None
            for src, queue_items in self.pending_mixed_blocks.items():
                if not queue_items:
                    continue
                ts, _ = queue_items[0]
                if oldest_timestamp is None or ts < oldest_timestamp:
                    oldest_timestamp = ts
                    oldest_source = src

            if oldest_source is None:
                break

            _, block = self.pending_mixed_blocks[oldest_source].popleft()
            mixed = self._mix_audio_arrays([block])
            if mixed is not None and len(mixed) > 0:
                self._append_state_audio('mixed', mixed)

    def _is_silent(self, audio_array):
        if audio_array is None or len(audio_array) == 0:
            return True
        rms = float(np.sqrt(np.mean(np.asarray(audio_array, dtype=np.float32) ** 2)))
        is_silent = rms < self.silence_threshold

        if rms > 0.5:
            logger.debug(f"Very loud block detected (RMS={rms:.3f})")
        elif rms < 0.0001:
            logger.debug(f"Very quiet block (RMS={rms:.6f})")

        return is_silent

    def _append_source_block(self, block_payload):
        source = block_payload.get('source') if isinstance(block_payload, dict) else None
        audio = block_payload.get('audio') if isinstance(block_payload, dict) else block_payload
        if source is None or audio is None:
            return

        arr = np.asarray(audio, dtype=np.float32).flatten()
        if len(arr) == 0:
            return

        if self.separate_source_files:
            self._append_state_audio(source, arr)
            return

        if isinstance(block_payload, dict):
            captured_at = float(block_payload.get('captured_at') or time.time())
        else:
            captured_at = time.time()

        self.pending_mixed_blocks[source].append((captured_at, arr))
        self._drain_mixed_blocks(force=False)

    def _flush_source_chunk(self, source, is_partial=False):
        if not self.chunk_writer:
            return

        state = self._get_source_state(source)
        if not state['chunks']:
            return

        audio_array = np.concatenate(state['chunks']).astype(np.float32)
        if len(audio_array) == 0:
            state['chunks'] = []
            state['duration_samples'] = 0
            state['trailing_silence_samples'] = 0
            return

        self.chunk_index += 1
        duration_seconds = len(audio_array) / float(self.chunk_sample_rate)

        logger.debug(
            f"Flushing {source} chunk {self.chunk_index}: {len(audio_array)} samples "
            f"({duration_seconds:.2f}s), partial={is_partial}"
        )

        self.chunk_writer.write_chunk(
            {
                'audio': audio_array,
                'advance_samples': len(audio_array),
                'leading_overlap_samples': 0,
                'is_partial': is_partial,
                'source': source,
            },
            chunk_index=self.chunk_index,
            start_time_seconds=state['chunk_start_seconds'],
        )

        state['chunk_start_seconds'] += len(audio_array) / float(self.chunk_sample_rate)
        state['chunks'] = []
        state['duration_samples'] = 0
        state['trailing_silence_samples'] = 0

    def _flush_pending_mixed_audio(self):
        if self.separate_source_files:
            return
        self._drain_mixed_blocks(force=True)

    def _drain_transcription_results(self):
        if not self.transcriber:
            return

        while True:
            result = self.transcriber.get_transcription(timeout=0)
            if result is None:
                break
            if result.get('text'):
                elapsed = self.timestamps.get_formatted_elapsed()
                source = result.get('source')
                source_prefix = f"[{source}] " if source else ""
                print(f"\n[{elapsed}] {source_prefix}{result['text']}")

    def _format_transcription_status(self, status):
        parts = []

        if status.get('processing_count'):
            processing_file = status.get('processing_file') or 'unknown chunk'
            parts.append(f"{status['processing_count']} chunk currently being transcribed ({processing_file})")

        if status.get('pending_count'):
            parts.append(f"{status['pending_count']} chunk(s) still waiting in the queue")

        if status.get('failed_count'):
            parts.append(f"{status['failed_count']} chunk(s) already moved to failed")

        return '; '.join(parts) if parts else 'no unfinished transcription work'

    def _should_wait_for_transcription(self, status, wait_for_transcription=None):
        if wait_for_transcription is not None:
            return bool(wait_for_transcription)

        if self._shutdown_requested:
            return True

        if status.get('total_unfinished', 0) <= 0:
            return True

        print("\nThere is still audio waiting to be transcribed before exit:")
        print(f"- {self._format_transcription_status(status)}")
        print("- If you stop now, the audio files will stay on disk and can be resumed later.")

        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                choice = input("Wait for transcription to finish before exiting? [Y/n]: ").strip().lower()
                if choice in ('', 'y', 'yes'):
                    return True
                if choice in ('n', 'no'):
                    return False
                print("Please answer 'y' or 'n'.")
            except (EOFError, KeyboardInterrupt):
                logger.info("Defaulting to wait for transcription to finish")
                return True
            except Exception as exc:
                logger.warning(f"Error reading user input: {exc}")
                if attempt == max_attempts - 1:
                    logger.info("Max input attempts reached, defaulting to wait for transcription")
                    return True

        return True

    def stop_recording(self, wait_for_transcription=None):
        logger.info("Stopping recording...")

        self.is_running = False
        wait_override = wait_for_transcription if wait_for_transcription is not None else self._stop_wait_override
        session_close_status = 'stopped'

        try:
            if self.recorder:
                try:
                    logger.info("Cleaning up audio recorder...")
                    self.recorder.stop()
                    self._flush_recorder_audio_to_disk()
                    logger.info("Audio recorder cleaned up successfully")
                except Exception as exc:
                    logger.error(f"Error stopping recorder: {exc}")

            wait_for_transcription = True
            try:
                if self.transcriber:
                    status_before_stop = self.transcriber.get_status()
                    wait_for_transcription = self._should_wait_for_transcription(
                        status_before_stop,
                        wait_for_transcription=wait_override,
                    )

                    if wait_for_transcription:
                        logger.info("Waiting for remaining transcription work to finish...")
                    else:
                        logger.warning(
                            "Stopping before transcription is finished. Pending audio files will remain on disk."
                        )

                    self.transcriber.stop(drain=wait_for_transcription)
                    self._drain_transcription_results()

                    if not wait_for_transcription:
                        remaining_status = self.transcriber.get_status()
                        if remaining_status.get('total_unfinished', 0) > 0 and self.writer:
                            logger.warning(
                                "You can resume pending transcription later with: "
                                f"python scripts/process_pending_audio.py --session-dir {self.writer.get_session_path()}"
                            )
            except Exception as exc:
                logger.error(f"Error during transcription shutdown: {exc}")
                session_close_status = 'failed'

            try:
                if self.writer:
                    self._sync_writer_audio_devices()
                    self.writer.save_json()
                    segments = getattr(self.writer, 'segments', [])
                    language_label = getattr(self.writer, 'transcript_language', None)
                    summary_text = generate_meeting_summary(
                        segments,
                        language_label=language_label,
                    )
                    self.writer.save_summary(summary_text)
                    stats = self.writer.get_stats()

                    logger.info("=" * 80)
                    logger.info("Recording Session Ended")
                    logger.info("=" * 80)
                    logger.info(f"Duration: {self.timestamps.get_formatted_elapsed()}")
                    logger.info(f"Segments: {stats['segment_count']}")
                    logger.info(f"Words: {stats['word_count']}")
                    logger.info(f"Characters: {stats['character_count']}")
                    logger.info(f"\nTranscript saved to: {self.writer.get_session_path()}")
                    logger.info("=" * 80)
                    self._last_session_path = self.writer.get_session_path()
            except Exception as exc:
                logger.error(f"Error saving transcript: {exc}")
                session_close_status = 'failed'

        except Exception as exc:
            logger.error(f"Error during cleanup: {exc}")
            session_close_status = 'failed'
            self._last_error = str(exc)
        finally:
            if self._active_session_id:
                self.session_registry.close_session(
                    self._active_session_id,
                    status=session_close_status,
                    last_error=self._last_error,
                )
                self._publish_session_event(
                    'session.stopped' if session_close_status == 'stopped' else 'session.failed',
                    data={
                        'status': session_close_status,
                        'session_name': self._active_session_name,
                        'session_path': self._last_session_path,
                        'wait_for_transcription': wait_for_transcription,
                    },
                )
            self.recorder = None
            self.transcriber = None
            self.chunk_writer = None
            self.writer = None
            self._stop_wait_override = None
            time.sleep(0.2)

