from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routes.sessions import router as sessions_router

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(sessions_router)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/api")
def api_root() -> dict:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/api/health",
        "message": "Bring your own keys. Practice out loud. Keep the software free.",
    }


if STATIC_DIR.exists():
    assets = STATIC_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/")
    def spa_index():
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return api_root()

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        # Never shadow API routes (already registered above).
        if full_path.startswith("api") or full_path in {"docs", "openapi.json", "redoc"}:
            return api_root()
        candidate = STATIC_DIR / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
        return api_root()
else:

    @app.get("/")
    def root() -> dict:
        return api_root()
