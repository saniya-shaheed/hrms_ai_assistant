from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.users import Users
from app.repositories.employees import get_employee_by_id
from app.repositories.users import create_user_record, get_user_by_employee_id, get_user_by_id, update_user_record
from app.schema.users import UserCreate, UserStatusUpdate, UserUpdate

def create_user_service(db: Session, user_data: UserCreate):

    # Check whether employee exists
    employee = get_employee_by_id(
        db,
        user_data.employee_id
    )

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    # An active account cannot belong to an inactive employee
    if employee.is_active is False and user_data.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create an active account for an inactive employee"
        )

    # Check whether employee already has a login account
    existing_user = get_user_by_employee_id(
        db,
        user_data.employee_id
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee already has a user account"
        )

    # Hash the password before storing it
    password_hash = hash_password(user_data.password)

    user_record = {
        "employee_id": user_data.employee_id,
        "password_hash": password_hash,
        "is_active": user_data.is_active
    }

    try:
        return create_user_record(db, user_record)

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User account conflicts with existing records: {e}"
        )

def update_user_service(db: Session, user_id: int, user_data: UserUpdate):

    user = get_user_by_id(db, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    update_data = user_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    if "employee_id" in update_data:

        new_employee_id = update_data["employee_id"]

        if new_employee_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Employee ID cannot be null"
            )

        employee = get_employee_by_id(
            db,
            new_employee_id
        )

        if employee is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee not found"
            )

        # Prevent two user accounts linking to the same employee
        existing_user = get_user_by_employee_id(db, new_employee_id)

        if existing_user is not None and existing_user.user_id != user_id: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee already has a user account"
            )

        if bool(employee.is_active) is False and bool(user.is_active):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot link an active account to an inactive employee"
            )


    try:
        return update_user_record(
            db,
            user,
            update_data
        )

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User update conflicts with existing records:{e}"
        )

def update_user_status_service(db: Session, user_id: int, status_data: UserStatusUpdate, current_user: Users):
   
    user = get_user_by_id(db, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Prevent administrator from accidentally deactivating their own account
    if (
        current_user.user_id == user_id
        and status_data.is_active is False
    ): # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account"
        )

    # Prevent activation of an account linked to an inactive employee
    if status_data.is_active:
        employee = get_employee_by_id(
            db,
            user.employee_id # type: ignore
        )

        if employee is None or not employee.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot activate an account linked to an inactive employee"
            )

    try:
        return update_user_record(
            db,
            user,
            {"is_active": status_data.is_active}
        )

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Unable to update user status:{e}"
        )