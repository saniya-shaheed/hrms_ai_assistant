from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.repositories.permissions import get_permission_by_id
from app.repositories.role_permissions import create_role_permission_assignment, get_role_permission_assignment
from app.repositories.roles import create_role_record, get_role_by_id, get_role_by_name, update_role_record, get_user_role_assignment, create_user_role_assignment
from app.repositories.users import get_user_by_id
from app.schema.role_permissions import RolePermissionsBase
from app.schema.roles import RolesCreate, RolesUpdate
from app.schema.user_roles import UserRolesBase


def create_role_service(db: Session, role_data: RolesCreate):
    try:
        existing_role = get_role_by_name(
            db,
            role_data.role_name
        )
        
        if existing_role:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Role name already exists"
            )
        
        return create_role_record(
            db,
            role_data.model_dump()
            )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Role conflicts with existing records: {e}"
        )

def update_role_service(db: Session, role_data: RolesUpdate, role_id: int):
    try:
        role = get_role_by_id(db, role_id)
        
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        update_data = role_data.model_dump(
                exclude_unset=True
            )
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
        
        if "role_name" in update_data:
            if update_data["role_name"] is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Role name cannot be null"
                )

            existing_role = get_role_by_name(
                db,
                update_data["role_name"],
                exclude_role_id=role_id
            )
        
            if existing_role:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Role name already exists"
                )
        return update_role_record(
            db,
            role,
            update_data
        )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Role update conflicts with existing records: {e}"
        )

def assign_roles_service(db: Session, user_id: int, role_data: UserRolesBase):
    try:
        user = get_user_by_id(db, user_id)
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        role = get_role_by_id(db, role_data.role_id)
        
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        existing_assignment = get_user_role_assignment(
            db,
            user_id,
            role_data.role_id
        )
        
        if existing_assignment:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This role is already assigned to the user"
            )
        return create_user_role_assignment(
            db,
            user_id,
            role_data.role_id
        )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Role assignment conflicts with existing records: {e}"
        )

def assign_permission_to_role_service(db: Session,role_id: int, permission_data: RolePermissionsBase):
    try:
        role = get_role_by_id(db, role_id)
    
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
    
        permission = get_permission_by_id(
            db,
            permission_data.permission_id
        )
    
        if permission is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Permission not found"
            )
    
        existing_assignment = get_role_permission_assignment(
            db,
            role_id,
            permission_data.permission_id
        )
    
        if existing_assignment:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This permission is already assigned to the role"
            )
    
        return create_role_permission_assignment(
                db,
                role_id,
                permission_data.permission_id
            )
    
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Permission assignment conflicts with existing records: {e}"
        )
    