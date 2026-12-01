"""FastAPI application factory, middleware, and static SPA serving."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import settings
from app.core.detector import Detector
from app.core.loaders import load_all_data
from app.security import (
    BodySizeLimitMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)


def create_app(rate_limit_per_minute: int | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.data = load_all_data()
        app.state.detector = Detector()
        app.state.analysis_cache = {}
        yield

    app = FastAPI(
        title="TriageGrid",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(BodySizeLimitMiddleware)
    app.add_middleware(RateLimitMiddleware, max_per_minute=rate_limit_per_minute)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500, content={"detail": "Internal server error."}
        )

    app.include_router(router)

    web_dist: Path = settings.web_dist_dir
    assets_dir = web_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    index_file = web_dist / "index.html"
    if index_file.is_file():

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            # Prevent path traversal; serve index.html for client-side routes
            if full_path.startswith("api/") or full_path == "healthz":
                return JSONResponse(status_code=404, content={"detail": "Not found."})
            return FileResponse(
                str(index_file),
                headers={"Cache-Control": "no-cache"},
            )

    return app


app = create_app()
