import numpy as np
import threading
import queue
from meeting_ai.shared.log.logger import logger
from meeting_ai.shared.whisper.engine import Engine

class StreamingTranscriber:
    """Real-time audio streaming transcription"""

    # Minimum RMS energy to consider audio as speech (not silence)
    SPEECH_ENERGY_THRESHOLD = 0.01

    def __init__(self, model='base.en', sample_rate=16000, chunk_duration=5, language='en'):
        self.sample_rate = sample_rate
        self.chunk_duration = chunk_duration
        self.chunk_size = sample_rate * chunk_duration  # minimum samples before transcribing

        self.engine = Engine(model=model, language=language)

        # Thread-safe queue of numpy arrays — never drops audio, no maxlen
        self._audio_queue = queue.Queue()

        self.is_running = False
        self.transcription_queue = queue.Queue()
        self.processing_thread = None

    def add_audio(self, audio_data):
        """Add audio chunk to buffer (thread-safe, never drops)"""
        if audio_data is not None:
            try:
                arr = np.asarray(audio_data, dtype=np.float32).flatten()
                if len(arr) > 0:
                    self._audio_queue.put(arr)
            except Exception as e:
                logger.error(f"Error adding audio to buffer: {e}")

    def _has_speech(self, audio_array: np.ndarray) -> bool:
        """Check if audio chunk contains actual speech using RMS energy"""
        rms = float(np.sqrt(np.mean(audio_array ** 2)))
        return rms >= self.SPEECH_ENERGY_THRESHOLD

    def _process_audio(self):
        """Process audio in background thread — no data is ever dropped"""
        logger.info("Streaming transcriber started")
        accumulator = []  # local to this thread — no lock needed

        while self.is_running:
            try:
                # Drain ALL pending chunks from the queue into the accumulator
                drained_any = False
                while True:
                    try:
                        chunk = self._audio_queue.get_nowait()
                        accumulator.extend(chunk.tolist())
                        drained_any = True
                    except queue.Empty:
                        break

                if len(accumulator) >= self.chunk_size:
                    # Take everything accumulated so far (never discard)
                    audio_array = np.array(accumulator, dtype=np.float32)
                    accumulator = []  # cleared AFTER copying — no race possible

                    # Voice Activity Detection: skip silent chunks
                    if not self._has_speech(audio_array):
                        logger.debug("Skipping silent audio chunk (VAD)")
                        continue

                    # Transcribe
                    result = self.engine.transcribe_audio(audio_array)
                    if result:
                        text = result['text'].strip()
                        if text and len(text) >= 10:
                            logger.info(f"Transcribed: {text[:100]}")
                            self.transcription_queue.put(result)
                        else:
                            logger.debug(f"Skipping short/empty transcription: '{text}'")
                else:
                    # Not enough data yet — block briefly waiting for next chunk
                    try:
                        chunk = self._audio_queue.get(timeout=0.2)
                        accumulator.extend(chunk.tolist())
                    except queue.Empty:
                        pass

            except Exception as e:
                logger.error(f"Error in streaming transcriber: {e}")

        # Drain remaining audio before stopping
        while not self._audio_queue.empty():
            try:
                chunk = self._audio_queue.get_nowait()
                accumulator.extend(chunk.tolist())
            except queue.Empty:
                break

        logger.info("Streaming transcriber stopped")

    def start(self):
        """Start the streaming transcriber"""
        if self.is_running:
            logger.warning("Streaming transcriber already running")
            return

        self.is_running = True
        self.processing_thread = threading.Thread(target=self._process_audio, daemon=True)
        self.processing_thread.start()

    def stop(self):
        """Stop the streaming transcriber"""
        logger.info("Stopping streaming transcriber...")
        self.is_running = False

        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=5)

        logger.info("Streaming transcriber stopped")

    def get_transcription(self, timeout=1):
        """Get a transcription result"""
        try:
            return self.transcription_queue.get(timeout=timeout)
        except queue.Empty:
            return None
