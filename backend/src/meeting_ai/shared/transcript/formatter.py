import re
from datetime import datetime

class Formatter:
    """Format transcription output"""

    @staticmethod
    def format_timestamp(seconds):
        """Format seconds to HH:MM:SS"""
        if seconds is None:
            return "00:00:00"

        hours = int(seconds) // 3600
        minutes = (int(seconds) % 3600) // 60
        secs = int(seconds) % 60

        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    @staticmethod
    def clean_text(text):
        """Clean and normalize text"""
        if not text:
            return ""

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Fix common OCR errors
        text = text.replace(' .', '.')
        text = text.replace(' ,', ',')
        text = text.replace(' !', '!')
        text = text.replace(' ?', '?')

        return text

    @staticmethod
    def capitalize_sentences(text):
        """Capitalize first letter of sentences"""
        if not text:
            return ""

        # Split on sentence boundaries
        sentences = re.split(r'([.!?])\s+', text)
        result = []

        for i, part in enumerate(sentences):
            if i % 2 == 0:  # Sentence text
                if part:
                    part = part[0].upper() + part[1:] if len(part) > 1 else part.upper()
                    result.append(part)
            else:  # Punctuation
                result.append(part + ' ')

        return ''.join(result).strip()

    @staticmethod
    def format_segment_with_timestamp(text, start_time=None, end_time=None):
        """Format a segment with timestamp"""
        formatted_text = Formatter.clean_text(text)

        if start_time is not None:
            time_str = Formatter.format_timestamp(start_time)
            return f"[{time_str}] {formatted_text}"

        return formatted_text

    @staticmethod
    def format_for_markdown(segments):
        """Format segments as markdown"""
        md_text = "# Meeting Transcript\n\n"

        for segment in segments:
            text = segment.get('text', '')
            start = segment.get('start_time')

            formatted = Formatter.format_segment_with_timestamp(text, start)
            md_text += f"{formatted}\n\n"

        return md_text

    @staticmethod
    def format_for_json(segments):
        """Prepare segments for JSON serialization"""
        json_segments = []

        for segment in segments:
            json_segments.append({
                'text': Formatter.clean_text(segment.get('text', '')),
                'start_time': segment.get('start_time'),
                'end_time': segment.get('end_time'),
                'timestamp': segment.get('timestamp'),
                'confidence': segment.get('confidence')
            })

        return json_segments
