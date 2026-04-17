from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.database import get_db, User
from app.core.auth import verify_token

async def get_current_user(
    user_id: int = Depends(verify_token),
    db: Session = Depends(get_db)
) -> User:
    """Dependency to get current user object"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user