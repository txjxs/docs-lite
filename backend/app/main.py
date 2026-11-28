import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, text

from . import routes_comments, routes_docs, routes_import, routes_users
from .db import get_session, init_db
from .errors import AppError, install_error_handlers

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="docs-lite",
    lifespan=lifespan,
    docs_url="/api/swagger",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
install_error_handlers(app)
app.include_router(routes_users.router)
app.include_router(routes_docs.router)
app.include_router(routes_import.router)
app.include_router(routes_comments.router)


@app.get("/api/health")
def health(session: Session = Depends(get_session)):
    session.exec(text("SELECT 1"))
    return {
        "status": "ok",
        "db": session.get_bind().dialect.name,
        "commit": os.getenv("RENDER_GIT_COMMIT", "local")[:7],  # set automatically by Render
    }


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PATCH", "PUT", "DELETE"])
def api_not_found(path: str):
    raise AppError(404, "not_found", "Not found")


# --- Serve built frontend (prod). In dev, Vite serves it and proxies /api. ---
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and FRONTEND_DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
