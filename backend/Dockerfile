FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PULSE_DEBUG=0 \
    LIBPULSE_DEBUG=0 \
    MPLCONFIGDIR=/tmp/.mplconfig \
    XDG_CONFIG_HOME=/tmp/.config

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ffmpeg \
    libasound2 \
    libgomp1 \
    libportaudio2 \
    libsndfile1 \
    portaudio19-dev \
    pulseaudio \
    pulseaudio-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY . /app

RUN mkdir -p /app/transcripts

EXPOSE 8000

CMD ["python3", "-c", "from meeting_ai.api.main import run; run(host='0.0.0.0', port=8000, reload=False)"]

