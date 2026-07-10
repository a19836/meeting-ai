#!/usr/bin/env python3
"""Transcribe a standalone audio file into a Meeting AI session folder."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from meeting_ai.config import Config
from meeting_ai.services.summary_service import generate_meeting_summary
from meeting_ai.shared.transcript.writer import Writer
from meeting_ai.shared.log.logger import logger
from meeting_ai.shared.whisper.engine import Engine


def _normalize_language(language):
    normalized = str(language or '').strip().lower()
    if normalized in ('', 'auto', 'detect'):
        return None
    return normalized


def _default_session_name(input_path: Path) -> str:
    stem = input_path.stem.replace(' ', '_') or 'audio'
    return f"file_{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def _is_video_file(input_path: Path) -> bool:
    return input_path.suffix.lower() in {'.mp4', '.avi', '.mkv', '.mov', '.flv', '.wmv'}


def _extract_audio_from_video(video_path: Path) -> Path:
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    temp_file.close()
    temp_audio_path = Path(temp_file.name)

    try:
        subprocess.run(
            [
                'ffmpeg',
                '-i', str(video_path),
                '-vn',
                '-acodec', 'pcm_s16le',
                '-ar', '16000',
                '-ac', '1',
                '-y',
                str(temp_audio_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )

        if not temp_audio_path.exists():
            raise RuntimeError('Audio extraction failed: no output file was created')

        return temp_audio_path
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or '').strip()
        raise RuntimeError(f'FFmpeg failed while extracting audio from {video_path}: {stderr}') from exc
    except FileNotFoundError as exc:
        raise RuntimeError(
            'FFmpeg is not installed or not available on PATH. '
            'Install it with your package manager (for example: sudo apt install ffmpeg).'
        ) from exc


def transcribe_audio_file(
    input_path,
    output_dir='../transcripts',
    session_name=None,
    model='base.en',
    language='auto',
    device='cpu',
    compute_type='int8',
    source_label='file_input',
):
    """Transcribe one audio file and write transcript.md + transcript.json + summary.md."""
    audio_path = Path(input_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    if session_name is None:
        session_name = _default_session_name(audio_path)

    writer = Writer(output_dir=output_dir, session_name=session_name)
    writer.set_audio_devices(microphone='n/a (file input)', system_audio='n/a (file input)')

    normalized_language = _normalize_language(language)
    writer.set_language('auto' if normalized_language is None else normalized_language)

    engine = Engine(
        model=model,
        device=device,
        compute_type=compute_type,
        language=language,
    )

    transcription_input_path = audio_path
    extracted_audio_path = None

    try:
        if _is_video_file(audio_path):
            logger.info(f"Video file detected, extracting audio first: {audio_path}")
            extracted_audio_path = _extract_audio_from_video(audio_path)
            transcription_input_path = extracted_audio_path

        result = engine.transcribe_file(transcription_input_path, language=normalized_language)
        if not result:
            logger.warning(f"No speech/transcription generated for file: {audio_path}")
            writer.save_json()
            summary_text = generate_meeting_summary(writer.segments, language_label=writer.transcript_language)
            writer.save_summary(summary_text)
            return writer.get_session_path()

        detected_language = str(result.get('detected_language') or '').strip().lower()
        if detected_language:
            writer.set_language(detected_language)

        segments = result.get('segments') or []
        writer.add_segments(segments, time_offset=0.0, source=str(source_label or 'file_input'))
        writer.save_json()
        summary_text = generate_meeting_summary(writer.segments, language_label=writer.transcript_language)
        writer.save_summary(summary_text)

        stats = writer.get_stats()
        logger.info(f"Transcribed file: {audio_path}")
        logger.info(f"Transcript saved to: {writer.get_session_path()}")
        logger.info(f"Segments: {stats['segment_count']}, Words: {stats['word_count']}")

        return writer.get_session_path()
    finally:
        if extracted_audio_path and extracted_audio_path.exists():
            try:
                extracted_audio_path.unlink()
            except OSError:
                logger.warning(f"Could not remove temporary audio file: {extracted_audio_path}")


def main():
    parser = argparse.ArgumentParser(description='Transcribe a standalone audio or video file with Meeting AI')
    parser.add_argument('--input', required=True, help='Path to audio or video file (wav/mp3/m4a/mp4/mkv/...)')
    parser.add_argument('--output-dir', default='../transcripts', help='Directory where transcript session will be created')
    parser.add_argument('--session-name', default=None, help='Optional session folder name (default: auto-generated)')
    parser.add_argument('--model', default=Config.get('whisper.model', 'base.en'), help='Whisper model name')
    parser.add_argument('--language', default=Config.get('whisper.language', 'auto'), help='Language code or auto')
    parser.add_argument('--device', default=Config.get('whisper.device', 'cpu'), help='Whisper device: cpu or cuda')
    parser.add_argument('--compute-type', default=Config.get('whisper.compute_type', 'int8'), help='Whisper compute type')
    parser.add_argument('--source-label', default='file_input', help='Source tag stored in transcript output')
    args = parser.parse_args()

    transcribe_audio_file(
        input_path=args.input,
        output_dir=args.output_dir,
        session_name=args.session_name,
        model=args.model,
        language=args.language,
        device=args.device,
        compute_type=args.compute_type,
        source_label=args.source_label,
    )


if __name__ == '__main__':
    main()

