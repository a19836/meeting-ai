from __future__ import annotations

import json
import queue
import threading
import time
from pathlib import Path

from meeting_ai.shared.transcript.diarizer import SpeakerDiarizer
from meeting_ai.shared.transcript.speaker_tracker import SpeakerIdentityTracker
from meeting_ai.shared.log.logger import logger
from meeting_ai.shared.whisper.engine import Engine


class SequentialFileTranscriber:
    """Transcribe closed audio chunk files one-by-one in filename order."""

    def __init__(
        self,
        audio_chunk_dir,
        writer,
        model='base.en',
        language='en',
        delete_after_success=True,
        poll_interval=0.5,
        diarization_enabled=True,
        diarization_source='all',
        diarization_model='pyannote/speaker-diarization-3.1',
        diarization_token=None,
        diarization_device='cpu',
        speaker_similarity_threshold=0.82,
        fallback_similarity_threshold=0.90,
        chunk_similarity_threshold=0.88,
        force_new_system_audio_without_pyannote=False,
    ):
        self.base_dir = Path(audio_chunk_dir)
        self.pending_dir = self.base_dir / 'pending'
        self.processing_dir = self.base_dir / 'processing'
        self.failed_dir = self.base_dir / 'failed'

        self.writer = writer
        self.delete_after_success = delete_after_success
        self.poll_interval = poll_interval
        self.language_mode = str(language or 'en').strip().lower()
        self.auto_language_detection = self.language_mode in ('auto', 'detect', '')
        self.detected_language = None
        self.engine = Engine(
            model=model,
            language=None if self.auto_language_detection else self.language_mode,
        )
        if hasattr(self.writer, 'set_language'):
            self.writer.set_language('auto' if self.auto_language_detection else self.language_mode)
        if self.auto_language_detection:
            logger.info("Language mode is auto; Whisper will detect language from initial speech")
        self.diarization_source = str(diarization_source or 'all').strip().lower()
        self.diarizer = SpeakerDiarizer(
            enabled=diarization_enabled,
            model_name=diarization_model,
            auth_token=diarization_token,
            device=diarization_device,
        )
        self.speaker_tracker = SpeakerIdentityTracker(
            writer.get_session_path(),
            primary_similarity_threshold=speaker_similarity_threshold,
            fallback_similarity_threshold=fallback_similarity_threshold,
            chunk_similarity_threshold=chunk_similarity_threshold,
            pyannote_auth_token=diarization_token,
            force_new_system_audio_without_pyannote=force_new_system_audio_without_pyannote,
        )

        self.is_running = False
        self.drain_on_stop = True
        self.processing_thread = None
        self.result_queue = queue.Queue()
        self._status_lock = threading.Lock()
        self.current_audio_path = None

        self._requeue_stale_processing_files()

    def _get_transcription_language(self):
        if self.auto_language_detection:
            return self.detected_language
        return self.language_mode

    def _update_detected_language(self, result):
        if not self.auto_language_detection or self.detected_language:
            return

        detected = (result or {}).get('detected_language')
        if not detected:
            info = (result or {}).get('info')
            detected = getattr(info, 'language', None)
        if not detected:
            return

        detected = str(detected).strip().lower()
        if not detected:
            return

        self.detected_language = detected
        self.engine.set_language(detected)
        if hasattr(self.writer, 'set_language'):
            self.writer.set_language(detected)
        probability = (result or {}).get('language_probability')
        if probability is not None:
            logger.info(f"Detected transcription language: {detected} (confidence={probability:.2f})")
        else:
            logger.info(f"Detected transcription language: {detected}")

    @staticmethod
    def _segment_to_dict(segment):
        if isinstance(segment, dict):
            return {
                'text': segment.get('text', ''),
                'start_time': segment.get('start_time'),
                'end_time': segment.get('end_time'),
                'speaker': segment.get('speaker'),
            }

        return {
            'text': segment.text if hasattr(segment, 'text') else str(segment),
            'start_time': segment.start if hasattr(segment, 'start') else None,
            'end_time': segment.end if hasattr(segment, 'end') else None,
            'speaker': segment.speaker if hasattr(segment, 'speaker') else None,
        }

    @staticmethod
    def _pick_best_speaker(start, end, speaker_turns):
        if start is None or end is None or end <= start or not speaker_turns:
            return None

        best_label = None
        best_overlap = 0.0
        for turn in speaker_turns:
            turn_start = float(turn.get('start', 0.0))
            turn_end = float(turn.get('end', 0.0))
            overlap = min(end, turn_end) - max(start, turn_start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_label = turn.get('speaker')

        return best_label if best_overlap > 0 else None

    @classmethod
    def _attach_speakers_to_segments(cls, segments, speaker_turns):
        if not segments:
            return []

        enriched = []
        for segment in segments:
            normalized = cls._segment_to_dict(segment)
            start = normalized.get('start_time')
            end = normalized.get('end_time')
            normalized['speaker'] = normalized.get('speaker') or cls._pick_best_speaker(start, end, speaker_turns)
            enriched.append(normalized)
        return enriched

    @classmethod
    def _set_speaker_for_segments(cls, segments, speaker_id):
        if not segments:
            return []
        enriched = []
        for segment in segments:
            normalized = cls._segment_to_dict(segment)
            normalized['speaker'] = normalized.get('speaker') or speaker_id
            enriched.append(normalized)
        return enriched

    def _requeue_stale_processing_files(self):
        """Move orphaned files from processing/ back to pending/ on startup.

        This makes interrupted sessions recoverable when the app exited while a
        chunk was mid-transcription.
        """
        for metadata_path in sorted(self.processing_dir.glob('chunk_*.json')):
            audio_path = metadata_path.with_suffix('.wav')
            pending_metadata = self.pending_dir / metadata_path.name
            pending_audio = self.pending_dir / audio_path.name

            try:
                if audio_path.exists():
                    audio_path.replace(pending_audio)
                metadata_path.replace(pending_metadata)
                logger.info(f"Recovered interrupted chunk back to pending: {pending_audio.name}")
            except Exception as exc:
                logger.warning(f"Unable to recover interrupted chunk {metadata_path.name}: {exc}")

    def _should_diarize_source(self, source):
        mode = self.diarization_source
        normalized_source = str(source or 'unknown').strip().lower()
        if mode in ('none', 'off', 'disabled'):
            return False
        if mode in ('all', '*', 'both'):
            return True
        return normalized_source == mode

    def _list_pending_metadata(self):
        return sorted(self.pending_dir.glob('chunk_*.json'))

    def has_pending_work(self):
        return bool(self._list_pending_metadata())

    def get_status(self):
        """Return current transcription queue status for shutdown prompts."""
        pending_files = self._list_pending_metadata()
        processing_files = sorted(self.processing_dir.glob('chunk_*.json'))
        failed_files = sorted(self.failed_dir.glob('chunk_*.json'))

        with self._status_lock:
            processing_file = self.current_audio_path.name if self.current_audio_path is not None else None

        return {
            'pending_count': len(pending_files),
            'processing_count': len(processing_files),
            'failed_count': len(failed_files),
            'processing_file': processing_file,
            'total_unfinished': len(pending_files) + len(processing_files),
        }

    def _claim_next_chunk(self):
        for metadata_path in self._list_pending_metadata():
            audio_path = metadata_path.with_suffix('.wav')
            if not audio_path.exists():
                continue

            processing_metadata = self.processing_dir / metadata_path.name
            processing_audio = self.processing_dir / audio_path.name

            try:
                metadata_path.replace(processing_metadata)
                audio_path.replace(processing_audio)
                return processing_audio, processing_metadata
            except FileNotFoundError:
                continue
            except Exception as exc:
                logger.error(f"Unable to claim pending chunk {audio_path.name}: {exc}")

        return None, None

    def _load_metadata(self, metadata_path):
        with open(metadata_path, 'r', encoding='utf-8') as handle:
            return json.load(handle)

    def _cleanup_success(self, audio_path, metadata_path):
        if self.delete_after_success:
            for path in (audio_path, metadata_path):
                try:
                    path.unlink(missing_ok=True)
                except Exception as exc:
                    logger.warning(f"Unable to delete processed chunk {path.name}: {exc}")
        else:
            for path in (audio_path, metadata_path):
                destination = self.processing_dir / path.name
                if path != destination and path.exists():
                    path.replace(destination)

    def _move_to_failed(self, audio_path, metadata_path):
        for path in (audio_path, metadata_path):
            if path is None or not path.exists():
                continue
            destination = self.failed_dir / path.name
            try:
                path.replace(destination)
            except Exception as exc:
                logger.error(f"Unable to move failed chunk {path.name}: {exc}")

    def process_next_chunk(self):
        audio_path, metadata_path = self._claim_next_chunk()
        if audio_path is None or metadata_path is None:
            return False

        with self._status_lock:
            self.current_audio_path = audio_path

        try:
            metadata = self._load_metadata(metadata_path)
            start_offset = float(metadata.get('start_time_seconds', 0.0))
            leading_overlap_seconds = float(metadata.get('leading_overlap_seconds', 0.0))
            source = str(metadata.get('source') or 'unknown')

            result = self.engine.transcribe_file(
                audio_path,
                language=self._get_transcription_language(),
            )
            if result and result.get('segments'):
                self._update_detected_language(result)
                segments_to_write = result['segments']
                if self._should_diarize_source(source):
                    speaker_turns = self.diarizer.diarize(audio_path)
                    if speaker_turns:
                        # Map local speaker labels to global speaker IDs for consistency across chunks
                        speaker_turns = self.speaker_tracker.map_speaker_labels(
                            speaker_turns,
                            audio_path=audio_path,
                            source=source,
                        )
                        segments_to_write = self._attach_speakers_to_segments(result['segments'], speaker_turns)
                    else:
                        # Fallback: still assign a stable speaker ID per chunk from acoustic fingerprint.
                        fallback_speaker = self.speaker_tracker.get_chunk_speaker_id(
                            audio_path,
                            source=source,
                        )
                        segments_to_write = self._set_speaker_for_segments(result['segments'], fallback_speaker)
                        logger.info(
                            f"Diarization unavailable for {audio_path.name}; using fallback speaker label {fallback_speaker}"
                        )

                self.writer.add_segments(
                    segments_to_write,
                    time_offset=start_offset,
                    min_segment_start=leading_overlap_seconds,
                    source=source,
                )
                text = result.get('text', '').strip()
                if text:
                    logger.info(f"Transcribed file {audio_path.name}: {text[:100]}")
                    self.result_queue.put({
                        'audio_path': str(audio_path),
                        'metadata': metadata,
                        'source': source,
                        'language': self.detected_language or self.language_mode,
                        'text': text,
                        'segments': segments_to_write,
                    })

            self._cleanup_success(audio_path, metadata_path)
            return True

        except Exception as exc:
            logger.error(f"Failed to transcribe {audio_path.name}: {exc}")
            self._move_to_failed(audio_path, metadata_path)
            return False
        finally:
            with self._status_lock:
                self.current_audio_path = None

    def _run(self):
        logger.info("Sequential file transcriber started")
        while self.is_running or (self.drain_on_stop and self.has_pending_work()):
            processed = self.process_next_chunk()
            if not processed:
                time.sleep(self.poll_interval)
        logger.info("Sequential file transcriber stopped")

    def start(self):
        if self.is_running:
            logger.warning("Sequential file transcriber already running")
            return

        self.is_running = True
        self.processing_thread = threading.Thread(target=self._run, daemon=True)
        self.processing_thread.start()

    def stop(self, drain=True, join_timeout=None):
        logger.info("Stopping sequential file transcriber...")
        self.drain_on_stop = drain
        self.is_running = False
        if self.processing_thread and self.processing_thread.is_alive():
            if drain and join_timeout is None:
                while self.processing_thread.is_alive():
                    self.processing_thread.join(timeout=0.5)
            else:
                if join_timeout is None:
                    join_timeout = 1
                self.processing_thread.join(timeout=join_timeout)

        if self.processing_thread and self.processing_thread.is_alive():
            logger.warning("Transcriber thread is still running; unfinished files remain on disk for recovery")

    def get_transcription(self, timeout=0):
        try:
            return self.result_queue.get(timeout=timeout)
        except queue.Empty:
            return None

