from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class TranscriptSessionResponse(BaseModel):
    name: str
    path: str


class TranscriptSessionsCollectionResponse(BaseModel):
    sessions: List[TranscriptSessionResponse]


class TranscriptSessionEntryResponse(BaseModel):
    name: str
    relative_path: str
    is_dir: bool
    size: Optional[int] = None
    modified_at: str


class TranscriptSessionEntriesResponse(BaseModel):
    session_name: str
    session_path: str
    current_prefix: str = ''
    entries: List[TranscriptSessionEntryResponse]


class RecordingSessionModel(BaseModel):
    session_id: str
    session_name: Optional[str] = None
    session_path: Optional[str] = None
    status: str
    created_at: str
    updated_at: str
    last_error: Optional[str] = None
    event_count: int = 0


class RecordingSessionsResponse(BaseModel):
    sessions: List[RecordingSessionModel]


class RecordingCurrentSessionResponse(BaseModel):
    session: Optional[RecordingSessionModel] = None

