from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.dependencies.authorization import get_current_user
from app.database import get_db
from app.models.users import Users
from app.repositories.users import get_user_by_email
from app.schema.auth import ChangePasswordRequest, LoginRequest, PasswordOperationResponse, TokenResponse
from app.core.security import verify_password, create_access_token
from app.schema.users import CurrentUserResponse
from app.services.auth_service import get_current_user_details, change_own_password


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

    return TokenResponse(
        access_token=access_token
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
