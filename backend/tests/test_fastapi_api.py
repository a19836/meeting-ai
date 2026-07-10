#!/usr/bin/env python3
"""Regression tests for the FastAPI web mode."""

import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from meeting_ai.api.dependencies import get_maintenance_controller, get_recording_controller
from meeting_ai.api.main import app
from meeting_ai.services.recording_session_registry import RecordingSessionRegistry


class FakeRecordingController:
    def __init__(self):
        self.registry = RecordingSessionRegistry(max_events=50)
        self.current_session_id = None
        self.status = {
            'is_running': False,
            'thread_alive': False,
            'shutdown_requested': False,
            'session_id': None,
            'model': 'base.en',
            'language_mode': 'en',
            'use_system_audio': True,
            'session_name': None,
            'transcript_path': None,
            'elapsed_seconds': 0.0,
            'transcriber_status': None,
            'last_error': None,
        }
        self.start_calls = []
        self.stop_calls = []
        self.language_calls = []

    def get_runtime_status(self):
        return dict(self.status)

    def get_current_session_id(self):
        return self.current_session_id

    def get_current_session(self):
        return self.registry.get_session(self.current_session_id)

    def get_session(self, session_id=None):
        return self.registry.get_session(session_id)

    def list_sessions(self):
        return self.registry.list_sessions()

    def subscribe_to_events(self, session_id=None, replay_history=True):
        return self.registry.subscribe(session_id or self.current_session_id, replay_history=replay_history)

    def unsubscribe_from_events(self, session_id, subscriber):
        self.registry.unsubscribe(session_id, subscriber)

    def start_recording_async(self, session_name=None, model=None, language=None, use_system_audio=None):
        session = self.registry.create_session(
            session_name=session_name,
            session_path=f'/tmp/{session_name or "web_session"}',
            status='recording',
        )
        self.current_session_id = session['session_id']
        self.start_calls.append(
            {
                'session_name': session_name,
                'model': model,
                'language': language,
                'use_system_audio': use_system_audio,
            }
        )
        self.status.update(
            {
                'is_running': True,
                'thread_alive': True,
                'session_id': self.current_session_id,
                'session_name': session_name,
                'model': model or self.status['model'],
                'language_mode': language or self.status['language_mode'],
                'use_system_audio': use_system_audio,
            }
        )
        self.registry.publish_event(
            self.current_session_id,
            'session.started',
            data={
                'session_name': session_name,
                'model': model or self.status['model'],
                'language_mode': language or self.status['language_mode'],
            },
        )
        self.registry.publish_event(
            self.current_session_id,
            'transcript.segment',
            data={'segment': {'text': 'hello world', 'source': 'microphone'}},
        )
        return self.get_runtime_status()

    def request_stop(self, wait_for_transcription=True, join=True, timeout=None):
        self.stop_calls.append(
            {
                'wait_for_transcription': wait_for_transcription,
                'join': join,
                'timeout': timeout,
            }
        )
        self.status.update({'is_running': False, 'thread_alive': False})
        self.registry.publish_event(
            self.current_session_id,
            'session.stopped',
            data={'wait_for_transcription': wait_for_transcription},
        )
        self.registry.close_session(self.current_session_id, status='stopped')
        return self.get_runtime_status()

    def set_language_mode(self, language):
        self.language_calls.append(language)
        self.status['language_mode'] = language

    def list_audio_devices(self):
        return {
            'devices': [
                {
                    'index': 0,
                    'name': 'Fake Mic',
                    'max_input_channels': 1,
                    'max_output_channels': 0,
                    'default_samplerate': 16000.0,
                    'is_default_input': True,
                    'is_default_output': False,
                }
            ],
            'pulse_sources': [
                {
                    'index': '1',
                    'name': 'alsa_output.monitor',
                    'driver': 'PipeWire',
                    'sample_spec': 's16le 2ch 44100Hz',
                    'state': 'RUNNING',
                    'is_monitor': True,
                }
            ],
        }


