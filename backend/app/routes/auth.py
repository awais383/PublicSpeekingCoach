# backend/app/routes/auth.py
from fastapi import APIRouter, HTTPException, Depends
from beanie import PydanticObjectId
from backend.app.models.schemas import UserCreate, UserLogin, UserResponse, Token
from backend.app.services.user_service import UserService
from backend.app.core.auth import create_access_token, verify_token

router = APIRouter()


@router.post("/register", response_model=UserResponse)
async def register(user: UserCreate):
    try:
        new_user = await UserService.create_user(user)
        return UserResponse(
            id=str(new_user.id),
            email=new_user.email,
            username=new_user.username,
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            full_name=new_user.full_name,
            profile_pic_url=new_user.profile_pic_url,
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
    try:
        user = await UserService.authenticate_user(credentials.email, credentials.password)
        access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse(
                id=str(user.id),
                email=user.email,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                full_name=user.full_name,
                profile_pic_url=user.profile_pic_url,
            )
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_me(user_id: str = Depends(verify_token)):
    from backend.app.models.database import User
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(
        id=str(user.id),
        email=user.email,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        full_name=user.full_name,
        profile_pic_url=user.profile_pic_url,
    )