from __future__ import annotations

from typing import Any, Dict

from pydantic import BaseModel, Field


class RecordingEventModel(BaseModel):
    event: str
    session_id: str
    timestamp: str
    data: Dict[str, Any] = Field(default_factory=dict)

