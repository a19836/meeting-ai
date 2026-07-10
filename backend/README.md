# Meeting AI

Intelligent meeting transcription with multi-source audio capture (microphone + system audio), Whisper transcription, and optional speaker diarization.

## Images

- [Console Menu 1](./docs/imgs/backend_1.png)
- [Console Menu 2](./docs/imgs/backend_2.png)
- [Start Recording a Meeting](./docs/imgs/backend_3.png)
- [Stop Recording a Meeting](./docs/imgs/backend_4.png)
- [Console Scripts](./docs/imgs/backend_5.png)
- [Start Web-server](./docs/imgs/backend_6.png)

## Quick Start

```bash
cd /var/www/html/projects/python/meeting_ai/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m meeting_ai.main
```

From the launcher:
- `1` starts the CLI workflow
- `2` starts the FastAPI server

## Most Common Commands

```bash
# Run all tests
python3 -m pytest tests/ -v

# Run diagnostics
python3 scripts/diagnose.py

# Run Web-server API directly
python3 -c "from meeting_ai.api.main import run; run(host='0.0.0.0', port=8000)"
```

## Docker Backend Quick Start (Linux Host)

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build backend
docker compose up -d backend
curl http://127.0.0.1:8000/health
```

## Docker Audio Checks and Other Checks

```bash
# Host audio checks
pactl info
pactl list short sources
pactl list short sources | grep -i monitor

# Container audio checks
docker compose exec backend pactl info
docker compose exec backend pactl list short sources
docker compose exec backend python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"

# Other checks
docker compose ps
docker compose logs --tail 100 backend
docker compose exec backend sh -lc "test -w /app/transcripts && echo transcripts_writable"
```

## Project Layout

```text
backend/
├── src/meeting_ai/    # Application package
├── tests/             # Test suite
├── scripts/           # Operational utility scripts
├── docs/              # Full documentation set
├── config.yaml        # Runtime configuration
└── pyproject.toml     # Packaging and pytest configuration
```

## Documentation

Detailed documentation is centralized in `docs/`:

- `docs/README.md` - documentation index
- `docs/LINUX_SETUP.md` - Ubuntu/Linux install and verification commands
- `docs/QUICKSTART.md` - step-by-step onboarding
- `docs/ARCHITECTURE.md` - technical architecture
- `docs/WEB_API.md` - API usage
- `docs/CHEATSHEET.md` - quick command reference

## Configuration

Primary runtime configuration is in `config.yaml`.

Common keys:
- `whisper.model`
- `whisper.language`
- `recording.rotate_min_seconds`
- `recording.rotate_force_max_seconds`
- `web.host`, `web.port`