class FakeMaintenanceController:
    def __init__(self):
        self.transcripts_root = Path(tempfile.mkdtemp(prefix='meeting-ai-transcripts-'))
        self.session_a = self.transcripts_root / 'session_a'
        self.session_b = self.transcripts_root / 'session_b'
        self.session_a.mkdir(parents=True, exist_ok=True)
        self.session_b.mkdir(parents=True, exist_ok=True)
        (self.session_a / 'transcript.md').write_text('# Session A\n', encoding='utf-8')
        (self.session_a / 'transcript.json').write_text('{"session":"a"}\n', encoding='utf-8')
        notes_dir = self.session_a / 'notes'
        notes_dir.mkdir(parents=True, exist_ok=True)
        (notes_dir / 'summary.txt').write_text('summary', encoding='utf-8')

    def list_available_scripts(self):
        class _Script:
            def __init__(self, name):
                self.name = name

        return [_Script('diagnose.py'), _Script('transcribe_file.py')]

    def detect_script_input_mode(self, script_path):
        return 'audio_input_flag' if getattr(script_path, 'name', '') == 'transcribe_file.py' else None

    def run_script(self, script_name, session_dir=None, input_file=None):
        return {
            'command': ['python3', script_name],
            'returncode': 0,
            'stdout': 'ok',
            'stderr': '',
            'success': True,
            'script_name': script_name,
            'input_mode': 'audio_input_flag' if script_name == 'transcribe_file.py' else None,
            'skipped': False,
            'reason': None,
            'runner': None,
        }

    def run_all_scripts(self, session_dir=None, input_file=None, skip_missing_inputs=True):
        return [
            {
                'command': ['python3', 'diagnose.py'],
                'returncode': 0,
                'stdout': 'diagnose ok',
                'stderr': '',
                'success': True,
                'script_name': 'diagnose.py',
                'input_mode': None,
                'skipped': False,
                'reason': None,
                'runner': None,
            }
        ]

    def run_all_tests(self):
        return {
            'command': ['python3', '-m', 'pytest', 'tests'],
            'returncode': 0,
            'stdout': 'tests ok',
            'stderr': '',
            'success': True,
            'script_name': None,
            'input_mode': None,
            'skipped': False,
            'reason': None,
            'runner': 'pytest',
        }

    def list_transcript_sessions(self):
        return [self.session_a, self.session_b]

    def resolve_transcript_session(self, session_name):
        session_dir = self.transcripts_root / session_name
        if not session_dir.exists() or not session_dir.is_dir():
            raise FileNotFoundError(f'Transcript session not found: {session_name}')
        return session_dir

    def list_transcript_session_entries(self, session_name, prefix=''):
        session_dir = self.resolve_transcript_session(session_name)
        browse_dir = (session_dir / prefix) if prefix else session_dir
        browse_dir = browse_dir.resolve()
        browse_dir.relative_to(session_dir.resolve())
        if not browse_dir.exists() or not browse_dir.is_dir():
            raise FileNotFoundError(f'Transcript folder not found: {prefix or session_name}')

        entries = []
        for path in sorted(browse_dir.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
            entries.append(
                {
                    'name': path.name,
                    'relative_path': path.relative_to(session_dir).as_posix(),
                    'is_dir': path.is_dir(),
                    'size': None if path.is_dir() else path.stat().st_size,
                    'modified_at': datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                }
            )
        return entries

    def resolve_transcript_session_file(self, session_name, relative_path):
        session_dir = self.resolve_transcript_session(session_name)
        file_path = (session_dir / relative_path).resolve()
        file_path.relative_to(session_dir.resolve())
        if not file_path.exists() or not file_path.is_file():
            raise FileNotFoundError(f'Transcript file not found: {relative_path}')
        return file_path

    def cleanup(self):
        shutil.rmtree(self.transcripts_root, ignore_errors=True)


client = TestClient(app)


def setup_module(module):
    module.fake_recording = FakeRecordingController()
    module.fake_maintenance = FakeMaintenanceController()
    app.dependency_overrides[get_recording_controller] = lambda: module.fake_recording
    app.dependency_overrides[get_maintenance_controller] = lambda: module.fake_maintenance


def teardown_module(module):
    if hasattr(module, 'fake_maintenance'):
        module.fake_maintenance.cleanup()
    app.dependency_overrides.clear()


def test_recording_start_status_stop_flow():
    response = client.post(
        '/api/v1/recording/start',
        json={
            'session_name': 'web_session',
            'model': 'small.en',
            'language': 'auto',
            'use_system_audio': True,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload['is_running'] is True
    assert payload['session_id'] is not None
    assert payload['session_name'] == 'web_session'
    assert payload['language_mode'] == 'auto'

    status_response = client.get('/api/v1/recording/status')
    assert status_response.status_code == 200
    assert status_response.json()['thread_alive'] is True

    stop_response = client.post(
        '/api/v1/recording/stop',
        json={'wait_for_transcription': False, 'join_timeout': 0.5},
    )
    assert stop_response.status_code == 200
    assert stop_response.json()['is_running'] is False


def test_recording_session_registry_and_event_stream():
    start_response = client.post(
        '/api/v1/recording/start',
        json={
            'session_name': 'stream_session',
            'model': 'base.en',
            'language': 'en',
            'use_system_audio': True,
        },
    )
    assert start_response.status_code == 200
    session_id = start_response.json()['session_id']

    stop_response = client.post(
        '/api/v1/recording/stop',
        json={'wait_for_transcription': False, 'join_timeout': 0.5},
    )
    assert stop_response.status_code == 200

    sessions_response = client.get('/api/v1/recording/sessions')
    assert sessions_response.status_code == 200
    sessions = sessions_response.json()['sessions']
    assert any(session['session_id'] == session_id for session in sessions)

    current_session_response = client.get('/api/v1/recording/sessions/current')
    assert current_session_response.status_code == 200
    current_session = current_session_response.json()['session']
    assert current_session['session_id'] == session_id
    assert current_session['status'] == 'stopped'

    live_only_response = client.get(f'/api/v1/recording/events?session_id={session_id}&replay_history=false')
    assert live_only_response.status_code == 204

    with client.stream('GET', f'/api/v1/recording/events?session_id={session_id}') as stream:
        body = ''.join(chunk for chunk in stream.iter_text())

    assert 'session.started' in body
    assert 'transcript.segment' in body
    assert 'session.stopped' in body


def test_language_and_audio_devices_endpoints():
    response = client.post('/api/v1/recording/language', json={'language': 'pt'})
    assert response.status_code == 200
    assert response.json()['language_mode'] == 'pt'

    devices_response = client.get('/api/v1/system/audio-devices')
    assert devices_response.status_code == 200
    payload = devices_response.json()
    assert payload['devices'][0]['name'] == 'Fake Mic'
    assert payload['pulse_sources'][0]['is_monitor'] is True


def test_maintenance_endpoints():
    scripts_response = client.get('/api/v1/scripts')
    assert scripts_response.status_code == 200
    scripts = scripts_response.json()['scripts']
    assert {script['name'] for script in scripts} == {'diagnose.py', 'transcribe_file.py'}

    run_response = client.post(
        '/api/v1/scripts/transcribe_file.py/run',
        json={'input_file': '/tmp/sample.wav'},
    )
    assert run_response.status_code == 200
    assert run_response.json()['success'] is True

    run_all_response = client.post('/api/v1/scripts/run-all', json={'skip_missing_inputs': True})
    assert run_all_response.status_code == 200
    assert len(run_all_response.json()['results']) == 1

    tests_response = client.post('/api/v1/tests/run')
    assert tests_response.status_code == 200
    assert tests_response.json()['runner'] == 'pytest'

    sessions_response = client.get('/api/v1/transcripts/sessions')
    assert sessions_response.status_code == 200
    assert sessions_response.json()['sessions'][0]['name'] == 'session_a'

    session_files_response = client.get('/api/v1/transcripts/sessions/session_a/files')
    assert session_files_response.status_code == 200
    session_files_payload = session_files_response.json()
    assert session_files_payload['session_name'] == 'session_a'
    assert session_files_payload['entries'][0]['name'] == 'notes'
    assert session_files_payload['entries'][0]['is_dir'] is True

    nested_files_response = client.get('/api/v1/transcripts/sessions/session_a/files?prefix=notes')
    assert nested_files_response.status_code == 200
    nested_entries = nested_files_response.json()['entries']
    assert nested_entries[0]['relative_path'] == 'notes/summary.txt'

    file_response = client.get('/api/v1/transcripts/sessions/session_a/file?path=transcript.md')
    assert file_response.status_code == 200
    assert '# Session A' in file_response.text
    assert file_response.headers['content-disposition'].startswith('inline;')

    download_response = client.get('/api/v1/transcripts/sessions/session_a/file?path=transcript.md&download=true')
    assert download_response.status_code == 200
    assert download_response.headers['content-disposition'].startswith('attachment;')


if __name__ == '__main__':
    setup_module(__import__(__name__))
    try:
        test_recording_start_status_stop_flow()
        test_recording_session_registry_and_event_stream()
        test_language_and_audio_devices_endpoints()
        test_maintenance_endpoints()
    finally:
        teardown_module(__import__(__name__))
    print('✅ FastAPI API tests passed')

