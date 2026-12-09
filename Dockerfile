FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NODE_OPTIONS="--max-old-space-size=512"

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    xz-utils \
    git \
    procps \
    caddy \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN reflex init --loglevel debug

CMD ["sh", "-c", "reflex run --env prod --backend-only & reflex run --env prod --frontend-only & caddy run --config /app/Caddyfile --adapter caddyfile"]