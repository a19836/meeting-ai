# Linux Setup (Ubuntu)

This guide installs the Ubuntu system dependencies required to run the backend locally.

## 1) Update apt

```bash
sudo apt-get update
```

## 2) Install core packages

```bash
sudo apt-get install -y \
  python3 \
  python3-venv \
  python3-pip \
  python3-dev \
  build-essential \
  git \
  ffmpeg \
  libsndfile1 \
  libasound2 \
  libportaudio2 \
  portaudio19-dev \
  pulseaudio \
  pulseaudio-utils \
  pipewire \
  pipewire-pulse \
  pipewire-audio-client-libraries
```

## 3) Create and activate virtual environment

From project backend folder:

```bash
cd /var/www/html/github/meeting_ai/backend
python3 -m venv venv
source venv/bin/activate
```

## 4) Install Python dependencies

```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

## 5) Optional: install development tools

```bash
pip install -e ".[dev]"
```

## 6) Optional: NVIDIA GPU acceleration (CUDA path)

Only needed if you want `whisper.device: cuda`.

```bash
# Verify NVIDIA driver + GPU visibility
nvidia-smi
```

If `nvidia-smi` works, keep `torch`/`faster-whisper` pinned by project requirements unless you intentionally manage CUDA-specific wheels.

## 7) Quick verification commands

```bash
# Backend import and config load
python3 -c "from meeting_ai.config import Config; print('config_ok', bool(Config.load()))"

# Audio server visibility
pactl info
pactl list short sources

# App-level audio device listing
python3 -c "from meeting_ai.shared.audio.devices import list_devices; list_devices()"

# API smoke test
python3 -c "from meeting_ai.api.main import run; print('api_entry_ok')"
```

## 8) Start the backend

```bash
python3 -m meeting_ai.main
```

Or run API directly:

```bash
python3 -c "from meeting_ai.api.main import run; run(host='0.0.0.0', port=8000, reload=False)"
```

## Troubleshooting

If microphone is detected but system audio is missing:

```bash
pactl list short sources | grep -i monitor
```

If no monitor source appears, configure loopback on host audio first and re-check.

