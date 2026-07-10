from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class RecordingStartRequest(BaseModel):
    session_name: Optional[str] = None
    model: Optional[str] = None
    language: Optional[str] = None
    use_system_audio: bool = True


class RecordingStopRequest(BaseModel):
    wait_for_transcription: bool = True
    join_timeout: Optional[float] = None


class LanguageUpdateRequest(BaseModel):
    language: str


class TranscriberStatusModel(BaseModel):
    pending_count: Optional[int] = None
    processing_count: Optional[int] = None
    failed_count: Optional[int] = None
    processing_file: Optional[str] = None
    total_unfinished: Optional[int] = None
    error: Optional[str] = None


class RecordingStatusResponse(BaseModel):
    is_running: bool
    thread_alive: bool
    shutdown_requested: bool
    session_id: Optional[str] = None
    model: str
    language_mode: str
    use_system_audio: bool
    session_name: Optional[str] = None
    transcript_path: Optional[str] = None
    elapsed_seconds: float = 0.0
    transcriber_status: Optional[TranscriberStatusModel] = None
    last_error: Optional[str] = None

