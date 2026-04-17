from fastapi import HTTPException
from backend.app.models.database import User
from backend.app.core.security import hash_password, verify_password

class UserService:

    @staticmethod
    async def create_user(user_data):
        # Check duplicate email
        if await User.find_one(User.email == user_data.email):
            raise HTTPException(status_code=400, detail="Email already registered")

        # Auto-generate username from email if not provided
        username = user_data.username or user_data.email.split("@")[0]

        # Ensure username is unique
        if await User.find_one(User.username == username):
            username = f"{username}_{user_data.email[-4:]}"  # make unique

        user = User(
            email=user_data.email,
            username=username,
            hashed_password=hash_password(user_data.password),
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            full_name=f"{user_data.first_name} {user_data.last_name}",
            profile_pic_url=user_data.profile_pic_url,
        )
        await user.insert()
        return user

    @staticmethod
    async def authenticate_user(email: str, password: str):
        user = await User.find_one(User.email == email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        return user