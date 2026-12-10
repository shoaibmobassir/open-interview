# OpenInterview — API + production UI in one image.
# Docling (better resume parsing) is large; slim build: WITH_DOCLING=0 docker compose up --build
FROM node:22-bookworm AS web-build
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Same-origin API: the UI is served by the API itself.
ENV VITE_API_BASE=""
RUN npm run build

FROM python:3.12-slim-bookworm AS api
ARG WITH_DOCLING=1
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    DATA_DIR=/data

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt \
    && if [ "$WITH_DOCLING" = "1" ]; then pip install "docling>=2.0.0"; fi

# Default parser follows what was installed; DEFAULT_RESUME_PARSER in .env overrides it.
RUN if [ "$WITH_DOCLING" = "1" ]; then echo docling > /app/.parser; else echo basic > /app/.parser; fi

COPY backend/app ./app
COPY interview-packs /interview-packs
COPY --from=web-build /web/dist /app/static

RUN mkdir -p /data

EXPOSE 8789
HEALTHCHECK --interval=20s --timeout=5s --start-period=40s --retries=10 \
  CMD curl -fsS http://127.0.0.1:8789/api/health || exit 1

CMD ["sh", "-c", "export DEFAULT_RESUME_PARSER=${DEFAULT_RESUME_PARSER:-$(cat /app/.parser)}; exec uvicorn app.main:app --host 0.0.0.0 --port 8789"]
