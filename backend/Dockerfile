FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip && pip install -r /tmp/requirements.txt && pip install "docling>=2.0.0"

COPY backend/app /app/app
COPY interview-packs /interview-packs
# packs.py resolves ROOT as parents[3] from app/services/packs.py → /interview-packs when layout is /app/app/services
# Adjust: place packs next to expected path
RUN mkdir -p /open-interview && ln -sfn /interview-packs /open-interview/interview-packs \
    && mkdir -p /app/data

# packs.py: Path(__file__).parents[3] with __file__=/app/app/services/packs.py → / 
# Fix by setting packs dir via env-friendly symlink at expected relative depth.
# parents[0]=services [1]=app [2]=/app [3]=/
# So PACKS_DIR = /interview-packs — copy there already. Update packs.py to also check /interview-packs.

EXPOSE 8789
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8789"]
