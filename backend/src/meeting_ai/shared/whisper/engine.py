from faster_whisper import WhisperModel
import numpy as np
import soundfile as sf
import os
from pathlib import Path
import tempfile
from meeting_ai.shared.log.logger import logger

class Engine:
    """Whisper transcription engine"""

    SILENCE_RMS_THRESHOLD = 0.003
    NORMALIZE_MIN_PEAK = 0.1

    # Hallucination filtering
    NO_SPEECH_PROB_THRESHOLD = 0.98  # Very strict: reject 98%+ silence confidence
    AVG_LOGPROB_THRESHOLD = -1.0  # Relaxed: allow more valid speech with moderate confidence
    MIN_SEGMENT_LENGTH = 4  # Minimum characters to keep (filters "You", "Okay", etc.)

    # Common false-positive words to reject entirely
    HALLUCINATION_WORDS = {
        'you', 'okay', 'all right', 'alright', 'um', 'uh', 'hmm', 'mm',
        'right', 'yeah', 'yes', 'no', 'hey', 'oh', 'ah', 'er', 'er', 'a'
    }

    @staticmethod
    def _normalize_language(language):
        normalized = str(language or '').strip().lower()
        if normalized in ('', 'auto', 'detect'):
            return None
        return normalized

    @staticmethod
    def _is_english_only_model(model_name):
        return str(model_name or '').strip().lower().endswith('.en')

    @classmethod
    def _resolve_model_for_language(cls, model_name, language):
        if cls._is_english_only_model(model_name) and language != 'en':
            resolved = str(model_name).strip()[:-3]
            logger.warning(
                f"Model '{model_name}' is English-only but language is "
                f"'{language or 'auto'}'; switching to multilingual model '{resolved}'"
            )
            return resolved
        return model_name

    @staticmethod
    def _resolve_download_root():
        """Pick a writable cache directory for model downloads."""
        candidates = []

        explicit_cache = os.getenv('MEETING_AI_WHISPER_CACHE_DIR')
        if explicit_cache:
            candidates.append(Path(explicit_cache))

        hf_home = os.getenv('HF_HOME')
        if hf_home:
            candidates.append(Path(hf_home))

        xdg_cache_home = os.getenv('XDG_CACHE_HOME')
        if xdg_cache_home:
            candidates.append(Path(xdg_cache_home) / 'huggingface')

        home_dir = os.getenv('HOME')
        if home_dir:
            candidates.append(Path(home_dir) / '.cache' / 'huggingface')

        candidates.append(Path(tempfile.gettempdir()) / 'meeting_ai_cache' / 'huggingface')

        for candidate in candidates:
            try:
                candidate.mkdir(parents=True, exist_ok=True)
                if os.access(candidate, os.W_OK):
                    return candidate
            except OSError:
                continue

        return None

    @staticmethod
    def _configure_cache_environment(download_root):
        if not download_root:
            return

        hf_home = Path(download_root)
        cache_home = hf_home.parent
        env_paths = {
            'HF_HOME': hf_home,
            'HF_HUB_CACHE': hf_home / 'hub',
            'HF_XET_CACHE': hf_home / 'xet',
            'TRANSFORMERS_CACHE': hf_home / 'transformers',
            'XDG_CACHE_HOME': cache_home,
        }

        for env_name, env_path in env_paths.items():
            os.environ.setdefault(env_name, str(env_path))
            try:
                Path(os.environ[env_name]).mkdir(parents=True, exist_ok=True)
            except OSError:
                continue

    def __init__(self, model='base.en', device='cpu', compute_type='int8', language='en'):
        normalized_language = self._normalize_language(language)
        resolved_model = self._resolve_model_for_language(model, normalized_language)

        self.model_name = resolved_model
        self.device = device
        self.compute_type = compute_type
        self.language = normalized_language
        self.download_root = self._resolve_download_root()
        self._configure_cache_environment(self.download_root)

        logger.info(f"Loading Whisper model '{resolved_model}' on device '{device}'...")
        try:
            self.model = WhisperModel(resolved_model,
                                      device=device,
                                      compute_type=compute_type,
                                      download_root=str(self.download_root) if self.download_root else None)
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise

    def set_language(self, language):
        """Update default transcription language for following chunks."""
        self.language = self._normalize_language(language)


    def _prepare_audio_array(self, audio_data):
        """Convert input to mono float32 and reject silence."""
        if audio_data is None:
            return None

        prepared = np.asarray(audio_data, dtype=np.float32)
        if prepared.size == 0:
            return None

        if prepared.ndim == 2:
            prepared = np.mean(prepared, axis=1, dtype=np.float32)
        elif prepared.ndim != 1:
            prepared = prepared.flatten()

        # Measure RMS before normalization to catch silence early
        rms = float(np.sqrt(np.mean(prepared ** 2)))
        if rms < self.SILENCE_RMS_THRESHOLD:
            logger.debug(f"Skipping silent audio chunk (RMS={rms:.6f} < {self.SILENCE_RMS_THRESHOLD})")
            return None

        # Warn if signal is very weak (but not completely silent)
        if rms < 0.01:
            logger.debug(f"Audio is very weak (RMS={rms:.6f}), may produce unreliable results")

        # Normalize only if there's meaningful signal
        max_val = float(np.max(np.abs(prepared)))
        if max_val > self.NORMALIZE_MIN_PEAK:
            prepared = (prepared / max_val).astype(np.float32)

        return prepared

    def _build_transcription_result(self, segments, info):
        """Apply post-filters to Whisper segments."""
        segments_list = []
        for segment in segments:
            # Check no_speech confidence — reject if >98% silence
            if hasattr(segment, 'no_speech_prob') and segment.no_speech_prob > self.NO_SPEECH_PROB_THRESHOLD:
                logger.debug(
                    f"Skipping segment (no_speech_prob={segment.no_speech_prob:.3f}): '{segment.text}'"
                )
                continue

            # Check average log-probability — reject if too low confidence
            if hasattr(segment, 'avg_logprob') and segment.avg_logprob < self.AVG_LOGPROB_THRESHOLD:
                logger.debug(
                    f"Skipping segment (avg_logprob={segment.avg_logprob:.2f}): '{segment.text}'"
                )
                continue

            text_clean = segment.text.strip().lower()

            # Reject if too short (common hallucinations: "You", "Okay", "Um")
            if len(text_clean) < self.MIN_SEGMENT_LENGTH:
                logger.debug(f"Skipping too-short segment (<{self.MIN_SEGMENT_LENGTH} chars): '{segment.text}'")
                continue

            # Reject if is known hallucination word (exact match, word-boundary aware)
            text_words = set(text_clean.split())
            if text_words and text_words.issubset(self.HALLUCINATION_WORDS):
                logger.debug(f"Skipping known hallucination word(s): '{segment.text}'")
                continue

            segments_list.append(segment)

        if not segments_list:
            return None

        logger.debug(f"Transcribed {len(segments_list)} segments after filtering")
        return {
            'segments': segments_list,
            'info': info,
            'detected_language': getattr(info, 'language', None),
            'language_probability': getattr(info, 'language_probability', None),
            'text': ' '.join([s.text.strip() for s in segments_list])
        }

    def _transcribe_prepared_audio(self, prepared_audio, language=None):
        """Run Whisper on already prepared audio."""
        segments, info = self.model.transcribe(
            prepared_audio,
            language=language or self.language,
            beam_size=5,
            best_of=1,
            patience=1.0,
            length_penalty=1.0,
            repetition_penalty=1.5,  # Increased: penalize repetitions more
            no_repeat_ngram_size=3,
            temperature=0.0,
            compression_ratio_threshold=2.2,  # Stricter: reject more compressed/repetitive
            log_prob_threshold=-0.75,  # Much stricter: higher confidence required
            no_speech_threshold=0.98,  # Very strict: 98% confidence before rejecting as silence
            condition_on_previous_text=False,
        )
        return self._build_transcription_result(segments, info)

    def transcribe_audio(self, audio_data, language=None):
        """Transcribe in-memory audio data."""
        try:
            prepared_audio = self._prepare_audio_array(audio_data)
            if prepared_audio is None:
                return None
            return self._transcribe_prepared_audio(prepared_audio, language=language)
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return None

    def transcribe_file(self, file_path, language=None):
        """Transcribe a closed audio file from disk."""
        try:
            audio_data, _ = sf.read(str(file_path), dtype='float32', always_2d=False)
            prepared_audio = self._prepare_audio_array(audio_data)
            if prepared_audio is None:
                return None
            return self._transcribe_prepared_audio(prepared_audio, language=language)
        except Exception as e:
            logger.error(f"File transcription error for {file_path}: {e}")
            return None
