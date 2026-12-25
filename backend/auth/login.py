from sqlalchemy import select

from database.connection import SessionLocal
from database.orm.user import User
from backend.auth.authentication import verify_password
from backend.auth.tokens import create_access_token, create_refresh_token
from backend.auth.sessions import store_refresh_token
import uuid

def login_user(email: str, password: str):
    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email.strip().lower())
        )

        if (
            user is None
            or not user.is_active
            or user.password_hash is None
            or not verify_password(password, user.password_hash)
        ):
            return None

        access_token = create_access_token(user.id)
        refresh_token, token_hash, expires_at = create_refresh_token()
        family_id = uuid.uuid4()
        store_refresh_token(user.id, token_hash, expires_at,family_id)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "refresh_token": refresh_token,
        }