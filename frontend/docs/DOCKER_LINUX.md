# Docker on Linux Host (Frontend)

This guide runs the React + Vite frontend in a Docker container via nginx on a Linux host.
The frontend container connects to the backend container over the internal Docker Compose network.

---

## How it works

```
Browser → http://localhost:5173
            ↓
     [frontend container]
      nginx on port 80
        ├── /          → serves React SPA (dist/)
        ├── /api/*     → proxied to http://backend:8000
        └── /health    → proxied to http://backend:8000
```

`VITE_API_BASE_URL` is baked into the JS bundle at **build time**.
The default (`http://localhost:8000`) lets the browser reach the backend directly
via its exposed host port. Override it for remote deployments (see below).

---

## 1) Prerequisites

Make sure Docker and Docker Compose are installed:

```bash
docker --version
docker compose version
```

The backend container must be built and running before the frontend is useful.
See `backend/docs/DOCKER_LINUX.md` for backend setup.

---

## 2) Build the frontend image

From repo root (`meeting_ai/`):

```bash
cd /var/www/html/github/meeting_ai
docker compose build frontend
```

### Build for a remote server

If the frontend will be served from a machine other than `localhost`,
pass the server's IP or hostname at build time:

```bash
VITE_API_BASE_URL=http://192.168.1.10:8000 docker compose build frontend
```

This value is embedded in the compiled JS bundle — the browser uses it to reach the backend API.

---

## 3) Quick Start (both services together)

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build
docker compose up -d
```

Then open your browser at:

```
http://localhost:5173
```

---

## 4) Start only the frontend

```bash
cd /var/www/html/github/meeting_ai
docker compose up -d frontend
```

> The frontend `depends_on: backend`, so Docker Compose will also start the backend if it is not already running.

---

## 5) Verify the frontend container

```bash
# Check container status
docker compose ps

# Confirm nginx is serving a page
curl -I http://localhost:5173

# Confirm the SPA root loads
curl -s http://localhost:5173 | head -20

# Confirm nginx proxies the backend health endpoint
curl http://localhost:5173/health

# Confirm nginx proxies a backend API endpoint
curl http://localhost:5173/api/v1/recording/status
```

Expected `/health` response shape:

```json
{"status":"ok","application":"meeting-ai"}
```

---

## 6) Check backend reachability from inside the frontend container

```bash
# Ping the backend service by its Docker Compose service name
docker compose exec frontend wget -qO- http://backend:8000/health

# Or with curl if available
docker compose exec frontend curl http://backend:8000/health
```

If this fails, check that the backend container is running:

```bash
docker compose ps backend
docker compose logs --tail 50 backend
```

---

## 7) View logs

```bash
# Follow frontend (nginx access + error) logs
docker compose logs -f frontend

# Last 100 lines only
docker compose logs --tail 100 frontend
```

---

## 8) Rebuild after frontend code changes

Because `VITE_API_BASE_URL` is baked in at build time, a rebuild is always needed
after source code changes:

```bash
docker compose build frontend
docker compose up -d frontend
```

Or rebuild and restart in one step:

```bash
docker compose up -d --build frontend
```

---

## 9) Stop / restart / remove

```bash
# Restart frontend only
docker compose restart frontend

# Stop all services
docker compose down

# Stop and remove volumes
docker compose down -v
```

---

## 10) Deploying on a remote / non-localhost machine

`VITE_API_BASE_URL` must match the address the **browser** uses to reach the backend.
Set it before building:

```bash
# Example: backend exposed on a LAN IP
VITE_API_BASE_URL=http://192.168.1.10:8000 docker compose build frontend
docker compose up -d

# Example: domain with reverse proxy
VITE_API_BASE_URL=https://api.example.com docker compose build frontend
docker compose up -d
```

The user can also override the API URL at runtime directly in the Control Panel UI
(the "Backend API URL" input in the top bar) — no rebuild needed for one-off changes.

---

## Notes

- The frontend is built with `node:20-alpine` and served with `nginx:1.27-alpine`.
- `nginx.conf` is at `frontend/nginx.conf`. Edit it to add TLS, custom headers, etc.
- The container listens on port 80 internally, mapped to host port `5173`.
- All `/api/*` and `/health` requests are reverse-proxied to `http://backend:8000`
  over the internal Docker Compose network (no CORS issues for same-origin calls).

