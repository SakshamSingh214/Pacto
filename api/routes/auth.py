from fastapi import APIRouter, HTTPException, status,Response,Cookie
from models.auth import RegisterModel, UserResponseModel,LoginModel
from backend.auth.registration import register_user
from backend.auth.login import login_user
from backend.auth.sessions import refresh_session,revoke_session_family
from backend.auth.dependencies import get_current_organization_membership
from database.orm.organization_membership import OrganizationMembership
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponseModel,
    status_code=status.HTTP_201_CREATED,
)
def register(user: RegisterModel):
    result = register_user(user.email, user.password)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    return result
@router.post("/login")
def login(credentials: LoginModel, response: Response):
    result = login_user(credentials.email, credentials.password)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    response.set_cookie(
        key="refresh_token",
        value=result.pop("refresh_token"),
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/auth",
    )

    return result
@router.post("/refresh")
def refresh_access_token(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )

    result = refresh_session(refresh_token)

    if result is None or result.get("status") == "replay_detected":
        response.delete_cookie(
            key="refresh_token",
            path="/auth",
            httponly=True,
            secure=False,
            samesite="lax",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    response.set_cookie(
        key="refresh_token",
        value=result.pop("refresh_token"),
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/auth",
    )
    return result
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
):
    if refresh_token:
        revoke_session_family(refresh_token)

    response.delete_cookie(
        key="refresh_token",
        path="/auth",
        httponly=True,
        secure=False,
        samesite="lax",
    )