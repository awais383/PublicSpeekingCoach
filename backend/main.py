import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.app.models.database import init_db
from backend.app.routes import auth, analysis

# ──────────────
# FastAPI App
# ──────────────
app = FastAPI(title="OratoAI – Public Speaking Coach API")

# ──────────────
# Middleware
# ──────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────
# UI Path
# __file__ = backend/main.py
# BASE_DIR = backend/
# UI_PATH  = backend/UI
# ──────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_PATH  = os.path.join(BASE_DIR, "UI")

print(f"[INFO] Serving UI from: {UI_PATH}")

app.mount("/ui", StaticFiles(directory=UI_PATH), name="ui")

# ──────────────
# Include Routers
# ──────────────
app.include_router(auth.router,     prefix="/api/auth",     tags=["Auth"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])

# ──────────────
# MongoDB Initialization
# ──────────────
@app.on_event("startup")
async def on_startup():
    await init_db()
    print("[INFO] Application startup complete")

# ──────────────
# Frontend Page Routes
# ──────────────
@app.get("/")
def serve_home():
    return FileResponse(os.path.join(UI_PATH, "index.html"))

@app.get("/login")
def serve_login():
    return FileResponse(os.path.join(UI_PATH, "login.html"))

@app.get("/register")
def serve_register():
    return FileResponse(os.path.join(UI_PATH, "register.html"))

@app.get("/dashboard")
def serve_dashboard():
    return FileResponse(os.path.join(UI_PATH, "dashboard.html"))

@app.get("/progress")
def serve_progress():
    return FileResponse(os.path.join(UI_PATH, "progress.html"))

@app.get("/profile")
def serve_profile():
    return FileResponse(os.path.join(UI_PATH, "profile.html"))

@app.get("/upload")
def serve_upload():
    return FileResponse(os.path.join(UI_PATH, "upload.html"))