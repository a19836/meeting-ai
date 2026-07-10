# Meeting AI Web API

This project now supports two startup modes:

1. **CLI mode** - interactive terminal workflow
2. **Web mode** - FastAPI server for a browser/React frontend

## Start the application launcher

```bash
python3 -m meeting_ai.main
```

Then choose:

- `1` for the command-line interface
- `2` for the FastAPI web server

## Start the API server directly

```bash
python3 -c "from meeting_ai.api.main import run; run(host='0.0.0.0', port=8000)"
```

## Base URLs

- Health: `/health`
- API prefix: `/api/v1`
- Swagger UI: `/docs`
- ReDoc: `/redoc`

## Main endpoints

### Recording

- `GET /api/v1/recording/status`
- `POST /api/v1/recording/start`
- `POST /api/v1/recording/stop`
- `POST /api/v1/recording/language`

### System

- `GET /api/v1/system/audio-devices`

### Maintenance

- `GET /api/v1/scripts`
- `POST /api/v1/scripts/{script_name}/run`
- `POST /api/v1/scripts/run-all`
- `POST /api/v1/tests/run`
- `GET /api/v1/transcripts/sessions`

## Example requests

### Start recording

```bash
curl -X POST http://127.0.0.1:8000/api/v1/recording/start \
  -H 'Content-Type: application/json' \
  -d '{
    "session_name": "team_sync",
    "model": "base.en",
    "language": "auto",
    "use_system_audio": true
  }'
```

### Stop recording without draining pending transcription

```bash
curl -X POST http://127.0.0.1:8000/api/v1/recording/stop \
  -H 'Content-Type: application/json' \
  -d '{
    "wait_for_transcription": false,
    "join_timeout": 1.0
  }'
```

### List scripts

```bash
curl http://127.0.0.1:8000/api/v1/scripts
```

