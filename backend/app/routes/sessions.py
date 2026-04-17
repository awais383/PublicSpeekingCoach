from fastapi import APIRouter, Depends, HTTPException
from backend.app.core.auth import verify_token
from backend.app.services.session_service import SessionService

router = APIRouter()

# ──────────────
# Get user session history
# ──────────────
@router.get("/history")
async def get_session_history(user_id: str = Depends(verify_token)):
    """Get previous analysis history for the logged-in user"""
    sessions = await SessionService.get_user_sessions(user_id)
    return sessions

# ──────────────
# Get details for one session
# ──────────────
@router.get("/{session_id}")
async def get_session_detail(session_id: str, user_id: str = Depends(verify_token)):
    """Get detailed info for one session"""
    session = await SessionService.get_session_detail(session_id, user_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session