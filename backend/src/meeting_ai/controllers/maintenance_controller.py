from __future__ import annotations

from pathlib import Path

from meeting_ai.services import maintenance_service


class MaintenanceController:
    """Controller exposing reusable maintenance operations to CLI and API views."""

    def build_default_session_name(self):
        return maintenance_service.build_default_session_name()

    def get_project_root(self):
        return maintenance_service.get_project_root()

    def list_available_scripts(self):
        return maintenance_service.list_available_scripts()

    def list_script_names(self):
        return [script.name for script in self.list_available_scripts()]

    def list_transcript_sessions(self):
        return maintenance_service.list_transcript_sessions()

    def list_transcript_session_names(self):
        return [session.name for session in self.list_transcript_sessions()]

    def resolve_transcript_session(self, session_name):
        return maintenance_service.resolve_transcript_session(session_name)

    def list_transcript_session_entries(self, session_name, prefix=''):
        return maintenance_service.list_transcript_session_entries(session_name, prefix=prefix)

    def resolve_transcript_session_file(self, session_name, relative_path):
        return maintenance_service.resolve_transcript_session_file(session_name, relative_path)

    def detect_script_input_mode(self, script_path):
        return maintenance_service.detect_script_input_mode(script_path)

    def list_audio_files_for_script(self, max_items=50):
        return maintenance_service.list_audio_files_for_script(max_items=max_items)

    def resolve_script_path(self, script_name):
        for script in self.list_available_scripts():
            if script.name == script_name:
                return script
        raise FileNotFoundError(f"Script not found: {script_name}")

    def build_script_command(self, script_path, session_dir=None, input_file=None):
        return maintenance_service.build_script_command(
            script_path,
            session_dir=session_dir,
            input_file=input_file,
        )

    def run_script(self, script_name, session_dir=None, input_file=None):
        script_path = self.resolve_script_path(script_name)
        result = maintenance_service.execute_script(
            script_path,
            session_dir=session_dir,
            input_file=input_file,
        )
        result['script_name'] = Path(script_path).name
        result['input_mode'] = self.detect_script_input_mode(script_path)
        return result

    def run_all_scripts(self, session_dir=None, input_file=None, skip_missing_inputs=True):
        return maintenance_service.run_all_scripts(
            session_dir=session_dir,
            input_file=input_file,
            skip_missing_inputs=skip_missing_inputs,
        )

    def run_all_tests(self):
        return maintenance_service.run_all_tests()

