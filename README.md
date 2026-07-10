# Meeting AI Spy

Use this spy tool to listen to your meetings, transcribe them, summarize them, and more. 
It can capture audio from your microphone or system audio, and it can also record Zoom, Microsoft Teams, Google Meet, or any other audio source - without anyone else knowing.

This repository contains two main projects:

- [Backend](./backend/README.md) — the Python service for meeting transcription, transcript summaries, audio capture, speaker diarization and more.
- [Frontend](./frontend/README.md) — the React + Vite control panel for interacting with the backend API.

## Requirements

Ubuntu or other Linux OS.

## Images

Backend Cli-UI:   

<img src="./backend/docs/imgs/backend_1.png" alt="Console Menu 1" title="Console Menu 1" style="max-width:600px;"/>
<img src="./backend/docs/imgs/backend_2.png" alt="Console Menu 2" title="Console Menu 2" style="max-width:600px;"/>
<img src="./backend/docs/imgs/backend_3.png" alt="Start Recording a Meeting" title="Start Recording a Meeting" style="max-width:600px;"/>
<img src="./backend/docs/imgs/backend_4.png" alt="Stop Recording a Meeting" title="Stop Recording a Meeting" style="max-width:600px;"/>
<img src="./backend/docs/imgs/backend_5.png" alt="Console Scripts" title="Console Scripts" style="max-width:600px;"/>
<img src="./backend/docs/imgs/backend_6.png" alt="Start Web-server" title="Start Web-server" style="max-width:600px;"/>

Frontend Web-UI:   

<img src="./frontend/docs/imgs/frontend_1.png" alt="Dashboard" title="Dashboard" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_2.png" alt="Sessions and Transcripts" title="Sessions and Transcripts" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_3.png" alt="Recording a Meeting" title="Recording a Meeting" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_4.png" alt="Audio Devices List" title="Audio Devices List" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_5.png" alt="Language Selection" title="Language Selection" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_6.png" alt="Scripts" title="Scripts" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_7.png" alt="Scripts Results" title="Scripts Results" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_8.png" alt="Tests" title="Tests" style="max-width:600px;"/>
<img src="./frontend/docs/imgs/frontend_9.png" alt="Live Events" title="Live Events" style="max-width:600px;"/>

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

