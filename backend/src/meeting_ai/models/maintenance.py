from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class ScriptDescriptorResponse(BaseModel):
    name: str
    input_mode: Optional[str] = None


class ScriptRunRequest(BaseModel):
    session_dir: Optional[str] = None
    input_file: Optional[str] = None


class RunAllScriptsRequest(BaseModel):
    session_dir: Optional[str] = None
    input_file: Optional[str] = None
    skip_missing_inputs: bool = True


class CommandExecutionResponse(BaseModel):
    command: List[str]
    returncode: Optional[int] = None
    stdout: str = ''
    stderr: str = ''
    success: bool
    script_name: Optional[str] = None
    input_mode: Optional[str] = None
    skipped: bool = False
    reason: Optional[str] = None
    runner: Optional[str] = None


class ScriptCollectionResponse(BaseModel):
    scripts: List[ScriptDescriptorResponse]


class RunAllScriptsResponse(BaseModel):
    results: List[CommandExecutionResponse]

