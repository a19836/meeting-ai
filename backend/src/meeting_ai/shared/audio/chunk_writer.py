from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf

from meeting_ai.shared.log.logger import logger


class AudioChunkWriter:
    """Persist mixed audio chunks to disk before transcription.

    Files are written atomically so the transcriber only sees fully closed WAV
    files. Each audio file gets a JSON sidecar with timing metadata.
    """

    def __init__(self, session_dir, sample_rate=16000, subdir='audio_chunks'):
        self.session_dir = Path(session_dir)
        self.sample_rate = sample_rate

        self.base_dir = self.session_dir / subdir
        self.pending_dir = self.base_dir / 'pending'
        self.processing_dir = self.base_dir / 'processing'
        self.failed_dir = self.base_dir / 'failed'

        for directory in (self.base_dir, self.pending_dir, self.processing_dir, self.failed_dir):
            directory.mkdir(parents=True, exist_ok=True)

        logger.info(f"Audio chunk directory: {self.pending_dir}")

    def write_chunk(self, audio_data, chunk_index, start_time_seconds):
        """Write one closed WAV chunk plus metadata into the pending queue.

        Args:
            audio_data: Either a raw numpy-like audio array or a payload dict
                emitted by `Recorder.get_audio_chunk()`.
            chunk_index: Sequential file index.
            start_time_seconds: Absolute session offset for the start of the
                saved chunk file.
        """
        payload = audio_data if isinstance(audio_data, dict) else {'audio': audio_data}

        source = str(payload.get('source', 'mixed'))
        audio_array = np.asarray(payload.get('audio'), dtype=np.float32).flatten()
        if len(audio_array) == 0:
            return None

        advance_samples = int(payload.get('advance_samples', len(audio_array)))
        leading_overlap_samples = int(payload.get('leading_overlap_samples', 0))
        is_partial = bool(payload.get('is_partial', False))

        base_name = f"chunk_{chunk_index:06d}_{source}"
        wav_tmp = self.pending_dir / f"{base_name}.wav.tmp"
        wav_final = self.pending_dir / f"{base_name}.wav"
        meta_tmp = self.pending_dir / f"{base_name}.json.tmp"
        meta_final = self.pending_dir / f"{base_name}.json"

        sf.write(str(wav_tmp), audio_array, self.sample_rate, subtype='PCM_16', format='WAV')

        metadata = {
            'chunk_index': chunk_index,
            'source': source,
            'file_name': wav_final.name,
            'sample_rate': self.sample_rate,
            'num_samples': int(len(audio_array)),
            'start_time_seconds': float(start_time_seconds),
            'end_time_seconds': float(start_time_seconds + (len(audio_array) / self.sample_rate)),
            'advance_samples': advance_samples,
            'advance_seconds': float(advance_samples / self.sample_rate),
            'leading_overlap_samples': leading_overlap_samples,
            'leading_overlap_seconds': float(leading_overlap_samples / self.sample_rate),
            'is_partial': is_partial,
            'created_at': datetime.now().isoformat(),
        }

        with open(meta_tmp, 'w', encoding='utf-8') as handle:
            json.dump(metadata, handle, indent=2)

        wav_tmp.replace(wav_final)
        meta_tmp.replace(meta_final)
        logger.debug(f"Saved audio chunk: {wav_final.name}")

        return {
            'audio_path': wav_final,
            'metadata_path': meta_final,
            'metadata': metadata,
        }


