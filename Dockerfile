FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CI=true \
    REFLEX_DO_NOT_TRACK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    xz-utils \
    git \
    procps \
    libatomic1 \
    caddy \
    ca-certificates \
    gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && node -v \
    && npm -v \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN reflex init --loglevel debug

CMD ["sh", "-c", "NODE_OPTIONS='--max-old-space-size=384' reflex run --env prod --backend-only & NODE_OPTIONS='--max-old-space-size=384' reflex run --env prod --frontend-only & caddy run --config /app/Caddyfile --adapter caddyfile"]