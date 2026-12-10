from __future__ import annotations

import io
import tempfile
from pathlib import Path

import httpx
import pdfplumber

from app.config import Settings


def available_parsers(settings: Settings) -> dict[str, dict]:
    docling_ready = False
    try:
        import docling  # noqa: F401

        docling_ready = True
    except Exception:
        docling_ready = False
    return {
        "basic": {
            "ready": True,
            "label": "Basic (pdfplumber) — free",
            "needs_key": False,
        },
        "docling": {
            "ready": docling_ready,
            "label": "Docling — free/local (install docling)",
            "needs_key": False,
            "install_hint": "pip install docling",
        },
        "nvidia": {
            "ready": bool(settings.nvidia_api_key),
            "label": "NVIDIA Nemotron / NeMo Parse — BYOK",
            "needs_key": True,
        },
    }


def parse_resume(
    settings: Settings,
    data: bytes,
    filename: str = "resume.pdf",
    parser: str = "basic",
) -> dict:
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        text = data.decode("utf-8", errors="ignore").strip()
        return {"text": text, "chars": len(text), "parser": "plaintext"}

    if parser == "docling":
        text = _parse_docling(data, filename)
        return {"text": text, "chars": len(text), "parser": "docling"}

    if parser == "nvidia":
        text = _parse_nvidia(settings, data, filename)
        return {"text": text, "chars": len(text), "parser": "nvidia"}

    # basic + fallback
    text = _parse_pdfplumber(data)
    return {"text": text, "chars": len(text), "parser": "basic"}


def _parse_pdfplumber(data: bytes) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text.strip())
    text = "\n\n".join(text_parts).strip()
    if not text:
        raise ValueError("Could not extract text. Try Docling, NVIDIA parse, or a text resume.")
    return text


def _parse_docling(data: bytes, filename: str) -> str:
    try:
        from docling.document_converter import DocumentConverter
    except Exception as exc:
        # Soft fallback
        try:
            return _parse_pdfplumber(data)
        except Exception:
            raise ValueError(
                "Docling is not installed. Run `pip install docling` or use the basic parser."
            ) from exc

    suffix = Path(filename).suffix or ".pdf"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(data)
        tmp.flush()
        converter = DocumentConverter()
        result = converter.convert(tmp.name)
        text = result.document.export_to_markdown().strip()
    if not text:
        return _parse_pdfplumber(data)
    return text


def _parse_nvidia(settings: Settings, data: bytes, filename: str) -> str:
    if not settings.nvidia_api_key:
        raise ValueError("NVIDIA_API_KEY is required for the NVIDIA resume parser.")

    # Prefer NVIDIA chat/completions multimodal ingestion when available; fall back to text extraction tip.
    # Many NVIDIA parse NIMs expect page images. For BYOK cloud, send PDF bytes to nv-ingest style chat if configured,
    # otherwise extract with pdfplumber and ask the model to clean structure.
    base_text = ""
    try:
        base_text = _parse_pdfplumber(data)
    except Exception:
        base_text = ""

    url = settings.nvidia_parse_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.nvidia_api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    prompt = (
        "Clean and structure this resume into clear markdown sections "
        "(Summary, Experience, Projects, Skills, Education). Keep all facts.\n\n"
        f"{base_text[:12000] or '(empty extract — note that image-only PDFs need a vision parse NIM)'}"
    )
    payload = {
        "model": "nvidia/nemotron-parse",
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 2048,
    }
    try:
        with httpx.Client(timeout=90.0) as client:
            response = client.post(url, headers=headers, json=payload)
            if response.status_code >= 400:
                # Fallback models sometimes registered differently
                payload["model"] = "meta/llama-3.1-8b-instruct"
                response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
            content = body["choices"][0]["message"]["content"].strip()
            if content:
                return content
    except Exception:
        if base_text:
            return base_text
        raise ValueError(
            "NVIDIA parse failed. Provide a text-based PDF or use Docling/basic parser."
        )
    if base_text:
        return base_text
    raise ValueError("NVIDIA parser returned empty content.")
