from __future__ import annotations

from typing import List

from pydantic import BaseModel


class AudioDeviceModel(BaseModel):
    index: int
    name: str
    max_input_channels: int
    max_output_channels: int
    default_samplerate: float
    is_default_input: bool
    is_default_output: bool


class PulseSourceModel(BaseModel):
    index: str
    name: str
    driver: str = ''
    sample_spec: str = ''
    state: str = ''
    is_monitor: bool = False


class AudioDevicesResponse(BaseModel):
    devices: List[AudioDeviceModel]
    pulse_sources: List[PulseSourceModel]

