from datetime import datetime, timezone
import hashlib
from sqlalchemy import select
from database.connection import SessionLocal
from database.orm.refresh_token import RefreshToken
from database.orm.user import User
from backend.auth.tokens import create_access_token, create_refresh_token
import uuid
def store_refresh_token(user_id: int, token_hash: str, expires_at: datetime,family_id:uuid.UUID):
    with SessionLocal() as db:
        db.add(
            RefreshToken(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                family_id=family_id
            )
        )
        db.commit()


def revoke_refresh_token(token: str) -> bool:
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with SessionLocal() as db:
        record = db.query(RefreshToken).filter_by(
            token_hash=token_hash,
            revoked_at=None,
        ).first()

        if record is None or record.expires_at <= datetime.now(timezone.utc):
            return False

        record.revoked_at = datetime.now(timezone.utc)
        db.commit()
        return True
def refresh_session(token: str):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        with db.begin():
            record = db.scalar(
                select(RefreshToken)
                .where(
                    RefreshToken.token_hash == token_hash
                )
                .with_for_update()
            )

            if record is None or record.expires_at<=now:
                return None
            # Reuse of a revoked token: revoke its entire session family.
            if record.revoked_at is not None:
                db.query(RefreshToken).filter(
                    RefreshToken.family_id == record.family_id,
                    RefreshToken.revoked_at.is_(None),
                ).update(
                    {RefreshToken.revoked_at: now},
                    synchronize_session=False,
                )
                return {"status": "replay_detected"}

            user = db.get(User, record.user_id)

            if user is None or not user.is_active:
                return None

            # Revoke the old token.
            record.revoked_at = now

            # Generate and persist its replacement.
            new_token, new_hash, expires_at = create_refresh_token()

            db.add(
                RefreshToken(
                    user_id=user.id,
                    token_hash=new_hash,
                    expires_at=expires_at,
                    family_id=record.family_id
                )
            )

            access_token = create_access_token(user.id)

        return {
            "access_token": access_token,
            "refresh_token": new_token,
            "token_type": "bearer",
        }
def revoke_session_family(token: str) -> bool:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        with db.begin():
            record = db.scalar(
                select(RefreshToken)
                .where(RefreshToken.token_hash == token_hash)
                .with_for_update()
            )

            if record is None:
                return False

            db.query(RefreshToken).filter(
                RefreshToken.family_id == record.family_id,
                RefreshToken.revoked_at.is_(None),
            ).update(
                {RefreshToken.revoked_at: now},
                synchronize_session=False,
            )

        return True