# Docker on Linux Host (Backend)

This guide runs the backend in a Linux container on a Linux host with microphone + system-audio access.

## 1) Host prerequisites

Your host should already run the app natively and have PulseAudio/PipeWire working.

Quick checks on the host:

```bash
pactl info
pactl list short sources
ls -l /dev/snd
```

If `pactl info` fails on the host, fix host audio first before Docker.

## 2) Build the image

From repo root (`meeting_ai/`):

```bash
cd /var/www/html/github/meeting_ai
docker compose build backend
```

## Quick Start Commands

Use this sequence for first run or daily startup:

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose build backend
docker compose up -d backend
curl http://127.0.0.1:8000/health
```

## 3) Start the container

Export IDs so files created in `transcripts/` keep your user ownership:

```bash
cd /var/www/html/github/meeting_ai
export LOCAL_UID="$(id -u)"
export LOCAL_GID="$(id -g)"
docker compose up -d backend
```

## 4) Verify container + API

```bash
docker compose ps
curl http://127.0.0.1:8000/health
```

Expected health response shape:

```json
{"status":"ok","application":"meeting-ai"}
```

## 5) Verify audio visibility from inside container

Check Pulse connection + sources:

```bash
docker compose exec backend pactl info
docker compose exec backend pactl list short sources
```

Check Python audio device detection used by the app:

```bash
docker compose exec backend python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"
```

## 6) Audio checks and other checks

Audio checks:

```bash
# Host checks
pactl info
pactl list short sources
pactl list short sources | grep -i monitor

# Container checks
docker compose exec backend pactl info
docker compose exec backend pactl list short sources
docker compose exec backend python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"
```

Other checks:

```bash
# Container and service status
docker compose ps
docker compose logs --tail 100 backend

# API health
curl http://127.0.0.1:8000/health

# Verify mounted transcript directory is writable
docker compose exec backend sh -lc "test -w /app/transcripts && echo transcripts_writable"
```

## 7) Stop / restart / logs

```bash
docker compose logs -f backend
docker compose restart backend
docker compose down
```

## Notes

- `docker-compose.yml` mounts:
  - `/dev/snd` for ALSA/PortAudio access
  - host Pulse socket (`$XDG_RUNTIME_DIR/pulse/native`)
  - Pulse cookie (`$HOME/.config/pulse/cookie`)
- System-audio capture depends on your host exposing a monitor/loopback source.
- `backend/.dockerignore` keeps build context small by excluding `venv/` and caches.
- If microphone works but system audio is missing, verify monitor source on host:

```bash
pactl list short sources | grep -i monitor
```




