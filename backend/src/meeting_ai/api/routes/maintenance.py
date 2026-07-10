from __future__ import annotations

import mimetypes

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from meeting_ai.api.dependencies import get_maintenance_controller
from meeting_ai.controllers import MaintenanceController
from meeting_ai.models import (
    CommandExecutionResponse,
    RunAllScriptsRequest,
    RunAllScriptsResponse,
    ScriptCollectionResponse,
    ScriptDescriptorResponse,
    ScriptRunRequest,
    TranscriptSessionEntriesResponse,
    TranscriptSessionEntryResponse,
    TranscriptSessionResponse,
    TranscriptSessionsCollectionResponse,
)

router = APIRouter(tags=['maintenance'])


@router.get('/scripts', response_model=ScriptCollectionResponse)
def list_scripts(controller: MaintenanceController = Depends(get_maintenance_controller)):
    scripts = []
    for script in controller.list_available_scripts():
        scripts.append(
            ScriptDescriptorResponse(
                name=script.name,
                input_mode=controller.detect_script_input_mode(script),
            )
        )
    return ScriptCollectionResponse(scripts=scripts)


@router.post('/scripts/{script_name}/run', response_model=CommandExecutionResponse)
def run_script(
    script_name: str,
    payload: ScriptRunRequest,
    controller: MaintenanceController = Depends(get_maintenance_controller),
):
    try:
        return controller.run_script(
            script_name,
            session_dir=payload.session_dir,
            input_file=payload.input_file,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post('/scripts/run-all', response_model=RunAllScriptsResponse)
def run_all_scripts(
    payload: RunAllScriptsRequest,
    controller: MaintenanceController = Depends(get_maintenance_controller),
):
    results = controller.run_all_scripts(
        session_dir=payload.session_dir,
        input_file=payload.input_file,
        skip_missing_inputs=payload.skip_missing_inputs,
    )
    return RunAllScriptsResponse(results=results)


@router.post('/tests/run', response_model=CommandExecutionResponse)
def run_tests(controller: MaintenanceController = Depends(get_maintenance_controller)):
    return controller.run_all_tests()


@router.get('/transcripts/sessions', response_model=TranscriptSessionsCollectionResponse)
def list_transcript_sessions(controller: MaintenanceController = Depends(get_maintenance_controller)):
    sessions = [
        TranscriptSessionResponse(name=session.name, path=str(session))
        for session in controller.list_transcript_sessions()
    ]
    return TranscriptSessionsCollectionResponse(sessions=sessions)


@router.get('/transcripts/sessions/{session_name}/files', response_model=TranscriptSessionEntriesResponse)
def list_transcript_session_files(
    session_name: str,
    prefix: str = '',
    controller: MaintenanceController = Depends(get_maintenance_controller),
):
    try:
        session_dir = controller.resolve_transcript_session(session_name)
        entries = [
            TranscriptSessionEntryResponse(**entry)
            for entry in controller.list_transcript_session_entries(session_name, prefix=prefix)
        ]
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return TranscriptSessionEntriesResponse(
        session_name=session_dir.name,
        session_path=str(session_dir),
        current_prefix=prefix or '',
        entries=entries,
    )


@router.get('/transcripts/sessions/{session_name}/file')
def get_transcript_session_file(
    session_name: str,
    path: str,
    download: bool = False,
    controller: MaintenanceController = Depends(get_maintenance_controller),
):
    try:
        file_path = controller.resolve_transcript_session_file(session_name, path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    media_type = mimetypes.guess_type(str(file_path))[0] or 'application/octet-stream'
    response = FileResponse(path=file_path, media_type=media_type, filename=file_path.name)
    disposition = 'attachment' if download else 'inline'
    response.headers['Content-Disposition'] = f'{disposition}; filename="{file_path.name}"'
    return response


