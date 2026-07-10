from __future__ import annotations

import queue
import threading
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Deque, Dict, List, Optional


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


@dataclass
class RecordingSession:
    session_id: str
    session_name: Optional[str]
    session_path: Optional[str]
    status: str = 'starting'
    created_at: str = field(default_factory=_utc_now_iso)
    updated_at: str = field(default_factory=_utc_now_iso)
    last_error: Optional[str] = None
    event_count: int = 0
    event_history: Deque[dict] = field(default_factory=lambda: deque(maxlen=500))
    subscribers: set = field(default_factory=set, repr=False)

    def to_dict(self):
        return {
            'session_id': self.session_id,
            'session_name': self.session_name,
            'session_path': self.session_path,
            'status': self.status,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'last_error': self.last_error,
            'event_count': self.event_count,
        }


class RecordingSessionRegistry:
    """Thread-safe in-memory registry of recording sessions and live event subscribers."""

    def __init__(self, max_events=500):
        self._lock = threading.RLock()
        self._sessions: Dict[str, RecordingSession] = {}
        self._max_events = int(max_events) if max_events and max_events > 0 else 500
        self._active_session_id: Optional[str] = None

    def create_session(self, session_id=None, session_name=None, session_path=None, status='starting'):
        session_id = session_id or uuid.uuid4().hex
        with self._lock:
            session = RecordingSession(
                session_id=session_id,
                session_name=session_name,
                session_path=session_path,
                status=status,
            )
            session.event_history = deque(maxlen=self._max_events)
            self._sessions[session_id] = session
            self._active_session_id = session_id
            return session.to_dict()

    def update_session(self, session_id, **updates):
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            for key, value in updates.items():
                if hasattr(session, key) and value is not None:
                    setattr(session, key, value)
            session.updated_at = _utc_now_iso()
            return session.to_dict()

    def publish_event(self, session_id, event_type, data=None):
        payload = {
            'event': event_type,
            'session_id': session_id,
            'timestamp': _utc_now_iso(),
            'data': data or {},
        }
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                session = RecordingSession(
                    session_id=session_id,
                    session_name=None,
                    session_path=None,
                    status='unknown',
                )
                session.event_history = deque(maxlen=self._max_events)
                self._sessions[session_id] = session

            session.event_count += 1
            session.updated_at = payload['timestamp']
            session.event_history.append(payload)
            for subscriber in list(session.subscribers):
                try:
                    subscriber.put_nowait(payload)
                except Exception:
                    # Slow or dead subscribers should not block publishing.
                    try:
                        session.subscribers.discard(subscriber)
                    except Exception:
                        pass
        return payload

    def subscribe(self, session_id, replay_history=True):
        subscriber = queue.Queue()
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError(f'Session not found: {session_id}')
            session.subscribers.add(subscriber)
            if replay_history:
                for event in list(session.event_history):
                    subscriber.put_nowait(event)
        return subscriber

    def unsubscribe(self, session_id, subscriber):
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return
            session.subscribers.discard(subscriber)

    def close_session(self, session_id, status='stopped', last_error=None):
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            session.status = status
            session.last_error = last_error
            session.updated_at = _utc_now_iso()
            return session.to_dict()

    def get_session(self, session_id=None):
        with self._lock:
            session_id = session_id or self._active_session_id
            if session_id is None:
                return None
            session = self._sessions.get(session_id)
            return session.to_dict() if session else None

    def list_sessions(self):
        with self._lock:
            return [
                session.to_dict()
                for session in sorted(
                    self._sessions.values(),
                    key=lambda item: item.updated_at,
                    reverse=True,
                )
            ]

    def get_active_session_id(self):
        with self._lock:
            return self._active_session_id

