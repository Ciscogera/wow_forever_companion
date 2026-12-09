FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CI=true \
    REFLEX_DO_NOT_TRACK=1 \
    API_URL=https://wow-forever-companion-f42c.onrender.com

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
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN reflex init --loglevel debug \
    && reflex export --frontend-only --no-zip \
    && mkdir -p /srv \
    && if [ -d ".web/build/client" ]; then cp -r .web/build/client/* /srv/; elif [ -d ".web/_static" ]; then cp -r .web/_static/* /srv/; fi \
    && rm -rf .web

CMD ["sh", "-c", "reflex run --env prod --backend-only --backend-host 0.0.0.0 --backend-port 8000 & caddy run --config /app/Caddyfile --adapter caddyfile"]