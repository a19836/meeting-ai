# Meeting AI Spy

Use this spy tool to listen to your meetings, transcribe them, summarize them, and more. 
It can capture audio from your microphone or system audio, and it can also record Zoom, Microsoft Teams, Google Meet, or any other audio source - without anyone else knowing.

This repository contains two main projects:

- [Backend](./backend/README.md) — the Python service for meeting transcription, transcript summaries, audio capture, speaker diarization and more.
- [Frontend](./frontend/README.md) — the React + Vite control panel for interacting with the backend API.

## Images

Backend Cli-UI:
- [Console Menu 1](./backend/docs/imgs/backend_1.png)
- [Console Menu 2](./backend/docs/imgs/backend_2.png)
- [Start Recording a Meeting](./backend/docs/imgs/backend_3.png)
- [Stop Recording a Meeting](./backend/docs/imgs/backend_4.png)
- [Console Scripts](./backend/docs/imgs/backend_5.png)
- [Start Web-server](./backend/docs/imgs/backend_6.png)

Frontend Web-UI:
- [Dashboard](./frontend/docs/imgs/frontend_1.png)
- [Sessions and Transcripts](./frontend/docs/imgs/frontend_2.png)
- [Recording a Meeting](./frontend/docs/imgs/frontend_3.png)
- [Audio Devices List](./frontend/docs/imgs/frontend_4.png)
- [Language Selection](./frontend/docs/imgs/frontend_5.png)
- [Scripts](./frontend/docs/imgs/frontend_6.png)
- [Scripts Results](./frontend/docs/imgs/frontend_7.png)
- [Tests](./frontend/docs/imgs/frontend_8.png)
- [Live Events](./frontend/docs/imgs/frontend_9.png)

## Local (no docker)
### Quick Install

```bash
# From repo root: /var/www/html/github/meeting_ai

# Backend dependencies and venv
cd backend
bash install.sh

# Frontend dependencies
cd ../frontend
npm install
```

### Quick Run

```bash
# Backend
cd backend
source venv/bin/activate
python3 -m meeting_ai.main

# Frontend (new terminal)
cd ../frontend
npm run dev
```

## Docker
### Quick Start — Both Services (Linux Host)

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build
docker compose up -d
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |

### Backend Only

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build backend
docker compose up -d backend
curl http://127.0.0.1:8000/health
```

### Frontend Only

```bash
cd /var/www/html/github/meeting_ai
docker compose build frontend
docker compose up -d frontend
curl -I http://localhost:5173
```

> **Remote server?** Pass the backend address at build time:
> ```bash
> VITE_API_BASE_URL=http://192.168.1.10:8000 docker compose build frontend
> ```

### Docker Checks

```bash
# Service status
docker compose ps

# Logs
docker compose logs --tail 100 backend
docker compose logs --tail 100 frontend

# Frontend reachability
curl -I http://localhost:5173
curl http://localhost:5173/health

# Backend audio checks (host)
pactl info
pactl list short sources
pactl list short sources | grep -i monitor

# Backend audio checks (container)
docker compose exec backend pactl info
docker compose exec backend pactl list short sources
docker compose exec backend python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"

# Verify transcripts directory is writable
docker compose exec backend sh -lc "test -w /app/transcripts && echo transcripts_writable"
```

For setup and usage details, please see the README files in each folder.

