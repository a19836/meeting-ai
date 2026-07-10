"""User interface module."""

from . import main as main
from .main import MeetingRecorder

cli = main

__all__ = ['MeetingRecorder', 'main', 'cli']

