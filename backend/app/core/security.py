# backend/app/core/security.py
import bcrypt

def hash_password(password: str) -> str:
    # Truncate to 72 bytes (bcrypt limit)
    truncated = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(truncated, salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Truncate to 72 bytes before verifying
    truncated = plain_password.encode("utf-8")[:72]
    return bcrypt.checkpw(truncated, hashed_password.encode("utf-8"))