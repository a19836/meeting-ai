#!/usr/bin/env python3
"""Process pending audio chunk files for an existing session."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from meeting_ai.shared.transcript.writer import Writer
from meeting_ai.shared.whisper.file_transcriber import SequentialFileTranscriber
from meeting_ai.shared.log.logger import logger


def process_session(session_dir, model='base.en', language='en'):
    session_path = Path(session_dir)
    if not session_path.exists():
        raise FileNotFoundError(f"Session directory not found: {session_path}")

    writer = Writer(session_dir=session_path, resume=True)
    transcriber = SequentialFileTranscriber(
        audio_chunk_dir=session_path / 'audio_chunks',
        writer=writer,
        model=model,
        language=language,
        delete_after_success=True,
    )

    processed_count = 0
    while transcriber.has_pending_work():
        if transcriber.process_next_chunk():
            processed_count += 1

    writer.save_json()
    stats = writer.get_stats()
    logger.info(f"Processed {processed_count} pending chunk files")
    logger.info(f"Transcript path: {writer.get_transcript_path()}")
    logger.info(f"Segments: {stats['segment_count']}, Words: {stats['word_count']}")


def main():
    parser = argparse.ArgumentParser(description='Process pending Meeting AI audio chunk files')
    parser.add_argument('--session-dir', required=True, help='Path to an existing session directory')
    parser.add_argument('--model', default='base.en', help='Whisper model name')
    parser.add_argument('--language', default='en', help='Language code')
    args = parser.parse_args()

    process_session(args.session_dir, model=args.model, language=args.language)


if __name__ == '__main__':
    main()

