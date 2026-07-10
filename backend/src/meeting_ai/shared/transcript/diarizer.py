from __future__ import annotations

import os
import logging
import warnings
from typing import List, Dict

from meeting_ai.shared.log.logger import logger
from meeting_ai.config import Config


class SpeakerDiarizer:
    """Optional pyannote-based speaker diarization helper.

    This is best-effort: when dependencies/token/model are unavailable, it
    gracefully disables itself and the pipeline continues without speaker labels.
    """

    def __init__(
        self,
        enabled: bool = True,
        model_name: str = 'pyannote/speaker-diarization-3.1',
        auth_token: str | None = None,
        device: str = 'cpu',
    ):
        self.enabled = enabled
        self.model_name = model_name
        self.device = device
        self.pipeline = None

        if not self.enabled:
            return

        # Check token from multiple sources in order of precedence:
        # 1. Explicitly passed auth_token parameter
        # 2. PYANNOTE_AUTH_TOKEN environment variable
        # 3. HF_TOKEN environment variable
        # 4. Config file (whisper.pyannote_auth_token or whisper.hf_token)
        token = (
            auth_token
            or os.getenv('PYANNOTE_AUTH_TOKEN')
            or os.getenv('HF_TOKEN')
            or Config.get('whisper.pyannote_auth_token', '')
            or Config.get('whisper.hf_token', '')
        )
        if not token:
            logger.warning(
                "Speaker diarization disabled: no Hugging Face token found. "
                "Set PYANNOTE_AUTH_TOKEN to enable speaker labeling."
            )
            self.enabled = False
            return

        try:
            from pyannote.audio import Pipeline
        except Exception as exc:
            logger.warning(f"Speaker diarization disabled: pyannote.audio not available ({exc})")
            self.enabled = False
            return

        try:
            # Suppress Lightning migration logger output during model loading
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
                        message='You have multiple `ModelCheckpoint` callback states.*',
                        category=UserWarning,
                    )
                    warnings.filterwarnings(
                        'ignore',
                        message='Lightning automatically upgraded your loaded checkpoint.*',
                        category=UserWarning,
                    )
                    try:
                        # pyannote.audio>=4 uses `token`, older releases used `use_auth_token`
                        self.pipeline = Pipeline.from_pretrained(self.model_name, token=token)
                    except TypeError:
                        # Fallback for older pyannote API
                        self.pipeline = Pipeline.from_pretrained(self.model_name, use_auth_token=token)
            finally:
                migration_logger.setLevel(previous_migration_level)
                migration_utils_logger.setLevel(previous_migration_utils_level)

            try:
                import torch

                if self.device and self.device != 'cpu':
                    self.pipeline.to(torch.device(self.device))
            except Exception:
                # If torch/device assignment fails, continue on default device.
                pass

            logger.info(f"Speaker diarization enabled with model: {self.model_name}")
        except Exception as exc:
            logger.warning(f"Speaker diarization disabled: unable to load model {self.model_name} ({exc})")
            self.enabled = False
            self.pipeline = None

    def diarize(self, audio_path) -> List[Dict[str, float | str]]:
        """Return diarization turns in local chunk time coordinates."""
        if not self.enabled or self.pipeline is None:
            return []

        try:
            with warnings.catch_warnings():
                warnings.filterwarnings(
                    'ignore',
                    message='std\(\): degrees of freedom is <= 0.*',
                    category=UserWarning,
                )
                diarization = self.pipeline(str(audio_path))
            annotation = diarization
            # pyannote.audio newer releases return DiarizeOutput with
            # Annotation stored in `speaker_diarization`.
            if hasattr(diarization, 'speaker_diarization'):
                annotation = getattr(diarization, 'speaker_diarization')

            if not hasattr(annotation, 'itertracks'):
                logger.warning(
                    f"Diarization failed for {audio_path}: unsupported output type "
                    f"{type(diarization).__name__}"
                )
                return []

            turns: List[Dict[str, float | str]] = []
            for turn, _, label in annotation.itertracks(yield_label=True):
                start = float(turn.start)
                end = float(turn.end)
                if end <= start:
                    continue
                turns.append({'start': start, 'end': end, 'speaker': str(label)})
            return turns
        except Exception as exc:
            logger.warning(f"Diarization failed for {audio_path}: {exc}")
            return []

