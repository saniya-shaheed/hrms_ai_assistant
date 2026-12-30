from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.dependencies.authorization import bearer_scheme, get_current_user
from app.database import get_db
from app.models.users import Users
from app.repositories.users import get_user_by_email
from app.schema.auth import ChangePasswordRequest, LoginRequest, LogoutRequest, PasswordOperationResponse, RefreshTokenRequest, RefreshTokenResponse, TokenResponse
from app.core.security import create_refresh_token, verify_password, create_access_token
from app.schema.users import CurrentUserResponse
from app.services.auth_service import get_current_user_details, change_own_password, logout_user, refresh_access_token_service


router = APIRouter(prefix="/auth", tags=["Authentication"])

# --------------------------------------------------
# 1. User Authentication (Login)
# POST /auth/login
# --------------------------------------------------

@router.post("/login", response_model=TokenResponse)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = get_user_by_email(db, login_data.email)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        login_data.password,
        user.password_hash # type: ignore
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active: # type: ignore
        raise HTTPException(
            status_code=403,
            detail="User account is inactive"
        )

    access_token = create_access_token(user.user_id) # type: ignore
    refresh_token = create_refresh_token(user.user_id) # type: ignore

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token

    )

# --------------------------------------------------
# 2. Get current user's details and roles
# POST /auth/me
# --------------------------------------------------
@router.get("/me", response_model=CurrentUserResponse)
def get_me(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return get_current_user_details(db, current_user)

# --------------------------------------------------
# 3. Change current user's password
# POST /auth/change-password
# --------------------------------------------------
@router.post(
    "/change-password",
    response_model=PasswordOperationResponse
)
def change_password(
    data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return change_own_password(
        db=db,
        user=current_user,
        current_password=data.current_password,
        new_password=data.new_password
    )

# --------------------------------------------------
# 4. Refresh current user's account
# POST /auth/refresh
# --------------------------------------------------

@router.post(
    "/refresh",
    response_model=RefreshTokenResponse
)
def refresh_token(
    data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):

    return refresh_access_token_service(
        db=db,
        refresh_token=data.refresh_token
    )

# --------------------------------------------------
# 5. Logout
# POST /auth/logout
# --------------------------------------------------

@router.post(
    "/logout",
    status_code=204
)
def logout(
    data: LogoutRequest,
    response: Response,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):

    logout_user(
        db=db,
        user=current_user,
        access_token=credentials.credentials,
        refresh_token=data.refresh_token
    )

    return Response(status_code=204)