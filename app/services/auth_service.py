from typing import cast
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.security import hash_password, verify_password
from app.models.users import Users
from app.repositories.users import get_user_by_id, get_user_roles, update_user_password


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

