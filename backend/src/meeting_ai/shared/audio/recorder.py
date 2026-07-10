import sounddevice as sd
import numpy as np
import threading
import queue
import time
import shutil
import subprocess
from meeting_ai.shared.log.logger import logger
from meeting_ai.shared.audio.devices import find_microphone, find_loopback_device, find_default_monitor_source

class Recorder:
    """Record audio from microphone and system audio as separate streams."""

    def __init__(self, sample_rate=16000, block_size=None, use_system_audio=True, chunk_size=None):
        self.sample_rate = sample_rate
        self.use_system_audio = use_system_audio
        self.block_size = block_size or max(sample_rate // 2, 1024)  # ~0.5s blocks

        self.audio_queue = queue.Queue()
        self.is_recording = False
        self.threads = []

        self.mic_device = None
        self.mic_device_name = None
        self.system_device = None
        self.mic_stream = None
        self.system_stream = None
        self.system_process = None
        self.system_backend = None
        self.system_source_name = None
        self.system_audio_disabled_reason = None
        self.stream_lock = threading.Lock()

        self._setup_devices()

    def _setup_devices(self):
        self.mic_device, mic_info = find_microphone()
        if self.mic_device is not None:
            self.mic_device_name = mic_info.get('name')
            logger.info(f"Using microphone: {mic_info['name']}")
        else:
            logger.warning("No microphone found! Using default input device.")
            self.mic_device = sd.default.device[0]
            self.mic_device_name = f"default-input:{self.mic_device}"

        if self.use_system_audio:
            monitor_source, monitor_info = find_default_monitor_source()
            if monitor_source and shutil.which('parec'):
                self.system_backend = 'pulse_monitor'
                self.system_device = monitor_source
                self.system_source_name = monitor_source
                logger.info(f"Using PulseAudio monitor source for system audio: {monitor_source}")
            else:
                if monitor_source and not shutil.which('parec'):
                    logger.warning(
                        "Monitor source detected but `parec` is unavailable; "
                        "trying sounddevice fallback for system audio capture."
                    )
                self.system_device, sys_info = find_loopback_device()
                if self.system_device is not None:
                    self.system_backend = 'sounddevice'
                    self.system_source_name = sys_info['name']
                    logger.info(f"Using sounddevice system audio device: {sys_info['name']}")
                else:
                    # Final fallback: some Linux setups only expose a generic
                    # Pulse/PipeWire input to PortAudio (e.g., "pulse", "default").
                    self.system_device, sys_info = self._find_generic_system_audio_device()
                    if self.system_device is not None:
                        self.system_backend = 'sounddevice_generic'
                        self.system_source_name = sys_info['name']
                        logger.warning(
                            "Using generic system audio input fallback device: "
                            f"{sys_info['name']}"
                        )
                    else:
                        self.system_audio_disabled_reason = (
                            "No monitor/loopback source available for system audio capture"
                        )
                        logger.warning(
                            "No system audio device found. Will record only microphone. "
                            f"Reason: {self.system_audio_disabled_reason}"
                        )
                        self.use_system_audio = False

    def _find_generic_system_audio_device(self):
        """Best-effort fallback for environments with only generic Pulse/PipeWire inputs."""
        try:
            devices = sd.query_devices()
        except Exception as exc:
            logger.debug(f"Unable to query audio devices for generic fallback: {exc}")
            return None, None

        preferred_tokens = ('pulse', 'pipewire', 'monitor', 'loopback')
        for i, device in enumerate(devices):
            if device.get('max_input_channels', 0) <= 0:
                continue
            name = str(device.get('name', ''))
            lowered = name.lower()
            if any(token in lowered for token in preferred_tokens):
                return i, device

        # Last resort: default input device, if any.
        try:
            default_in = sd.default.device[0]
            if default_in is not None and devices[default_in].get('max_input_channels', 0) > 0:
                return default_in, devices[default_in]
        except Exception:
            pass

        return None, None

    @staticmethod
    def _read_exact(pipe, byte_count):
        if pipe is None or byte_count <= 0:
            return b''

        chunks = []
        remaining = byte_count
        while remaining > 0:
            chunk = pipe.read(remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)

        return b''.join(chunks)

    @staticmethod
    def _terminate_process(process, timeout=1.0, close_stdout=True):
        if process is None:
            return

        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=timeout)
        except Exception:
            pass
        finally:
            if close_stdout:
                try:
                    if process.stdout is not None:
                        process.stdout.close()
                except Exception:
                    pass

    def _drain_system_process_tail(self, process):
        """Drain any buffered bytes left after process termination and queue them."""
        if process is None or process.stdout is None:
            return

        try:
            tail = process.stdout.read()
        except Exception:
            tail = b''

        if not tail:
            try:
                process.stdout.close()
            except Exception:
                pass
            return

        dtype_size = np.dtype(np.float32).itemsize
        aligned_size = len(tail) - (len(tail) % dtype_size)
        if aligned_size <= 0:
            logger.warning(f"Discarding {len(tail)} trailing system-audio bytes (unaligned float32 frame)")
            try:
                process.stdout.close()
            except Exception:
                pass
            return

        if aligned_size != len(tail):
            logger.warning(
                f"Trimming trailing system-audio bytes from {len(tail)} to {aligned_size} for float32 alignment"
            )

        samples = np.frombuffer(tail[:aligned_size], dtype=np.float32).copy()
        if len(samples) > 0:
            self._push_source_block('system_audio', samples)
            logger.info(f"Queued trailing system-audio tail: {len(samples)} samples")

        try:
            process.stdout.close()
        except Exception:
            pass

    @staticmethod
    def _to_mono(data):
        arr = np.asarray(data, dtype=np.float32)
        if arr.ndim == 2:
            if arr.shape[1] == 1:
                return arr[:, 0].astype(np.float32, copy=False)
            return np.mean(arr, axis=1, dtype=np.float32)
        return arr.flatten().astype(np.float32, copy=False)

    def _push_source_block(self, source, block):
        if block is None or len(block) == 0:
            return

        self.audio_queue.put(
            {
                'source': source,
                'audio': np.asarray(block, dtype=np.float32),
                'sample_rate': self.sample_rate,
                'captured_at': time.time(),
            }
        )

    def _record_microphone(self):
        stream = None
        try:
            logger.info("Microphone recording started")
            stream = sd.InputStream(
                device=self.mic_device,
                channels=1,
                samplerate=self.sample_rate,
                dtype=np.float32,
                blocksize=self.block_size,
                latency='low',
            )

            with self.stream_lock:
                self.mic_stream = stream

            stream.start()

            while self.is_recording:
                try:
                    data, overflowed = stream.read(self.block_size)
                    if overflowed:
                        logger.warning("Microphone stream overflow")
                    self._push_source_block('microphone', self._to_mono(data))
                except Exception as e:
                    if self.is_recording:
                        logger.error(f"Error reading microphone: {e}")
                    break

            logger.info("Microphone recording stopped")

        except Exception as e:
            logger.error(f"Microphone recording error: {e}")
        finally:
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass
            with self.stream_lock:
                self.mic_stream = None

    def _record_system_audio(self):
        if not self.use_system_audio or self.system_device is None:
            return

        if self.system_backend == 'pulse_monitor':
            return self._record_system_audio_pulse_monitor()

        return self._record_system_audio_sounddevice()

    def _record_system_audio_sounddevice(self):
        """Capture system audio through a PortAudio input device."""

        stream = None
        try:
            logger.info("System audio recording started")
            stream = sd.InputStream(
                device=self.system_device,
                channels=2,
                samplerate=self.sample_rate,
                dtype=np.float32,
                blocksize=self.block_size,
                latency='low',
            )

            with self.stream_lock:
                self.system_stream = stream

            stream.start()

            while self.is_recording:
                try:
                    data, overflowed = stream.read(self.block_size)
                    if overflowed:
                        logger.warning("System audio stream overflow")
                    self._push_source_block('system_audio', self._to_mono(data))
                except Exception as e:
                    if self.is_recording:
                        logger.error(f"Error reading system audio: {e}")
                    break

            logger.info("System audio recording stopped")

        except Exception as e:
            logger.error(f"System audio recording error: {e}")
        finally:
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass
            with self.stream_lock:
                self.system_stream = None

    def _record_system_audio_pulse_monitor(self):
        process = None
        frame_bytes = self.block_size * np.dtype(np.float32).itemsize
        total_bytes_read = 0
        total_blocks = 0
        read_failures = 0

        try:
            logger.info(f"System audio recording started via PulseAudio monitor: {self.system_device}")
            logger.info(f"Expecting {self.block_size} samples/block ({frame_bytes} bytes)")

            command = [
                'parec',
                '--record',
                '--raw',
                f'--device={self.system_device}',
                '--client-name=meeting-ai',
                '--stream-name=meeting-ai-system-audio',
                f'--rate={self.sample_rate}',
                '--format=float32le',
                '--channels=1',
                '--latency-msec=50',
            ]

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=frame_bytes * 8,
            )

            with self.stream_lock:
                self.system_process = process

            while self.is_recording:
                try:
                    payload = self._read_exact(process.stdout, frame_bytes)
                    if not payload:
                        logger.warning(f"System audio stream ended (read {total_bytes_read} bytes in {total_blocks} blocks)")
                        break

                    if len(payload) < frame_bytes:
                        read_failures += 1
                        if self.is_recording:
                            logger.warning(
                                f"Incomplete system audio block: got {len(payload)}/{frame_bytes} bytes "
                                f"(failure #{read_failures})"
                            )
                        if read_failures > 5:
                            logger.error("Too many system audio read failures, stopping")
                            break
                        # Still process the incomplete block instead of skipping it
                        samples = np.frombuffer(payload, dtype=np.float32).copy()
                        self._push_source_block('system_audio', samples)
                        total_bytes_read += len(payload)
                        total_blocks += 1
                        continue

                    samples = np.frombuffer(payload, dtype=np.float32).copy()
                    self._push_source_block('system_audio', samples)
                    total_bytes_read += len(payload)
                    total_blocks += 1
                    read_failures = 0  # Reset on success

                except Exception as e:
                    if self.is_recording:
                        logger.error(f"Error reading system audio block: {e}")
                    break

            logger.info(
                f"System audio recording stopped. Total: {total_blocks} blocks, {total_bytes_read} bytes "
                f"({total_bytes_read / float(np.dtype(np.float32).itemsize * self.sample_rate):.2f}s of audio)"
            )

            # Log any stderr output from parec
            if process and process.stderr:
                try:
                    stderr = process.stderr.read().decode('utf-8', errors='ignore')
                    if stderr.strip():
                        logger.debug(f"parec stderr: {stderr}")
                except Exception:
                    pass

        except Exception as e:
            logger.error(f"System audio monitor recording error: {e}")
        finally:
            self._terminate_process(process)
            with self.stream_lock:
                if self.system_process is process:
                    self.system_process = None

            # If monitor backend failed immediately, try a sounddevice fallback
            # instead of silently losing system_audio for the full session.
            if self.is_recording and total_blocks == 0:
                fallback_device, fallback_info = find_loopback_device()
                if fallback_device is None:
                    fallback_device, fallback_info = self._find_generic_system_audio_device()
                if fallback_device is not None:
                    self.system_backend = 'sounddevice_fallback'
                    self.system_device = fallback_device
                    self.system_source_name = fallback_info['name']
                    logger.warning(
                        "Pulse monitor capture produced no blocks; retrying via "
                        f"sounddevice device: {self.system_source_name}"
                    )
                    self._record_system_audio_sounddevice()

    def start(self):
        if self.is_recording:
            logger.warning("Recording already in progress")
            return

        self.is_recording = True
        logger.info("Starting audio recording...")

        self.threads = []

        mic_thread = threading.Thread(target=self._record_microphone, daemon=True)
        mic_thread.start()
        self.threads.append(mic_thread)

        if self.use_system_audio:
            sys_thread = threading.Thread(target=self._record_system_audio, daemon=True)
            sys_thread.start()
            self.threads.append(sys_thread)

    def stop(self):
        logger.info("Stopping audio recording...")
        self.is_recording = False

        with self.stream_lock:
            system_process = self.system_process

        self._terminate_process(system_process, close_stdout=False)
        self._drain_system_process_tail(system_process)

        # Wait for threads to exit their while loops naturally (max 2 seconds)
        timeout_per_thread = 2.0
        for thread in self.threads:
            if thread.is_alive():
                thread.join(timeout=timeout_per_thread)

        # Give a bit more time for stream cleanup in finally blocks
        time.sleep(0.2)

        # Verify streams are cleaned up
        with self.stream_lock:
            if self.mic_stream is not None:
                logger.warning("Mic stream still exists, forcing cleanup")
                try:
                    self.mic_stream.stop()
                except Exception:
                    pass
                try:
                    self.mic_stream.close()
                except Exception:
                    pass
                self.mic_stream = None

            if self.system_stream is not None:
                logger.warning("System stream still exists, forcing cleanup")
                try:
                    self.system_stream.stop()
                except Exception:
                    pass
                try:
                    self.system_stream.close()
                except Exception:
                    pass
                self.system_stream = None

            if self.system_process is not None:
                logger.warning("System audio process still exists, forcing cleanup")
                process = self.system_process
                self.system_process = None
                self._terminate_process(process)

        # Force cleanup of any remaining threads
        for thread in self.threads:
            if thread.is_alive():
                logger.warning(f"Thread {thread.name} still alive after cleanup")

        self.threads.clear()

        # Additional delay to allow PulseAudio to fully clean up
        time.sleep(0.1)
        logger.info("Audio recording stopped")

    def get_audio_chunk(self, timeout=5):
        """Get next per-source audio block payload."""
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
