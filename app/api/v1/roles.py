from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.core.dependencies.authorization import require_permission, require_role
from app.repositories.roles import get_all_roles

from app.schema.roles import (
    RolesCreate,
    RolesUpdate,
    RolesOut
)
from app.schema.user_roles import (
    UserRolesBase,
    UserRolesOut
)
from app.schema.role_permissions import (
    RolePermissionsBase,
    RolePermissionsOut
)

from app.services.roles_service import assign_roles_service, create_role_service, update_role_service, assign_permission_to_role_service


router = APIRouter(
    prefix="/roles",
    tags=["Roles"]
)


# --------------------------------------------------
# 1. GET ALL ROLES
# GET /roles
# --------------------------------------------------

@router.get("/", response_model=list[RolesOut])
def list_roles(
    current_user=Depends(require_permission("roles.read")), # Accessible for Admin only
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    return get_all_roles(db, skip=skip, limit=limit)


# --------------------------------------------------
# 2. CREATE ROLE
# POST /roles
# --------------------------------------------------

@router.post(
    "/",
    response_model=RolesOut,
    status_code=status.HTTP_201_CREATED
)
def create_role(
    role_data: RolesCreate,
    current_user=Depends(require_permission("roles.create")), # Accessible for Admin only
    db: Session = Depends(get_db)
):
    return create_role_service(db, role_data)


# --------------------------------------------------
# 3. UPDATE ROLE
# PATCH /roles/{role_id}
# --------------------------------------------------

@router.patch(
    "/{role_id}",
    response_model=RolesOut
)
def update_role(
    role_id: int,
    role_data: RolesUpdate,
    current_user=Depends(require_role("Administrator")),
    db: Session = Depends(get_db)
):
    return update_role_service(db, role_data, role_id)

# --------------------------------------------------
# 4. ASSIGN ROLE TO USER
# POST /users/{user_id}/roles
# --------------------------------------------------

@router.post(
    "/{user_id}/roles",
    response_model=UserRolesOut,
    status_code=status.HTTP_201_CREATED
)
def assign_role_to_user(
    user_id: int,
    role_data: UserRolesBase,
    current_user=Depends(require_permission("roles.assign")), # Accessible for Admin only
    db: Session = Depends(get_db)
):
    return assign_roles_service(db, user_id, role_data)

# --------------------------------------------------
# 5. ASSIGN PERMISSION TO ROLE
# POST /roles/{role_id}/permissions
# --------------------------------------------------

@router.post(
    "/{role_id}/permissions",
    response_model=RolePermissionsOut,
    status_code=status.HTTP_201_CREATED
)
def assign_permission_to_role(
    role_id: int,
    permission_data: RolePermissionsBase,
    current_user=Depends(require_permission("permissions.assign")), # Accessible for Admin only
    db: Session = Depends(get_db)
):
    return assign_permission_to_role_service(db, role_id, permission_data)




