# import os
# import uuid
# from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
# from fastapi.responses import FileResponse
# from sqlalchemy.orm import Session
# from PIL import Image
# import io

# from backend.app.models.database import User, get_db
# from backend.app.core.auth import verify_token

# router = APIRouter()

# # Configuration
# ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
# MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
# UPLOAD_DIR = "uploads/profile_pictures"

# def allowed_file(filename: str) -> bool:
#     return '.' in filename and \
#            filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# def save_profile_picture(file_content: bytes, user_id: int, file_extension: str) -> str:
#     """Save profile picture and return the filename"""
#     if not os.path.exists(UPLOAD_DIR):
#         os.makedirs(UPLOAD_DIR)
    
#     filename = f"{user_id}_{uuid.uuid4().hex}.{file_extension}"
#     filepath = os.path.join(UPLOAD_DIR, filename)
    
#     try:
#         image = Image.open(io.BytesIO(file_content))
#         if image.mode in ('RGBA', 'P'):
#             image = image.convert('RGB')
#         image.thumbnail((500, 500), Image.Resampling.LANCZOS)
#         image.save(filepath, 'JPEG', quality=85, optimize=True)
#         return filename
#     except Exception as e:
#         with open(filepath, 'wb') as f:
#             f.write(file_content)
#         return filename

# @router.post("/auth/upload-profile-picture")
# async def upload_profile_picture(
#     file: UploadFile = File(...),
#     user_id: int = Depends(verify_token),
#     db: Session = Depends(get_db)
# ):
#     # Check file type
#     if not allowed_file(file.filename):
#         raise HTTPException(
#             status_code=400,
#             detail="Invalid file type. Allowed types: PNG, JPG, JPEG, GIF"
#         )
    
#     # Read file content
#     content = await file.read()
    
#     # Check file size
#     if len(content) > MAX_FILE_SIZE:
#         raise HTTPException(
#             status_code=400,
#             detail="File size too large. Maximum 5MB allowed"
#         )
    
#     try:
#         # Get current user from database
#         current_user = db.query(User).filter(User.id == user_id).first()
#         if not current_user:
#             raise HTTPException(status_code=404, detail="User not found")
        
#         # Delete old profile picture if exists
#         if current_user.profile_pic_url:
#             old_filepath = os.path.join(UPLOAD_DIR, current_user.profile_pic_url)
#             if os.path.exists(old_filepath):
#                 os.remove(old_filepath)
        
#         # Get file extension
#         file_extension = file.filename.rsplit('.', 1)[1].lower()
        
#         # Save new profile picture
#         filename = save_profile_picture(content, current_user.id, file_extension)
        
#         # Update user in database
#         current_user.profile_pic_url = filename
#         db.commit()
        
#         # Return user data with profile picture URL
#         user_data = {
#             'id': current_user.id,
#             'email': current_user.email,
#             'username': current_user.username,
#             'full_name': current_user.full_name,
#             'profile_pic_url': f"/profile-pictures/{filename}"
#         }
        
#         return {
#             'message': 'Profile picture uploaded successfully',
#             'user': user_data
#         }
        
#     except Exception as e:
#         db.rollback()
#         print(f"Profile picture upload error: {str(e)}")
#         raise HTTPException(status_code=500, detail="Internal server error")

# @router.get("/profile-pictures/{filename}")
# async def serve_profile_picture(filename: str):
#     filepath = os.path.join(UPLOAD_DIR, filename)
#     if os.path.exists(filepath):
#         return FileResponse(filepath)
#     raise HTTPException(status_code=404, detail="File not found")