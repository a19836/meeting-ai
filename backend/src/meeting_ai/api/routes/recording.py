from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse

from meeting_ai.api.dependencies import get_recording_controller
from meeting_ai.controllers import MeetingController
from meeting_ai.models import (
    AudioDevicesResponse,
    LanguageUpdateRequest,
    RecordingCurrentSessionResponse,
    RecordingEventModel,
    RecordingSessionModel,
    RecordingSessionsResponse,
    RecordingStartRequest,
    RecordingStatusResponse,
    RecordingStopRequest,
)

router = APIRouter(tags=['recording'])


@router.get('/recording/status', response_model=RecordingStatusResponse)
def get_recording_status(controller: MeetingController = Depends(get_recording_controller)):
    return controller.get_runtime_status()


@router.post('/recording/start', response_model=RecordingStatusResponse)
def start_recording(
    payload: RecordingStartRequest,
    controller: MeetingController = Depends(get_recording_controller),
):
    try:
        return controller.start_recording_async(
            session_name=payload.session_name,
            model=payload.model,
            language=payload.language,
            use_system_audio=payload.use_system_audio,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get('/recording/events')
async def stream_recording_events(
    session_id: Optional[str] = None,
    replay_history: bool = True,
    controller: MeetingController = Depends(get_recording_controller),
):
    active_session_id = session_id or controller.get_current_session_id()
    if not active_session_id:
        raise HTTPException(status_code=404, detail='No active recording session available')

    session = controller.get_session(active_session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f'Session not found: {active_session_id}')

    if not replay_history and session.get('status') in {'stopped', 'failed'}:
        return Response(status_code=204)

    try:
        subscriber = controller.subscribe_to_events(active_session_id, replay_history=replay_history)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    async def event_stream():
        try:
            idle_ticks = 0  # Number of 1-second timeouts with no event
            while True:
                try:
                    event = await asyncio.to_thread(subscriber.get, True, 1.0)
                    idle_ticks = 0
                except Exception:
                    idle_ticks += 1
                    # Send an SSE comment every 15 s of silence to keep the
                    # connection alive through proxies and firewalls.
                    if idle_ticks % 15 == 0:
                        yield ': keepalive\n\n'
                    continue

                payload = RecordingEventModel(**event).model_dump()
                yield f"event: {payload['event']}\n"
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

                if payload['event'] in {'session.stopped', 'session.failed'}:
                    # Small pause so the terminal event is fully flushed to the
                    # client before the HTTP connection closes.
                    await asyncio.sleep(0.3)
                    break
        finally:
            controller.unsubscribe_from_events(active_session_id, subscriber)

    return StreamingResponse(
        event_stream(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',  # tells nginx to disable proxy buffering
        },
    )


@router.post('/recording/stop', response_model=RecordingStatusResponse)
def stop_recording(
    payload: RecordingStopRequest,
    controller: MeetingController = Depends(get_recording_controller),
):
    return controller.request_stop(
        wait_for_transcription=payload.wait_for_transcription,
        join=True,
        timeout=payload.join_timeout,
    )


@router.post('/recording/language', response_model=RecordingStatusResponse)
def update_recording_language(
    payload: LanguageUpdateRequest,
    controller: MeetingController = Depends(get_recording_controller),
):
    try:
        controller.set_language_mode(payload.language)
        return controller.get_runtime_status()
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get('/system/audio-devices', response_model=AudioDevicesResponse)
def get_audio_devices(controller: MeetingController = Depends(get_recording_controller)):
    return controller.list_audio_devices()


@router.get('/recording/sessions', response_model=RecordingSessionsResponse)
def list_recording_sessions(controller: MeetingController = Depends(get_recording_controller)):
    sessions = [RecordingSessionModel(**session) for session in controller.list_sessions()]
    return RecordingSessionsResponse(sessions=sessions)


@router.get('/recording/sessions/current', response_model=RecordingCurrentSessionResponse)
def get_current_recording_session(controller: MeetingController = Depends(get_recording_controller)):
    session = controller.get_current_session()
    return RecordingCurrentSessionResponse(session=RecordingSessionModel(**session) if session else None)


