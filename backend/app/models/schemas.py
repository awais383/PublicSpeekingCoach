from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any


# ──────────────────────────────────────────
# Auth Schemas
# ──────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    username: Optional[str] = None       # auto-generated if not provided
    full_name: Optional[str] = None
    profile_pic_url: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    username: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    profile_pic_url: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ──────────────────────────────────────────
# Analysis Schemas
# ──────────────────────────────────────────

class AnalysisState(BaseModel):
    session_id: str
    video_path: str
    audio_path: Optional[str] = None
    status: str = "queued"                        # queued | processing | completed | error

    visual_analysis: Optional[Dict[str, Any]] = None
    audio_analysis: Optional[Dict[str, Any]] = None
    content_analysis: Optional[Dict[str, Any]] = None
    final_report: Optional[Dict[str, Any]] = None

    error: Optional[str] = None