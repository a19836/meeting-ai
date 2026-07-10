import numpy as np
import threading
from meeting_ai.shared.log.logger import logger

class AudioMixer:
    """Mix audio from multiple sources (microphone + system audio)"""

    def __init__(self, sample_rate=16000, channels=2):
        self.sample_rate = sample_rate
        self.channels = channels
        self.buffers = {}
        self._lock = threading.Lock()

    def add_source(self, source_name, audio_data):
        """Add audio data from a source"""
        with self._lock:
            self.buffers[source_name] = audio_data

    def mix(self, normalize=True):
        """Mix all audio sources together"""
        with self._lock:
            if not self.buffers:
                return None
            # Take a snapshot so iteration is safe while other threads call add_source
            buffers_snapshot = dict(self.buffers)
            self.buffers.clear()

        # Convert all to mono numpy arrays
        mono_arrays = []
        max_len = 0

        try:
            for source_name, data in buffers_snapshot.items():
                if data is not None:
                    # Use asarray to avoid copying if already numpy array
                    arr = np.asarray(data, dtype=np.float32)

                    # Convert to mono if stereo/multi-channel
                    if arr.ndim == 2:
                        # Multi-channel audio - convert to mono
                        arr = np.mean(arr, axis=1, dtype=np.float32)
                    elif arr.ndim != 1:
                        logger.warning(f"Unexpected audio dimension for {source_name}: {arr.ndim}D, converting to 1D")
                        arr = arr.flatten()

                    # Ensure it's 1D
                    if arr.ndim == 1 and len(arr) > 0:
                        mono_arrays.append(arr)
                        max_len = max(max_len, len(arr))

            if not mono_arrays:
                return None

            # Pad shorter arrays with zeros to same length
            padded = []
            for arr in mono_arrays:
                if len(arr) < max_len:
                    padding = np.zeros(max_len - len(arr), dtype=np.float32)
                    arr = np.concatenate([arr, padding], dtype=np.float32)
                padded.append(arr)

            # Mix by averaging all sources
            try:
                # Stack all arrays and compute mean
                stacked = np.stack(padded, dtype=np.float32)  # Shape: (n_sources, n_samples)
                mixed = np.mean(stacked, axis=0, dtype=np.float32)
            except Exception as e:
                logger.error(f"Error stacking audio arrays: {e}")
                # Fallback: just use first source
                mixed = mono_arrays[0] if mono_arrays else None

            if mixed is None:
                return None

            # Normalize to prevent clipping
            if normalize:
                max_val = np.max(np.abs(mixed))
                if max_val > 1.0:
                    mixed = (mixed / max_val * 0.95).astype(np.float32)

            return mixed

        except Exception as e:
            logger.error(f"Error in mixer: {e}")
            return None


    def merge_stereo_to_mono(self, stereo_data):
        """Convert stereo to mono by averaging channels"""
        if stereo_data is None:
            return None

        try:
            stereo_arr = np.asarray(stereo_data, dtype=np.float32)

            if stereo_arr.ndim == 1:
                # Already mono
                return stereo_arr
            elif stereo_arr.ndim == 2:
                # Stereo or multi-channel - compute mean efficiently
                mono = np.mean(stereo_arr, axis=1, dtype=np.float32)
                return mono.astype(np.float32)
            else:
                logger.warning(f"Unexpected audio shape: {stereo_arr.shape}")
                return stereo_arr
        except Exception as e:
            logger.error(f"Error converting stereo to mono: {e}")
            return None
