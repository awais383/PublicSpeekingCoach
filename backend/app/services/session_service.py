# backend/app/services/session_service.py
from fastapi import HTTPException
from backend.app.models.database import AnalysisSession  # import here, after database.py is fully defined

class SessionService:

    @staticmethod
    async def get_user_sessions(user_id: str):
        return await AnalysisSession.find(AnalysisSession.user_id == user_id).to_list()

    @staticmethod
    async def get_session_detail(session_id: str, user_id: str):
        session = await AnalysisSession.get(session_id)
        if not session or session.user_id != user_id:
            raise HTTPException(status_code=404, detail="Session not found")
        return session