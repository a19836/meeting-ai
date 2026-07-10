"""Speaker identity tracking across audio chunks.

This tracker supports two modes:
1) Diarization-aware mapping (per-turn labels from pyannote).
2) Chunk-level fallback mapping when diarization is unavailable.

The mapping prefers real pyannote speaker embeddings when available and only
falls back to lightweight acoustic fingerprints when the embedding model is
unavailable or a profile has not been established yet.
"""

from __future__ import annotations

import json
import logging
import os
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf

from meeting_ai.shared.log.logger import logger
from meeting_ai.config import Config


class SpeakerIdentityTracker:
    """Track and map speaker identities across chunks to ensure consistency."""

    # Minimum segment duration for embedding extraction (to avoid numerical issues)
    MIN_EMBEDDING_SEGMENT_SECONDS = 0.25

    def __init__(
        self,
        session_dir: str | Path,
        primary_similarity_threshold: float = 0.82,
        fallback_similarity_threshold: float = 0.90,
        chunk_similarity_threshold: float = 0.88,
        pyannote_auth_token: Optional[str] = None,
        force_new_system_audio_without_pyannote: bool = False,
    ):
        """Initialize the speaker tracker for a session.

        Args:
            session_dir: Path to the session directory where speaker map will be stored
        """
        self.session_dir = Path(session_dir)
        self.speaker_map_file = self.session_dir / 'speaker_map.json'
        self.speaker_embeddings: Dict[str, np.ndarray] = {}
        self.fallback_embeddings: Dict[str, np.ndarray] = {}
        self.speaker_sources: Dict[str, str] = {}
        self.global_speaker_count = 0
        self.primary_similarity_threshold = primary_similarity_threshold
        self.fallback_similarity_threshold = fallback_similarity_threshold
        self.chunk_similarity_threshold = chunk_similarity_threshold
        self.pyannote_auth_token = pyannote_auth_token
        self.force_new_system_audio_without_pyannote = force_new_system_audio_without_pyannote
        self._pyannote_embedding_inference = None
        self._pyannote_embedding_unavailable = False

        # Load source-specific thresholds from config
        config = Config.get('speaker_matching', {})
        system_audio_cfg = config.get('system_audio', {})
        microphone_cfg = config.get('microphone', {})

        # Helper to handle null values (converted to float('inf') for disabled fallback)
        def _get_threshold(value, default):
            if value is None:
                return float('inf')
            return float(value) if value is not None else default

        # Store source-specific thresholds from config
        self.system_audio_primary_min = _get_threshold(
            system_audio_cfg.get('primary_similarity_min'),
            primary_similarity_threshold
        )
        self.system_audio_fallback_min = _get_threshold(
            system_audio_cfg.get('fallback_similarity_min'),
            fallback_similarity_threshold
        )
        self.system_audio_chunk_min = _get_threshold(
            system_audio_cfg.get('chunk_similarity_min'),
            chunk_similarity_threshold
        )

        self.microphone_primary_min = _get_threshold(
            microphone_cfg.get('primary_similarity_min'),
            primary_similarity_threshold
        )
        self.microphone_fallback_min = _get_threshold(
            microphone_cfg.get('fallback_similarity_min'),
            fallback_similarity_threshold
        )
        self.microphone_chunk_min = _get_threshold(
            microphone_cfg.get('chunk_similarity_min'),
            chunk_similarity_threshold
        )

        self._load_speaker_map()

    def _load_speaker_map(self) -> None:
        """Load existing embeddings from disk if available.

        The current format stores both pyannote embeddings and fallback acoustic
        fingerprints. Legacy files only contain `speaker_embeddings`, which are
        treated as fallback fingerprints.
        """
        if self.speaker_map_file.exists():
            try:
                with open(self.speaker_map_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    profiles = data.get('speaker_profiles', {})
                    if isinstance(profiles, dict) and profiles:
                        for speaker, profile in profiles.items():
                            if not isinstance(profile, dict):
                                continue
                            source = str(profile.get('source') or 'unknown')
                            pyannote_embedding = profile.get('pyannote_embedding')
                            fallback_embedding = profile.get('fallback_embedding')
                            self.speaker_sources[speaker] = source
                            if pyannote_embedding is not None:
                                self.speaker_embeddings[speaker] = np.array(
                                    pyannote_embedding,
                                    dtype=np.float32,
                                )
                            if fallback_embedding is not None:
                                self.fallback_embeddings[speaker] = np.array(
                                    fallback_embedding,
                                    dtype=np.float32,
                                )
                    else:
                        embeddings_data = data.get('speaker_embeddings', {})
                        self.fallback_embeddings = {
                            speaker: np.array(embedding, dtype=np.float32)
                            for speaker, embedding in embeddings_data.items()
                        }
                        for speaker in self.fallback_embeddings:
                            self.speaker_sources[speaker] = 'unknown'

                    # Preserve any explicit top-level fallback embeddings from
                    # newer map files.
                    fallback_data = data.get('fallback_embeddings', {})
                    for speaker, embedding in fallback_data.items():
                        self.fallback_embeddings[speaker] = np.array(
                            embedding,
                            dtype=np.float32,
                        )
                        self.speaker_sources.setdefault(speaker, 'unknown')

                    # Legacy top-level primary embeddings are also accepted so
                    # upgraded files can round-trip cleanly.
                    primary_data = data.get('speaker_embeddings', {})
                    for speaker, embedding in primary_data.items():
                        if speaker not in self.speaker_embeddings and profiles:
                            self.speaker_embeddings[speaker] = np.array(
                                embedding,
                                dtype=np.float32,
                            )
                        self.speaker_sources.setdefault(speaker, 'unknown')

                    source_map = data.get('speaker_sources', {})
                    if isinstance(source_map, dict):
                        for speaker, source in source_map.items():
                            self.speaker_sources[speaker] = str(source or 'unknown')

                    self.global_speaker_count = data.get('global_speaker_count', 0)
                    logger.info(
                        f"Loaded speaker profiles: {self.global_speaker_count} speaker(s)"
                    )
            except Exception as e:
                logger.warning(f"Could not load speaker map: {e}")
                self.speaker_embeddings = {}
                self.fallback_embeddings = {}
                self.speaker_sources = {}
                self.global_speaker_count = 0

    def _save_speaker_map(self) -> None:
        """Save speaker embeddings to file.

        The file keeps a structured profile map plus top-level compatibility
        keys so older readers can still recover fallback fingerprints.
        """
        try:
            speaker_profiles = {}
            all_speakers = sorted(set(self.speaker_embeddings) | set(self.fallback_embeddings))
            for speaker in all_speakers:
                speaker_profiles[speaker] = {
                    'source': self.speaker_sources.get(speaker, 'unknown'),
                    'pyannote_embedding': (
                        self.speaker_embeddings[speaker].tolist()
                        if speaker in self.speaker_embeddings
                        else None
                    ),
                    'fallback_embedding': (
                        self.fallback_embeddings[speaker].tolist()
                        if speaker in self.fallback_embeddings
                        else None
                    ),
                }

            data = {
                'speaker_profiles': speaker_profiles,
                'speaker_embeddings': {
                    speaker: embedding.tolist()
                    for speaker, embedding in self.speaker_embeddings.items()
                },
                'fallback_embeddings': {
                    speaker: embedding.tolist()
                    for speaker, embedding in self.fallback_embeddings.items()
                },
                'global_speaker_count': self.global_speaker_count,
                'speaker_sources': dict(self.speaker_sources),
            }
            with open(self.speaker_map_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.warning(f"Could not save speaker map: {e}")

    @staticmethod
    def _coerce_embedding(embedding) -> np.ndarray:
        array = np.asarray(embedding, dtype=np.float32)
        if array.size == 0:
            return np.zeros(0, dtype=np.float32)
        if array.ndim > 1:
            array = np.squeeze(array)
            if array.ndim > 1:
                array = array.mean(axis=0)
        return np.asarray(array, dtype=np.float32).reshape(-1)


    def _get_pyannote_embedding_inference(self):
        if self._pyannote_embedding_unavailable:
            return None
        if self._pyannote_embedding_inference is not None:
            return self._pyannote_embedding_inference

        # Check token from multiple sources in order of precedence:
        # 1. Explicitly passed pyannote_auth_token parameter
        # 2. PYANNOTE_AUTH_TOKEN environment variable
        # 3. HF_TOKEN environment variable
        # 4. Config file (whisper.pyannote_auth_token or whisper.hf_token)
        token = (
            self.pyannote_auth_token 
            or os.getenv('PYANNOTE_AUTH_TOKEN') 
            or os.getenv('HF_TOKEN')
            or Config.get('whisper.pyannote_auth_token', '')
            or Config.get('whisper.hf_token', '')
        )
        if not token:
            self._pyannote_embedding_unavailable = True
            logger.debug(
                'Pyannote speaker embedding disabled: no Hugging Face token found'
            )
            return None

        try:
            from pyannote.audio import Inference, Model

            # Suppress known compatibility warnings from legacy pyannote checkpoints.
            migration_logger = logging.getLogger('lightning.pytorch.utilities.migration.migration')
            migration_utils_logger = logging.getLogger('lightning.pytorch.utilities.migration.utils')
            previous_migration_level = migration_logger.level
            previous_migration_utils_level = migration_utils_logger.level
            migration_logger.setLevel(logging.ERROR)
            migration_utils_logger.setLevel(logging.ERROR)
            try:
                with warnings.catch_warnings():
                    warnings.filterwarnings(
                        'ignore',
                        message='Model has been trained with a task-dependent loss function.*',
                        category=UserWarning,
                    )
                    warnings.filterwarnings(
                        'ignore',
                        message='Redirecting import of pytorch_lightning\.callbacks\..*',
                        category=UserWarning,
                    )
                    warnings.filterwarnings(
                        'ignore',
                        message='You have multiple `ModelCheckpoint` callback states.*',
                        category=UserWarning,
                    )
                    warnings.filterwarnings(
                        'ignore',
                        message='Lightning automatically upgraded your loaded checkpoint.*',
                        category=UserWarning,
                    )
                    warnings.filterwarnings(
                        'ignore',
                        message='Found keys that are not in the model state dict but in the checkpoint.*',
                        category=UserWarning,
                    )
                    model = Model.from_pretrained(
                        'pyannote/embedding',
                        token=token,
                        strict=False,
                    )
            finally:
                migration_logger.setLevel(previous_migration_level)
                migration_utils_logger.setLevel(previous_migration_utils_level)
            self._pyannote_embedding_inference = Inference(model, window='whole')
            logger.info('Loaded pyannote speaker embedding model for identity tracking')
        except Exception as exc:
            self._pyannote_embedding_unavailable = True
            logger.warning(f'Unable to load pyannote speaker embedding model: {exc}')
            self._pyannote_embedding_inference = None

        return self._pyannote_embedding_inference


    def _extract_pyannote_embedding(
        self,
        audio_path,
        turns: Optional[List[Dict]] = None,
    ) -> Optional[np.ndarray]:
        inference = self._get_pyannote_embedding_inference()
        if inference is None:
            return None

        try:
            from pyannote.core import Segment
            import torch
        except Exception as exc:
            logger.debug(f'Pyannote core unavailable for embedding extraction: {exc}')
            return None

        # Pre-load and mix to mono ourselves.  Letting PyAnnote load the raw
        # (potentially stereo) file directly causes it to do its own internal
        # channel-averaging which triggers a numpy "Mean of empty slice"
        # RuntimeWarning for certain audio inputs.  By passing a pre-mixed mono
        # waveform via PyAnnote's Mapping API we avoid that internal path entirely.
        try:
            raw_audio, sample_rate = sf.read(str(audio_path), always_2d=True, dtype='float32')
            if raw_audio.shape[0] == 0 or raw_audio.shape[1] == 0:
                return None
            if raw_audio.shape[1] > 1:
                mono_audio = raw_audio.mean(axis=1).astype(np.float32)
            else:
                mono_audio = raw_audio[:, 0].astype(np.float32)
            # PyAnnote Mapping API expects waveform shape (channels, samples)
            waveform = torch.from_numpy(mono_audio).unsqueeze(0)
            pyannote_file: dict = {'waveform': waveform, 'sample_rate': int(sample_rate)}
        except Exception as exc:
            logger.debug(f'Unable to pre-load audio for pyannote embedding ({audio_path}): {exc}')
            return None

        total_duration = mono_audio.shape[0] / float(sample_rate)

        segments: List[Tuple[float, float]] = []
        if turns:
            for turn in turns:
                start = max(0.0, float(turn.get('start', 0.0)))
                end = max(start, float(turn.get('end', start)))
                if (end - start) >= self.MIN_EMBEDDING_SEGMENT_SECONDS:
                    segments.append((start, end))

        if not segments:
            if total_duration < self.MIN_EMBEDDING_SEGMENT_SECONDS:
                return None
            segments = [(0.0, total_duration)]

        embeddings = []
        weights = []
        for start, end in segments:
            duration = end - start
            if duration <= 0:
                continue
            try:
                result = inference.crop(pyannote_file, Segment(start, end))
                if isinstance(result, tuple):
                    result = result[0]
                embedding = self._coerce_embedding(result)
                if embedding.size == 0:
                    continue
                embeddings.append(embedding)
                weights.append(duration)
            except Exception as exc:
                logger.debug(
                    f'Pyannote embedding extraction failed for {audio_path} '
                    f'segment {start:.2f}-{end:.2f}: {exc}'
                )

        if not embeddings:
            return None

        matrix = np.vstack(embeddings)
        weights_array = np.asarray(weights, dtype=np.float32)
        if weights_array.size == 0 or float(weights_array.sum()) <= 0:
            return matrix.mean(axis=0).astype(np.float32)
        return np.average(matrix, axis=0, weights=weights_array).astype(np.float32)

    @staticmethod
    def _to_mono(audio: np.ndarray) -> np.ndarray:
        if audio.size == 0:
            return np.zeros(0, dtype=np.float32)
        if audio.ndim == 1:
            return audio.astype(np.float32)
        if audio.shape[1] == 0:
            return np.zeros(0, dtype=np.float32)
        return np.mean(audio.astype(np.float32), axis=1)

    @classmethod
    def _extract_feature_vector(cls, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        """Extract a compact acoustic fingerprint from audio samples.

        Uses frequency-based features normalized for robustness to amplitude
        variation and background noise.
        """
        if audio.size == 0:
            return np.zeros(8, dtype=np.float32)

        x = cls._to_mono(audio)
        if x.size < max(256, sample_rate // 20):
            return np.zeros(8, dtype=np.float32)

        x = x - float(np.mean(x))
        peak = float(np.max(np.abs(x)))
        if peak > 1e-6:
            x = x / peak  # Normalize to [-1, 1]

        # Use voiced windows to reduce silence/noise influence.
        frame = max(256, int(sample_rate * 0.03))
        hop = max(128, int(sample_rate * 0.01))
        energies = []
        starts = []
        for i in range(0, max(1, x.size - frame), hop):
            chunk = x[i:i + frame]
            if chunk.size < frame:
                break
            energies.append(float(np.mean(chunk * chunk)))
            starts.append(i)

        # Use median threshold for robustness
        if energies:
            threshold = max(1e-7, float(np.median(energies)) * 0.5)
            voiced = [x[s:s + frame] for s, e in zip(starts, energies) if e >= threshold]
            if voiced:
                x = np.concatenate(voiced)

        if x.size < 512:
            return np.zeros(8, dtype=np.float32)

        # Windowed spectrum with normalization
        win = np.hanning(x.size)
        spec = np.abs(np.fft.rfft(x * win))
        freqs = np.fft.rfftfreq(x.size, d=1.0 / float(sample_rate))
        power = spec * spec
        total_power = float(np.sum(power))
        if total_power <= 1e-12:
            return np.zeros(8, dtype=np.float32)

        # Spectral features normalized for stability
        centroid = float(np.sum(freqs * power) / total_power)
        spread = float(np.sqrt(np.sum(((freqs - centroid) ** 2) * power) / total_power))
        cumulative = np.cumsum(power)
        rolloff_idx = int(np.searchsorted(cumulative, 0.85 * total_power))
        rolloff = float(freqs[min(rolloff_idx, freqs.size - 1)])

        # Speech-focused bands
        low_band = float(np.sum(power[(freqs >= 80) & (freqs <= 400)]))
        mid_band = float(np.sum(power[(freqs > 400) & (freqs <= 2000)]))
        high_band = float(np.sum(power[(freqs > 2000) & (freqs <= 4000)]))
        band_ratio = (low_band + 0.01) / (mid_band + 0.01)

        zcr = float(np.mean(np.abs(np.diff(np.signbit(x)).astype(np.float32))))
        rms = float(np.sqrt(np.mean(x * x)))

        # Voice band peaks - most speaker-distinctive
        voice_band = (freqs >= 80) & (freqs <= 1000)
        vb_freqs = freqs[voice_band]
        vb_power = power[voice_band]
        if vb_power.size >= 3 and float(np.sum(vb_power)) > 1e-12:
            top_idx = np.argpartition(vb_power, -2)[-2:]
            peak_freqs = np.sort(vb_freqs[top_idx])
            peak1 = float(peak_freqs[0])
            peak2 = float(peak_freqs[-1])
        else:
            peak1 = 0.0
            peak2 = 0.0

        # Normalize to avoid scale sensitivity
        feature = np.array([
            np.log1p(centroid / 1000.0),
            np.log1p(spread / 1000.0),
            np.log1p(rolloff / 1000.0),
            np.log1p(band_ratio),
            zcr * 100.0,
            np.log1p(rms),
            np.log1p(peak1 / 100.0),
            np.log1p(peak2 / 100.0),
        ], dtype=np.float32)
        return feature

    @classmethod
    def _feature_for_turns(cls, audio: np.ndarray, sample_rate: int, turns: List[Dict]) -> np.ndarray:
        """Build a feature vector from only the samples covered by speaker turns."""
        slices = []
        for turn in turns:
            start = max(0.0, float(turn.get('start', 0.0)))
            end = max(start, float(turn.get('end', start)))
            i0 = int(start * sample_rate)
            i1 = int(end * sample_rate)
            if i1 > i0 and i0 < audio.shape[0]:
                slices.append(audio[i0:min(i1, audio.shape[0])])
        if not slices:
            return np.zeros(8, dtype=np.float32)
        return cls._extract_feature_vector(np.concatenate(slices), sample_rate)

    @staticmethod
    def _embedding_distance(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Euclidean distance between embeddings."""
        if embedding1.size == 0 or embedding2.size == 0:
            return float('inf')
        return float(np.linalg.norm(embedding1 - embedding2))

    def _cosine_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings."""
        if embedding1.size == 0 or embedding2.size == 0:
            return 0.0

        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(np.dot(embedding1, embedding2) / (norm1 * norm2))

    def _best_match(
        self,
        embedding: Optional[np.ndarray],
        candidate_embeddings: Dict[str, np.ndarray],
        source: Optional[str] = None,
    ):
        if embedding is None or embedding.size == 0 or not candidate_embeddings:
            return None, 0.0, float('inf')

        best_match = None
        best_similarity = 0.0
        best_distance = float('inf')

        for global_speaker_id, existing_embedding in candidate_embeddings.items():
            if source is not None and self.speaker_sources.get(global_speaker_id) != source:
                continue
            similarity = self._cosine_similarity(embedding, existing_embedding)
            distance = self._embedding_distance(embedding, existing_embedding)
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = global_speaker_id
                best_distance = distance

        logger.debug(
            f"_best_match for source={source}: "
            f"tested {len([e for sid, e in candidate_embeddings.items() if source is None or self.speaker_sources.get(sid) == source])} candidates, "
            f"best={best_match} (sim={best_similarity:.4f}, dist={best_distance:.4f})"
        )

        return best_match, best_similarity, best_distance

    @staticmethod
    def _smooth_embedding(existing: np.ndarray, incoming: np.ndarray) -> np.ndarray:
        if existing.size == 0:
            return incoming.astype(np.float32)
        if incoming.size == 0:
            return existing.astype(np.float32)
        return (0.60 * existing + 0.40 * incoming).astype(np.float32)

    def _store_profile(
        self,
        speaker_id: str,
        source: Optional[str] = None,
        primary_embedding: Optional[np.ndarray] = None,
        fallback_embedding: Optional[np.ndarray] = None,
    ) -> None:
        if source is not None:
            current_source = self.speaker_sources.get(speaker_id)
            if current_source in (None, '', 'unknown'):
                self.speaker_sources[speaker_id] = source
            elif current_source != source:
                logger.debug(
                    f"Preserving source for {speaker_id}: existing={current_source}, incoming={source}"
                )

        if primary_embedding is not None and primary_embedding.size:
            if speaker_id in self.speaker_embeddings:
                self.speaker_embeddings[speaker_id] = self._smooth_embedding(
                    self.speaker_embeddings[speaker_id],
                    primary_embedding,
                )
            else:
                self.speaker_embeddings[speaker_id] = primary_embedding.astype(np.float32)

        if fallback_embedding is not None and fallback_embedding.size:
            if speaker_id in self.fallback_embeddings:
                self.fallback_embeddings[speaker_id] = self._smooth_embedding(
                    self.fallback_embeddings[speaker_id],
                    fallback_embedding,
                )
            else:
                self.fallback_embeddings[speaker_id] = fallback_embedding.astype(np.float32)

    def _match_or_create_speaker_id(
        self,
        embedding: Optional[np.ndarray],
        fallback_embedding: Optional[np.ndarray] = None,
        source: str = 'unknown',
        allow_existing_match: bool = True,
        similarity_threshold: Optional[float] = None,
        distance_threshold: float = 5.00,
        fallback_similarity_threshold: Optional[float] = None,
    ) -> str:
        """Find best matching speaker profile or create a new one.

        The matcher prefers pyannote embeddings. When those are unavailable, it
        falls back to the synthetic acoustic fingerprint extracted from audio.
        """
        if similarity_threshold is None:
            similarity_threshold = self.primary_similarity_threshold
        if fallback_similarity_threshold is None:
            fallback_similarity_threshold = self.fallback_similarity_threshold

        if allow_existing_match:
            primary_match, primary_similarity, primary_distance = self._best_match(
                embedding,
                self.speaker_embeddings,
                source=source,
            )
            fallback_match, fallback_similarity, fallback_distance = self._best_match(
                fallback_embedding,
                self.fallback_embeddings,
                source=source,
            )
        else:
            primary_match, primary_similarity, primary_distance = None, 0.0, float('inf')
            fallback_match, fallback_similarity, fallback_distance = None, 0.0, float('inf')

        logger.debug(
            f"Speaker matching for source={source}: "
            f"pyannote_sim={primary_similarity:.4f} (threshold={similarity_threshold:.4f}), "
            f"fallback_sim={fallback_similarity:.4f} (threshold={fallback_similarity_threshold:.4f})"
        )

        candidates = []
        if primary_match is not None and primary_similarity >= similarity_threshold:
            candidates.append(
                (
                    'pyannote',
                    primary_match,
                    primary_similarity,
                    primary_distance,
                    primary_similarity - similarity_threshold,
                )
            )
        if fallback_match is not None and fallback_similarity >= fallback_similarity_threshold:
            candidates.append(
                (
                    'fallback',
                    fallback_match,
                    fallback_similarity,
                    fallback_distance,
                    fallback_similarity - fallback_similarity_threshold,
                )
            )

        if candidates:
            logger.debug(
                f"Found {len(candidates)} candidate speaker(s): "
                f"{[(c[1], f'{c[0]}:{c[2]:.4f}') for c in candidates]}"
            )

        if candidates:
            same_speaker = len({candidate[1] for candidate in candidates}) == 1
            if same_speaker:
                chosen_source, chosen_speaker, chosen_similarity, chosen_distance, _ = candidates[0]
                if len(candidates) > 1:
                    # If both match the same speaker, prefer the stronger score.
                    candidates.sort(
                        key=lambda item: (
                            item[4],
                            1 if item[0] == 'pyannote' else 0,
                            item[2],
                        ),
                        reverse=True,
                    )
                    chosen_source, chosen_speaker, chosen_similarity, chosen_distance, _ = candidates[0]
            else:
                candidates.sort(
                    key=lambda item: (
                        item[4],
                        1 if item[0] == 'pyannote' else 0,
                        item[2],
                    ),
                    reverse=True,
                )
                chosen_source, chosen_speaker, chosen_similarity, chosen_distance, _ = candidates[0]

            logger.debug(
                f"Matched to {chosen_speaker} via {chosen_source} "
                f"(sim={chosen_similarity:.3f}, dist={chosen_distance:.3f})"
            )
            self._store_profile(
                chosen_speaker,
                source=source,
                primary_embedding=embedding,
                fallback_embedding=fallback_embedding,
            )
            self._save_speaker_map()
            return chosen_speaker

        # Otherwise, create a new global speaker.
        self.global_speaker_count += 1
        global_speaker_id = f"Speaker-{self.global_speaker_count}"
        logger.info(
            f"Created new speaker {global_speaker_id} "
            f"(source={source}, primary_sim={primary_similarity:.4f}, fallback_sim={fallback_similarity:.4f}, "
            f"pyannote_available={embedding is not None and embedding.size > 0}, "
            f"fallback_available={fallback_embedding is not None and fallback_embedding.size > 0})"
        )
        self._store_profile(
            global_speaker_id,
            source=source,
            primary_embedding=embedding,
            fallback_embedding=fallback_embedding,
        )
        self._save_speaker_map()
        return global_speaker_id

    def map_speaker_labels(self, speaker_turns: List[Dict], audio_path, source: str = 'unknown') -> List[Dict]:
        """Map local speaker labels in diarization turns to global speaker IDs.

        Args:
            speaker_turns: List of diarization turns with local speaker labels
            audio_path: Path to the chunk audio file

        Returns:
            Updated list of turns with global speaker IDs
        """
        if not speaker_turns:
            return speaker_turns

        audio = None
        sample_rate = None
        mono = None
        try:
            audio, sample_rate = sf.read(str(audio_path), always_2d=False)
            if sample_rate is not None and int(sample_rate) > 0:
                mono = self._to_mono(np.asarray(audio))
        except Exception as exc:
            logger.debug(f"Unable to read audio for fallback speaker mapping ({audio_path}): {exc}")

        # Get unique speakers in this batch
        unique_speakers = set(turn['speaker'] for turn in speaker_turns)

        local_to_global = {}

        # Map each local speaker to a global ID using audio features from that speaker's turns.
        for local_speaker in unique_speakers:
            turns = [t for t in speaker_turns if t['speaker'] == local_speaker]
            pyannote_embedding = self._extract_pyannote_embedding(audio_path, turns)
            fallback_embedding = None
            if (
                mono is not None
                and sample_rate is not None
                and np.isfinite(self.system_audio_fallback_min if str(source) == 'system_audio' else self.microphone_fallback_min)
            ):
                fallback_embedding = self._feature_for_turns(mono, int(sample_rate), turns)

            effective_similarity_threshold = self.primary_similarity_threshold
            effective_fallback_threshold = self.fallback_similarity_threshold
            force_new_id = False

            # Apply source-specific thresholds from config (disabling fallback as it's unreliable)
            if str(source) == 'system_audio':
                effective_similarity_threshold = self.system_audio_primary_min
                effective_fallback_threshold = self.system_audio_fallback_min
            elif str(source) == 'microphone':
                effective_similarity_threshold = self.microphone_primary_min
                effective_fallback_threshold = self.microphone_fallback_min

            if str(source) == 'system_audio':
                logger.debug(
                    "system_audio diarization match: "
                    f"pyannote_embedding={'yes' if pyannote_embedding is not None else 'no'}, "
                    f"sim_threshold={effective_similarity_threshold:.2f}, "
                    f"fallback_threshold={effective_fallback_threshold:.2f}, "
                    f"force_new={force_new_id}"
                )

            global_speaker_id = self._match_or_create_speaker_id(
                pyannote_embedding,
                fallback_embedding=fallback_embedding,
                source=source,
                allow_existing_match=not force_new_id,
                similarity_threshold=effective_similarity_threshold,
                fallback_similarity_threshold=effective_fallback_threshold,
            )
            local_to_global[local_speaker] = global_speaker_id
            logger.debug(
                f"Mapped local {local_speaker} → global {global_speaker_id} "
                f"({len(turns)} turn(s), {sum(t['end'] - t['start'] for t in turns):.1f}s total)"
            )

        for turn in speaker_turns:
            label = turn.get('speaker')
            if label in local_to_global:
                turn['speaker'] = local_to_global[label]

        return speaker_turns

    def get_chunk_speaker_id(
        self,
        audio_path,
        similarity_threshold: Optional[float] = None,
        distance_threshold: float = 5.00,
        source: str = 'unknown',
    ) -> str:
        """Assign a stable speaker ID for a chunk when diarization labels are unavailable."""
        try:
            pyannote_embedding = self._extract_pyannote_embedding(audio_path)
            fallback_embedding = None
            try:
                audio, sample_rate = sf.read(str(audio_path), always_2d=False)
                if np.isfinite(
                    self.system_audio_fallback_min if str(source) == 'system_audio' else self.microphone_fallback_min
                ):
                    fallback_embedding = self._extract_feature_vector(np.asarray(audio), int(sample_rate))
            except Exception as exc:
                logger.debug(f"Unable to read audio for chunk fallback embedding ({audio_path}): {exc}")

            effective_similarity_threshold = (
                similarity_threshold if similarity_threshold is not None else self.chunk_similarity_threshold
            )
            effective_fallback_threshold = self.fallback_similarity_threshold
            force_new_id = False

            # Apply source-specific chunk thresholds from config (disabling fallback as it's unreliable)
            if str(source) == 'system_audio':
                effective_similarity_threshold = self.system_audio_chunk_min
                effective_fallback_threshold = self.system_audio_fallback_min
            elif str(source) == 'microphone':
                effective_similarity_threshold = self.microphone_chunk_min
                effective_fallback_threshold = self.microphone_fallback_min

            if str(source) == 'system_audio':
                logger.debug(
                    "system_audio chunk fallback match: "
                    f"pyannote_embedding={'yes' if pyannote_embedding is not None else 'no'}, "
                    f"sim_threshold={effective_similarity_threshold:.2f}, "
                    f"fallback_threshold={effective_fallback_threshold:.2f}, "
                    f"force_new={force_new_id}"
                )

            return self._match_or_create_speaker_id(
                pyannote_embedding,
                fallback_embedding=fallback_embedding,
                source=source,
                allow_existing_match=not force_new_id,
                similarity_threshold=effective_similarity_threshold,
                distance_threshold=distance_threshold,
                fallback_similarity_threshold=effective_fallback_threshold,
            )
        except Exception as exc:
            logger.warning(f"Chunk-level speaker matching failed for {audio_path}: {exc}")
            self.global_speaker_count += 1
            speaker_id = f"Speaker-{self.global_speaker_count}"
            self._save_speaker_map()
            return speaker_id

    def get_stats(self) -> Dict:
        """Get statistics about speaker tracking."""
        return {
            'global_speaker_count': self.global_speaker_count,
            'embeddings_stored': len(self.speaker_embeddings),
        }


