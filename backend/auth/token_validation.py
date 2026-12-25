import jwt

from backend.auth.tokens import JWT_SECRET_KEY, JWT_ALGORITHM


def decode_access_token(token: str) -> int:
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["exp", "sub", "iat"]},
    )

    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")

    user_id = payload.get("sub")

    if not user_id or not user_id.isdigit():
        raise jwt.InvalidTokenError("Invalid subject")

    return int(user_id)