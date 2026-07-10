#!/usr/bin/env python3
"""Tests for AI-backed meeting summary generation."""

import json

from meeting_ai.config import Config
from meeting_ai.services.summary_service import MeetingSummaryService


class _FakeHTTPResponse:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_summary_service_uses_ai_output(monkeypatch):
    previous_config = Config._config
    Config._config = {
        "summary": {
            "enabled": True,
            "api_url": "https://example.local/v1/chat/completions",
            "api_key": "test-key",
            "model": "gpt-test",
            "temperature": 0.1,
            "max_input_chars": 2000,
            "max_output_tokens": 120,
            "sentence_count": 3,
        }
    }

    captured = {}

    def _fake_urlopen(req, timeout=30):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data.decode("utf-8"))
        payload = {
            "choices": [
                {
                    "message": {
                        "content": "# Summary\n- The team reviewed release blockers. - They agreed to ship the auth fix first. - A Friday follow-up was scheduled."
                    }
                }
            ]
        }
        return _FakeHTTPResponse(payload)

    monkeypatch.setattr("meeting_ai.services.summary_service.request.urlopen", _fake_urlopen)

    try:
        service = MeetingSummaryService()
        summary = service.generate_summary(
            [
                {"text": "We reviewed release blockers in the backend.", "speaker": "SPEAKER_01"},
                {"text": "We agreed to ship the auth fix first.", "speaker": "SPEAKER_02"},
                {"text": "A Friday follow-up was scheduled.", "speaker": "SPEAKER_01"},
            ],
            language_label="en",
        )

        assert captured["url"] == "https://example.local/v1/chat/completions"
        assert captured["body"]["model"] == "gpt-test"
        assert "Summarize the following meeting transcript" in captured["body"]["messages"][1]["content"]
        assert summary == (
            "The team reviewed release blockers. "
            "They agreed to ship the auth fix first. "
            "A Friday follow-up was scheduled."
        )
    finally:
        Config._config = previous_config


def test_summary_service_falls_back_without_api_key():
    previous_config = Config._config
    Config._config = {
        "summary": {
            "enabled": True,
            "api_key": "",
            "sentence_count": 2,
        }
    }

    try:
        service = MeetingSummaryService()
        summary = service.generate_summary(
            [
                {"text": "First discussion point was architecture cleanup."},
                {"text": "Second discussion point was delivery timeline alignment."},
                {"text": "Third item was assigning owners to each action item."},
            ],
            language_label="en",
        )
        assert summary == (
            "First discussion point was architecture cleanup. "
            "Second discussion point was delivery timeline alignment."
        )
    finally:
        Config._config = previous_config


def test_summary_service_uses_env_var_when_api_key_is_empty(monkeypatch):
    previous_config = Config._config
    Config._config = {
        "summary": {
            "enabled": True,
            "api_url": "https://example.local/v1/chat/completions",
            "api_key": "",
            "api_key_env_name": "OPENAI_API_KEY",
            "model": "gpt-test",
            "temperature": 0.1,
            "max_input_chars": 2000,
            "max_output_tokens": 120,
            "sentence_count": 2,
        }
    }

    captured = {}

    def _fake_urlopen(req, timeout=30):
        captured["authorization"] = req.headers.get("Authorization")
        payload = {
            "choices": [
                {
                    "message": {
                        "content": "The team aligned on priorities. A follow-up was scheduled."
                    }
                }
            ]
        }
        return _FakeHTTPResponse(payload)

    monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")
    monkeypatch.setattr("meeting_ai.services.summary_service.request.urlopen", _fake_urlopen)

    try:
        service = MeetingSummaryService()
        summary = service.generate_summary(
            [
                {"text": "The team aligned on priorities."},
                {"text": "A follow-up was scheduled."},
            ],
            language_label="en",
        )
        assert captured["authorization"] == "Bearer env-openai-key"
        assert summary == "The team aligned on priorities. A follow-up was scheduled."
    finally:
        Config._config = previous_config


def test_summary_service_prefers_config_api_key_over_env(monkeypatch):
    previous_config = Config._config
    Config._config = {
        "summary": {
            "enabled": True,
            "api_url": "https://example.local/v1/chat/completions",
            "api_key": "config-openai-key",
            "api_key_env_name": "OPENAI_API_KEY",
            "model": "gpt-test",
            "temperature": 0.1,
            "max_input_chars": 2000,
            "max_output_tokens": 120,
            "sentence_count": 2,
        }
    }

    captured = {}

    def _fake_urlopen(req, timeout=30):
        captured["authorization"] = req.headers.get("Authorization")
        payload = {
            "choices": [
                {
                    "message": {
                        "content": "Config key was preferred. Env key was ignored."
                    }
                }
            ]
        }
        return _FakeHTTPResponse(payload)

    monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")
    monkeypatch.setattr("meeting_ai.services.summary_service.request.urlopen", _fake_urlopen)

    try:
        service = MeetingSummaryService()
        summary = service.generate_summary(
            [
                {"text": "Config key was preferred."},
                {"text": "Env key was ignored."},
            ],
            language_label="en",
        )
        assert captured["authorization"] == "Bearer config-openai-key"
        assert summary == "Config key was preferred. Env key was ignored."
    finally:
        Config._config = previous_config


