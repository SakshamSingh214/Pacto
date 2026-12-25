from sqlalchemy.exc import IntegrityError

from database.connection import SessionLocal
from database.orm.user import User
from backend.auth.authentication import hash_password


def register_user(email: str, password: str):
    normalized_email = email.strip().lower()

    with SessionLocal() as db:
        user = User(
            email=normalized_email,
            password_hash=hash_password(password),
        )

        try:
            db.add(user)
            db.commit()
            db.refresh(user)

            return {
                "id": user.id,
                "email": user.email,
                "is_active": user.is_active,
            }

        except IntegrityError:
            db.rollback()
            return None