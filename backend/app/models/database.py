import os
from beanie import Document, init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from datetime import datetime
from typing import Optional, Dict

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "oratoai")


# ──────────────────────────────────────────
# Documents
# ──────────────────────────────────────────

class User(Document):
    email: str
    username: str
    hashed_password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    profile_pic_url: Optional[str] = None

    class Settings:
        name = "users"


class AnalysisSession(Document):
    user_id: str
    session_name: str
    created_at: datetime = datetime.utcnow()
    duration_seconds: Optional[int] = None
    score: Optional[float] = None
    feedback: Optional[str] = None
    metrics: Optional[Dict] = None
    recording_url: Optional[str] = None

    class Settings:
        name = "analysis_sessions"


# ──────────────────────────────────────────
# DB Init
# ──────────────────────────────────────────

async def init_db():
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[MONGODB_DB_NAME]
    await init_beanie(database=db, document_models=[User, AnalysisSession])
    print(f"[INFO] MongoDB connected to {MONGODB_DB_NAME}")