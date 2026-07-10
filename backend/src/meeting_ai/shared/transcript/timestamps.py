from datetime import datetime, timedelta

class TimestampManager:
    """Manage timestamps for transcription"""

    def __init__(self):
        self.start_time = None
        self.last_timestamp = 0

    def start(self):
        """Start timing"""
        self.start_time = datetime.now()
        self.last_timestamp = 0

    def get_elapsed(self):
        """Get elapsed time in seconds"""
        if self.start_time is None:
            return 0

        elapsed = datetime.now() - self.start_time
        return elapsed.total_seconds()

    def get_formatted_elapsed(self):
        """Get formatted elapsed time (HH:MM:SS)"""
        elapsed = self.get_elapsed()
        return self._format_seconds(elapsed)

    @staticmethod
    def _format_seconds(seconds):
        """Format seconds to HH:MM:SS"""
        if seconds is None or seconds < 0:
            return "00:00:00"

        hours = int(seconds) // 3600
        minutes = (int(seconds) % 3600) // 60
        secs = int(seconds) % 60

        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def get_segment_timestamp(self, start_seconds=None, end_seconds=None):
        """Get timestamp info for a segment"""
        if start_seconds is None:
            start_seconds = self.last_timestamp

        if end_seconds is None:
            end_seconds = self.get_elapsed()

        self.last_timestamp = end_seconds

        return {
            'start': start_seconds,
            'end': end_seconds,
            'start_formatted': self._format_seconds(start_seconds),
            'end_formatted': self._format_seconds(end_seconds),
            'duration': end_seconds - start_seconds
        }

    def reset(self):
        """Reset timestamps"""
        self.start_time = None
        self.last_timestamp = 0
