from typing import cast
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.security import create_access_token, hash_password, verify_password, decode_token
from app.models.users import Users
from app.repositories.audit_logs import is_token_revoked, revoke_token
from app.repositories.users import get_user_by_id, get_user_roles, update_user_password

def refresh_access_token_service(
    db: Session,
    refresh_token: str
):

    # 1. Decode and validate refresh token
    payload = decode_token(
        refresh_token
    )

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token"
        )

    user_id = int(payload["sub"])
    jti = payload["jti"]

    try:
        # 2. Check whether token has been revoked
        if is_token_revoked(db, jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked"
            )

        # 3. Retrieve user
        user = get_user_by_id(db, user_id)

        if not user or not user.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )

        # 4. Generate new access token
        new_access_token = create_access_token(
            user.user_id # type: ignore
        )

        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

    except Exception:
        db.rollback()
        raise

def get_current_user_details(db: Session, user: Users):
    employee = user.employee

    roles = get_user_roles(db, cast(int, user.user_id))

    return {
        "user_id": user.user_id,
        "employee_id": user.employee_id,
        "employee_code": employee.employee_code,
        "employee_name": employee.employee_name,
        "email": employee.email,
        "is_active": user.is_active,
        "roles": [role.role_name for role in roles]
    }

def change_own_password(
    db: Session,
    user: Users,
    current_password: str,
    new_password: str
):
    try:
        # Verify current password
        if not verify_password(
            current_password,
            cast(str, user.password_hash)
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )

        # Prevent reusing the same password
        if verify_password(new_password, cast(str, user.password_hash)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from current password"
            )

        # Hash new password
        password_hash = hash_password(new_password)

        # Update password
        update_user_password(db, user, password_hash)

        db.commit()

        return {"message": "Password changed successfully"}

    except Exception:
        db.rollback()
        raise

def admin_reset_password(
    db: Session,
    user_id: int,
    new_password: str
):
    try:
        # Find target user
        user = get_user_by_id(db, user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Hash new password
        password_hash = hash_password(new_password)

        # Update password
        update_user_password(db, user, password_hash)

        db.commit()

        return {"message": "User password reset successfully"}

    except Exception:
        db.rollback()
        raise

def logout_user(
    db: Session,
    user: Users,
    access_token: str,
    refresh_token: str
):

    # 1. Validate access token
    access_payload = decode_token(
        access_token
    )

    if not access_payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )

    if access_payload.get("type") != "access":
        raise HTTPException(
            status_code=401,
            detail="Invalid access token"
        )

    # 2. Validate refresh token
    refresh_payload = decode_token(
        refresh_token
    )

    if not refresh_payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    # 3. Ensure both tokens belong to the authenticated user
    if (
        int(access_payload["sub"]) != user.user_id
        or int(refresh_payload["sub"]) != user.user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token does not belong to authenticated user"
        )

    try:
        # 4. Revoke access token
        revoke_token(
            db=db,
            actor_user_id=user.user_id, # type: ignore
            jti=access_payload["jti"],
            token_type="access"
        )

        # 5. Revoke refresh token
        revoke_token(
            db=db,
            actor_user_id=user.user_id, # type: ignore
            jti=refresh_payload["jti"],
            token_type="refresh"
        )

        db.commit()

        return None

    except Exception:
        db.rollback()
        raise

