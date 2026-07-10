# Meeting AI Frontend

React + Vite control panel for the Meeting AI backend API.

## Features

- Start/stop recording sessions
- Change transcription language mode (`auto` or ISO code)
- View runtime status and transcriber queue counts
- Stream live session events over SSE
- List audio devices and PulseAudio sources
- Run maintenance scripts and test suite
- Browse transcript session folders

## Images

- [Dashboard](./docs/imgs/frontend_1.png)
- [Sessions and Transcripts](./docs/imgs/frontend_2.png)
- [Recording a Meeting](./docs/imgs/frontend_3.png)
- [Audio Devices List](./docs/imgs/frontend_4.png)
- [Language Selection](./docs/imgs/frontend_5.png)
- [Scripts](./docs/imgs/frontend_6.png)
- [Scripts Results](./docs/imgs/frontend_7.png)
- [Tests](./docs/imgs/frontend_8.png)
- [Live Events](./docs/imgs/frontend_9.png)

## Requirements

- Node.js 18+
- Running backend API (default: `http://127.0.0.1:8000`)

## Quick Start (Local — no Docker)

```bash
cd /var/www/html/github/meeting_ai/frontend
cp .env.example .env
npm install
npm run dev
```

Open the UI at `http://127.0.0.1:5173`.

## Docker Quick Start

Build and start the frontend container (starts the backend container too via `depends_on`):

```bash
cd /var/www/html/github/meeting_ai
docker compose build frontend
docker compose up -d frontend
```

Open the UI at `http://localhost:5173`.

### Build for a remote server

`VITE_API_BASE_URL` is baked into the JS bundle at build time. Override it when the
backend won't be on `localhost`:

```bash
VITE_API_BASE_URL=http://192.168.1.10:8000 docker compose build frontend
docker compose up -d frontend
```

### Start both frontend and backend together

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build
docker compose up -d
```

### Docker checks

```bash
# Container status
docker compose ps

# nginx / frontend logs
docker compose logs --tail 100 frontend

# Confirm nginx is serving the SPA
curl -I http://localhost:5173

# Confirm nginx proxies the backend health endpoint
curl http://localhost:5173/health

# Confirm nginx proxies a backend API endpoint
curl http://localhost:5173/api/v1/recording/status

# Check backend reachability from inside the frontend container
docker compose exec frontend wget -qO- http://backend:8000/health
```

### Rebuild after code changes

```bash
docker compose up -d --build frontend
```

> For full Docker setup details see `docs/DOCKER_LINUX.md`.

## Local Build

```bash
cd /var/www/html/github/meeting_ai/frontend
npm run build
npm run preview
```

## Testing

The project has two test layers: **unit/component tests** (Vitest + React Testing Library) and **end-to-end tests** (Playwright).

### Unit & component tests

Tests live in `tests/unit/`. They run in a jsdom environment with no browser needed.

```bash
# Run all unit tests once
npm test

# Run in watch mode (re-runs on file save)
npm run test:watch

# Run with coverage report (outputs to coverage/)
npm run test:coverage
```

### E2E tests

Tests live in `tests/e2e/`. Playwright auto-starts the Vite dev server before running.

```bash
# Install Playwright browsers (first time only)
npx playwright install chromium

# Run all E2E tests (Chromium + Firefox)
npm run test:e2e

# Run E2E tests on Chromium only
npm run test:e2e -- --project=chromium

# Open the interactive Playwright UI
npm run test:e2e:ui

# Show the last HTML test report
npm run test:e2e:report
```

> For the full test structure and coverage details see `docs/README.md` (section 18).

## API Base URL

Set `VITE_API_BASE_URL` in `.env` if your backend uses a different host/port.

