from __future__ import annotations

from meeting_ai.config import Config
from meeting_ai.controllers import MaintenanceController, MeetingController


_recording_controller = MeetingController(
    model=Config.get('whisper.model', 'base.en'),
    language=Config.get('whisper.language', 'en'),
    use_system_audio=True,
)
_maintenance_controller = MaintenanceController()


def get_recording_controller():
    return _recording_controller


def get_maintenance_controller():
    return _maintenance_controller

