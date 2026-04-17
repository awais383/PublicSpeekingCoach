# backend/server.py
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os

from backend.app.models.database import init_db
from backend.app.routes.auth import router as auth_router
from backend.app.routes.analysis import router as analysis_router
from backend.app.routes.sessions import router as sessions_router
from backend.app.routes.profile import router as profile_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="OratoAI", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routes ────────────────────────────────────────────────
app.include_router(auth_router,     prefix="/api/auth",     tags=["auth"])
app.include_router(analysis_router, prefix="/api/analysis", tags=["analysis"])
app.include_router(sessions_router, prefix="/api/sessions", tags=["sessions"])
app.include_router(profile_router,  prefix="/api/profile",  tags=["profile"])

# ── Static files ──────────────────────────────────────────────
UI_PATH      = os.path.join(os.path.dirname(__file__), "UI")
UPLOADS_PATH = os.path.join(os.path.dirname(__file__), "uploads")

# Create uploads dir if it doesn't exist
os.makedirs(UPLOADS_PATH, exist_ok=True)
os.makedirs(os.path.join(UPLOADS_PATH, "profile_pictures"), exist_ok=True)

app.mount("/static",  StaticFiles(directory=UI_PATH),      name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_PATH), name="uploads")

# ── Frontend pages ────────────────────────────────────────────
@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(UI_PATH, "index.html"))

@app.get("/{page}.html")
async def serve_page_html(page: str):
    path = os.path.join(UI_PATH, f"{page}.html")
    if os.path.exists(path):
        return FileResponse(path)
    return FileResponse(os.path.join(UI_PATH, "index.html"))

@app.get("/{page}")
async def serve_page(page: str):
    path = os.path.join(UI_PATH, f"{page}.html")
    if os.path.exists(path):
        return FileResponse(path)
    return FileResponse(os.path.join(UI_PATH, "index.html"))


if __name__ == "__main__":
    uvicorn.run("backend.server:app", host="0.0.0.0", port=8000, reload=True)