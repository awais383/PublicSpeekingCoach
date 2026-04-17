# backend/app/routes/profile.py
import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from beanie import PydanticObjectId
from PIL import Image
import io

from backend.app.models.database import User
from backend.app.core.auth import verify_token

router = APIRouter()

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "profile_pictures")


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_profile_picture(file_content: bytes, user_id: str, file_extension: str) -> str:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{user_id}_{uuid.uuid4().hex}.jpg"
    filepath = os.path.join(UPLOAD_DIR, filename)
    try:
        image = Image.open(io.BytesIO(file_content))
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        image.thumbnail((500, 500), Image.Resampling.LANCZOS)
        image.save(filepath, "JPEG", quality=85, optimize=True)
    except Exception:
        with open(filepath, "wb") as f:
            f.write(file_content)
    return filename


async def get_user(user_id: str) -> User:
    """Helper: get user by string ID, raises 400/404 on failure."""
    try:
        obj_id = PydanticObjectId(user_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID.")
    user = await User.get(obj_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ── Get current user profile ──────────────────────────────────
@router.get("/me")
async def get_profile(user_id: str = Depends(verify_token)):
    user = await get_user(user_id)
    return {
        "id": str(user.id),
        "email": user.email,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.full_name,
        "profile_pic_url": f"/uploads/profile_pictures/{user.profile_pic_url}" if user.profile_pic_url else None,
    }


# ── Update profile info ───────────────────────────────────────
@router.put("/me")
async def update_profile(data: dict, user_id: str = Depends(verify_token)):
    user = await get_user(user_id)

    allowed_fields = {"first_name", "last_name", "full_name", "username"}
    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])

    if "first_name" in data or "last_name" in data:
        user.full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()

    await user.save()
    return {
        "message": "Profile updated successfully",
        "user": {
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.full_name,
            "profile_pic_url": f"/uploads/profile_pictures/{user.profile_pic_url}" if user.profile_pic_url else None,
        }
    }


# ── Upload profile picture ────────────────────────────────────
@router.post("/picture")
async def upload_profile_picture(
    file: UploadFile = File(...),
    user_id: str = Depends(verify_token)
):
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="Invalid file type. Use PNG, JPG, JPEG, or GIF.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max 5MB.")

    user = await get_user(user_id)

    # Delete old picture
    if user.profile_pic_url:
        old_path = os.path.join(UPLOAD_DIR, user.profile_pic_url)
        if os.path.exists(old_path):
            os.remove(old_path)

    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = save_profile_picture(content, str(user.id), ext)

    user.profile_pic_url = filename
    await user.save()

    return {
        "message": "Profile picture uploaded successfully",
        "profile_pic_url": f"/uploads/profile_pictures/{filename}"
    }


# ── Change password ───────────────────────────────────────────
@router.post("/change-password")
async def change_password(data: dict, user_id: str = Depends(verify_token)):
    from backend.app.core.security import hash_password, verify_password

    user = await get_user(user_id)

    current = data.get("current_password", "")
    new_pw  = data.get("new_password", "")

    if not verify_password(current, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(new_pw) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")

    user.hashed_password = hash_password(new_pw)
    await user.save()
    return {"message": "Password updated successfully"}


# ── Delete account ────────────────────────────────────────────
@router.delete("/me")
async def delete_account(user_id: str = Depends(verify_token)):
    user = await get_user(user_id)

    if user.profile_pic_url:
        pic_path = os.path.join(UPLOAD_DIR, user.profile_pic_url)
        if os.path.exists(pic_path):
            os.remove(pic_path)

    await user.delete()
    return {"message": "Account deleted successfully"}