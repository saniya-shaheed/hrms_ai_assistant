from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.core.dependencies.authorization import require_permission
from app.repositories.leave_types import (
    get_all_active_leave_types
)

from app.schema.leave_types import (
    LeaveTypesCreate,
    LeaveTypesUpdate,
    LeaveTypesOut
)
from app.services.leave_service import create_leave_type_service, update_leave_type_service


router = APIRouter(
    prefix="/leave/types",
    tags=["Leave Types"]
)


# --------------------------------------------------
# 1. GET ALL ACTIVE LEAVE TYPES
# GET /leave/types
# --------------------------------------------------

@router.get(
    "",
    response_model=list[LeaveTypesOut]
)
def list_leave_types(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    return get_all_active_leave_types(
        db,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 2. CREATE LEAVE TYPE
# POST /leave/types
# --------------------------------------------------

@router.post(
    "",
    response_model=LeaveTypesOut,
    status_code=status.HTTP_201_CREATED
)
def create_leave_type(
    leave_type_data: LeaveTypesCreate,
    current_user=Depends(
        require_permission("leave.type.create")  # Accessible only for HR and Admin
    ),
    db: Session = Depends(get_db)
):
    return create_leave_type_service(db, leave_type_data)


# --------------------------------------------------
# 3. UPDATE LEAVE TYPE
# PATCH /leave/types/{leave_type_id}
# --------------------------------------------------

@router.patch(
    "/{leave_type_id}",
    response_model=LeaveTypesOut
)
def update_leave_type(
    leave_type_id: int,
    leave_type_data: LeaveTypesUpdate,
    current_user=Depends(
        require_permission("leave.type.update") # Accessible only for HR and Admin
    ),
    db: Session = Depends(get_db)
):

    return update_leave_type_service(
        db,
        leave_type_id,
        leave_type_data
    )