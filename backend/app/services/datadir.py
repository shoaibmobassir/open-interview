from __future__ import annotations

from pathlib import Path

from app.config import Settings


def data_path(settings: Settings, filename: str) -> Path:
    """Resolve a file under DATA_DIR (absolute, or relative to backend/)."""
    root = Path(__file__).resolve().parents[2]
    data = root / settings.data_dir  # an absolute data_dir wins over root
    data.mkdir(parents=True, exist_ok=True)
    return data / filename
