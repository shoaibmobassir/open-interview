# OpenInterview — API (+ optional Docling) and production static UI.
# Docling is large; default ON for full stack. Slim build:
#   docker compose build --build-arg WITH_DOCLING=0 api
ARG WITH_DOCLING=1

FROM node:22-bookworm AS web-build
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS api
ARG WITH_DOCLING=1
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    DATA_DIR=/data \
    DEFAULT_RESUME_PARSER=basic

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

# Free OSS resume parser — optional because the wheel tree is multi‑GB.
RUN if [ "$WITH_DOCLING" = "1" ]; then \
      pip install "docling>=2.0.0" && \
      echo "DEFAULT_RESUME_PARSER=docling" >> /etc/environment && \
      echo "docling installed"; \
    else \
      echo "Skipping Docling (WITH_DOCLING=0); pdfplumber basic parser remains"; \
    fi

COPY backend/app ./app
COPY interview-packs /interview-packs
COPY --from=web-build /web/dist /app/static

RUN mkdir -p /data \
 && if [ "$WITH_DOCLING" = "1" ]; then printf '%s\n' 'DEFAULT_RESUME_PARSER=docling' > /app/.docker-parser; \
    else printf '%s\n' 'DEFAULT_RESUME_PARSER=basic' > /app/.docker-parser; fi

EXPOSE 8789
HEALTHCHECK --interval=20s --timeout=5s --start-period=40s --retries=10 \
  CMD curl -fsS http://127.0.0.1:8789/api/health || exit 1

CMD ["sh", "-c", "set -a; [ -f /app/.docker-parser ] && . /app/.docker-parser; set +a; exec uvicorn app.main:app --host 0.0.0.0 --port 8789"]
