from __future__ import annotations

from app.config import Settings, get_settings
from app.services.parsers.resume import parse_resume as parse_resume_bytes


def extract_resume_text(data: bytes, filename: str = "resume.pdf", parser: str = "basic", settings: Settings | None = None) -> str:
    result = parse_resume_bytes(settings or get_settings(), data, filename=filename, parser=parser)
    return result["text"]
