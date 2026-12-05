FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl unzip caddy ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN reflex init

CMD ["sh", "-c", "caddy start --config /app/Caddyfile && reflex run --env prod --backend-only & reflex run --env prod --frontend-only"]