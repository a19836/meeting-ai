from pathlib import Path
from datetime import datetime
import json
import re
from difflib import SequenceMatcher

from meeting_ai.config import Config
from meeting_ai.shared.log.logger import logger

class Writer:
    """Write transcriptions to files"""

    def __init__(self, output_dir='../transcripts', session_name=None, session_dir=None, resume=False, segment_callback=None):
        if session_dir is not None:
            self.session_dir = Path(session_dir)
            self.output_dir = self.session_dir.parent
        else:
            self.output_dir = Path(output_dir)
            self.output_dir.mkdir(parents=True, exist_ok=True)
            if session_name is None:
                session_name = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.session_dir = self.output_dir / session_name

        self.session_dir.mkdir(parents=True, exist_ok=True)

        # File paths
        self.transcript_file = self.session_dir / 'transcript.md'
        self.json_file = self.session_dir / 'transcript.json'
        self.summary_file = self.session_dir / 'summary.md'

        # Initialize files
        self.segments = []
        self.transcript_language = None
        self.segment_callback = segment_callback
        self.audio_devices = {
            'microphone': None,
            'system_audio': None,
        }
        if resume:
            self._load_existing_segments()
            if not self.transcript_file.exists():
                self._write_header()
        else:
            self._write_header()

        logger.info(f"Transcript output directory: {self.session_dir}")
        self.cross_source_dedup_enabled = bool(
            Config.get('transcript.cross_source_dedup_enabled', True)
        )
        self.cross_source_dedup_window_seconds = float(
            Config.get('transcript.cross_source_dedup_window_seconds', 12.0)
        )
        self.cross_source_dedup_similarity = float(
            Config.get('transcript.cross_source_dedup_similarity', 0.92)
        )
        self.cross_source_dedup_min_chars = int(
            Config.get('transcript.cross_source_dedup_min_chars', 16)
        )
        source_priority = Config.get(
            'transcript.cross_source_dedup_source_priority',
            ['system_audio', 'microphone'],
        )
        if not isinstance(source_priority, list):
            source_priority = ['system_audio', 'microphone']
        priority_count = len(source_priority)
        self.cross_source_source_priority = {
            str(name).strip().lower(): (priority_count - index)
            for index, name in enumerate(source_priority)
            if str(name).strip()
        }

    def _source_priority(self, source):
        return self.cross_source_source_priority.get(str(source or '').strip().lower(), 0)

    @staticmethod
    def _normalize_for_dedup(text):
        cleaned = re.sub(r'\s+', ' ', str(text or '').strip().lower())
        cleaned = re.sub(r'[^a-z0-9 ]+', '', cleaned)
        return cleaned.strip()

    def _is_cross_source_duplicate(self, text, start_time, source):
        if not self.cross_source_dedup_enabled:
            return False
        if start_time is None or not source:
            return False

        normalized_text = self._normalize_for_dedup(text)
        if len(normalized_text) < self.cross_source_dedup_min_chars:
            return False

        for index in range(len(self.segments) - 1, -1, -1):
            prior = self.segments[index]
            prior_source = prior.get('source')
            if not prior_source or prior_source == source:
                continue

            prior_start = prior.get('start_time')
            if prior_start is None:
                continue

            if float(start_time) - float(prior_start) > self.cross_source_dedup_window_seconds:
                break

            prior_text = self._normalize_for_dedup(prior.get('text', ''))
            if len(prior_text) < self.cross_source_dedup_min_chars:
                continue

            contains_duplicate = (
                normalized_text in prior_text or prior_text in normalized_text
            )
            similarity = SequenceMatcher(None, normalized_text, prior_text).ratio()
            if contains_duplicate or similarity >= self.cross_source_dedup_similarity:
                current_priority = self._source_priority(source)
                prior_priority = self._source_priority(prior_source)

                if current_priority > prior_priority:
                    logger.info(
                        "Replacing lower-priority cross-source duplicate segment "
                        f"({prior_source} -> {source}, sim={similarity:.2f}): {text[:80]}"
                    )
                    del self.segments[index]
                    continue

                logger.info(
                    "Dropping cross-source duplicate segment "
                    f"({source} ~ {prior_source}, sim={similarity:.2f}): {text[:80]}"
                )
                return True

        return False

    def _load_existing_segments(self):
        """Load existing JSON transcript if resuming a session."""
        if not self.json_file.exists():
            return

        try:
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, list):
                self.segments = data
        except Exception as e:
            logger.warning(f"Unable to load existing transcript JSON: {e}")

    def _write_header(self):
        """Write header to transcript file"""
        language_label = self.transcript_language or 'unknown'
        microphone_device = self.audio_devices.get('microphone') or 'unknown'
        system_audio_device = self.audio_devices.get('system_audio') or 'disabled'
        header = f"""# Meeting Transcript
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Session: {self.session_dir.name}
Language: {language_label}

## Audio Devices
- Microphone: {microphone_device}
- System Audio: {system_audio_device}

---

## Transcription

"""
        with open(self.transcript_file, 'w') as f:
            f.write(header)

    def set_language(self, language):
        """Set transcript language metadata and refresh markdown header."""
        normalized = str(language or '').strip().lower()
        if not normalized:
            return
        if self.transcript_language == normalized:
            return

        self.transcript_language = normalized
        if self.segments:
            self._rewrite_transcript_sorted()
        else:
            self._write_header()

    def set_audio_devices(self, microphone=None, system_audio=None):
        """Set transcript audio device metadata and refresh markdown header."""
        updates = {
            'microphone': str(microphone).strip() if microphone else None,
            'system_audio': str(system_audio).strip() if system_audio else None,
        }
        if updates == self.audio_devices:
            return

        self.audio_devices = updates
        if self.segments:
            self._rewrite_transcript_sorted()
        else:
            self._write_header()

    def add_segment(self, text, start_time=None, end_time=None, confidence=None, source=None, speaker=None):
        """Add a transcription segment"""
        # Validate and clean text
        if not text:
            return

        cleaned_text = text.strip()

        # Skip empty or punctuation-only segments
        if not cleaned_text:
            return

        # Skip if only punctuation/whitespace
        if all(c in '.,!?;:\'"- \n\t' for c in cleaned_text):
            return

        if self._is_cross_source_duplicate(cleaned_text, start_time, source):
            return

        segment = {
            'text': cleaned_text,
            'timestamp': datetime.now().isoformat(),
            'start_time': start_time,
            'end_time': end_time,
            'confidence': confidence,
            'source': source,
            'speaker': speaker,
        }

        self.segments.append(segment)
        self._append_to_transcript(segment)
        self._emit_segment_callback(segment)

    def _emit_segment_callback(self, segment):
        if not self.segment_callback:
            return

        try:
            self.segment_callback(dict(segment))
        except Exception as exc:
            logger.warning(f"Segment callback failed: {exc}")

    def _append_to_transcript(self, segment):
        """Append segment to markdown transcript file"""
        time_str = ""
        if segment['start_time'] is not None:
            time_str = f"[{self._format_time(segment['start_time'])}] "

        source_prefix = ""
        if segment.get('source'):
            source_prefix = f"[{segment['source']}] "

        speaker_prefix = ""
        if segment.get('speaker'):
            speaker_prefix = f"[{segment['speaker']}] "

        line = f"{time_str}{source_prefix}{speaker_prefix}{segment['text']}\n\n"

        with open(self.transcript_file, 'a', encoding='utf-8') as f:
            f.write(line)

    def _sorted_segments(self):
        """Return segments sorted by timeline for final merged output."""
        return sorted(
            self.segments,
            key=lambda s: (
                float(s['start_time']) if s.get('start_time') is not None else float('inf'),
                s.get('timestamp', ''),
            ),
        )

    def _rewrite_transcript_sorted(self):
        """Rewrite markdown transcript in chronological order.

        During recording we append in processing order for responsiveness, but
        final file output should be timeline-accurate when multiple sources are
        transcribed independently.
        """
        self._write_header()
        for segment in self._sorted_segments():
            self._append_to_transcript(segment)

    def add_segments(self, segments, time_offset=0.0, min_segment_start=0.0, source=None):
        """Add multiple segments from transcription result.

        Args:
            segments: Iterable of Whisper segment objects or dicts.
            time_offset: Offset in seconds to make per-file timestamps global
                within the full session.
            min_segment_start: Minimum local segment start in seconds to keep.
                Used to drop duplicated leading-overlap text from chunked audio.
        """
        added_count = 0

        for segment in segments:
            if isinstance(segment, dict):
                text = segment.get('text', '')
                start = segment.get('start_time')
                end = segment.get('end_time')
                speaker = segment.get('speaker')
            else:
                text = segment.text if hasattr(segment, 'text') else str(segment)
                start = segment.start if hasattr(segment, 'start') else None
                end = segment.end if hasattr(segment, 'end') else None
                speaker = segment.speaker if hasattr(segment, 'speaker') else None

            # Skip empty or minimal text
            if not text or not text.strip():
                logger.debug(f"Skipping empty segment: '{text}'")
                continue

            if start is not None and start < min_segment_start:
                logger.debug(
                    f"Skipping overlapped segment before {min_segment_start:.2f}s: '{text.strip()}'"
                )
                continue

            if start is not None:
                start += time_offset
            if end is not None:
                end += time_offset

            self.add_segment(text, start_time=start, end_time=end, source=source, speaker=speaker)
            added_count += 1

        if added_count > 0:
            logger.debug(f"Added {added_count} non-empty segments")

    def _format_time(self, seconds):
        """Format seconds to MM:SS"""
        if seconds is None:
            return "00:00"

        mins = int(seconds) // 60
        secs = int(seconds) % 60
        return f"{mins:02d}:{secs:02d}"

    def save_json(self):
        """Save segments as JSON"""
        ordered_segments = self._sorted_segments()
        self.segments = ordered_segments

        with open(self.json_file, 'w', encoding='utf-8') as f:
            json.dump(ordered_segments, f, indent=2, ensure_ascii=False)

        self._rewrite_transcript_sorted()
        logger.info(f"Saved JSON transcript: {self.json_file}")

    @staticmethod
    def _to_sentence(text):
        sentence = ' '.join(str(text or '').split()).strip()
        if not sentence:
            return ''
        if sentence[-1] not in '.!?':
            sentence += '.'
        return sentence

    def _estimate_duration_seconds(self):
        end_values = []
        for segment in self.segments:
            end_time = segment.get('end_time')
            start_time = segment.get('start_time')
            if end_time is not None:
                end_values.append(float(end_time))
            elif start_time is not None:
                end_values.append(float(start_time))

        if not end_values:
            return None
        return max(end_values)

    def _summary_highlights(self, max_items=5):
        highlights = []
        seen = set()

        for segment in self._sorted_segments():
            text = self._to_sentence(segment.get('text', ''))
            if len(text) < 24:
                continue

            normalized = re.sub(r'\W+', ' ', text.lower()).strip()
            if normalized in seen:
                continue

            seen.add(normalized)
            highlights.append(text)
            if len(highlights) >= max_items:
                break

        return highlights

    @staticmethod
    def _summary_tokens(text):
        return re.findall(r"[a-zA-Z0-9']+", str(text or '').lower())

    def _summary_overview(self, max_sentences=3):
        """Build a short extractive summary paragraph from transcript segments."""
        candidates = []
        for segment in self._sorted_segments():
            sentence = self._to_sentence(segment.get('text', ''))
            if len(sentence) < 20:
                continue
            candidates.append(sentence)

        if not candidates:
            return 'No spoken segments were captured for a narrative summary.'

        stopwords = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'but', 'by', 'for', 'from',
            'has', 'have', 'he', 'her', 'his', 'i', 'in', 'is', 'it', 'its', 'of',
            'on', 'or', 'our', 'she', 'that', 'the', 'their', 'them', 'they',
            'this', 'to', 'was', 'we', 'were', 'with', 'you', 'your',
        }

        token_frequency = {}
        sentence_tokens = []
        for sentence in candidates:
            tokens = [token for token in self._summary_tokens(sentence) if token not in stopwords]
            sentence_tokens.append(tokens)
            for token in tokens:
                token_frequency[token] = token_frequency.get(token, 0) + 1

        scored = []
        for index, tokens in enumerate(sentence_tokens):
            if not tokens:
                score = 0.0
            else:
                score = sum(token_frequency[token] for token in tokens) / float(len(tokens))
            scored.append((score, index, candidates[index]))

        top = sorted(scored, key=lambda item: item[0], reverse=True)[:max_sentences]
        selected_by_order = sorted(top, key=lambda item: item[1])
        selected_sentences = [item[2] for item in selected_by_order]

        if not selected_sentences:
            selected_sentences = candidates[:max_sentences]

        return ' '.join(selected_sentences)

    def build_summary_markdown(self):
        """Build a plain fallback summary when AI output is unavailable."""
        overview = self._summary_overview(max_sentences=4)
        return f"{overview}\n"

    def save_summary(self, summary_text=None):
        """Save a summary of the meeting as markdown."""
        content = str(summary_text).strip() if summary_text is not None else ''
        if not content:
            content = self.build_summary_markdown()

        with open(self.summary_file, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Saved summary: {self.summary_file}")

    def get_transcript_path(self):
        """Get path to transcript file"""
        return str(self.transcript_file)

    def get_session_path(self):
        """Get path to session directory"""
        return str(self.session_dir)

    def get_stats(self):
        """Get transcript statistics"""
        total_text = ' '.join([s['text'] for s in self.segments])
        words = total_text.split()

        return {
            'segment_count': len(self.segments),
            'word_count': len(words),
            'character_count': len(total_text),
            'session_dir': str(self.session_dir)
        }
