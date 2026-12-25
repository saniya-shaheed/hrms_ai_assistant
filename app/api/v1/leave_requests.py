from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.core.dependencies.authorization import (
    require_permission
)

from app.repositories.leave_requests import (
    get_employee_leave_requests,
)
from app.schema.leave_requests import (
    LeaveRequestsCreate,
    LeaveRequestsOut
)
from app.services.leave_service import create_leave_request_service, get_leave_request_details_service


router = APIRouter(
    prefix="/leave/requests",
    tags=["Leave Requests"]
)


# --------------------------------------------------
# 1. CREATE LEAVE REQUEST
# POST /leave/requests
# --------------------------------------------------

@router.post(
    "",
    response_model=LeaveRequestsOut,
    status_code=status.HTTP_201_CREATED
)
def create_leave_request(
    request_data: LeaveRequestsCreate,
    current_user=Depends(
        require_permission("leave.create") # ONLY FOR ROLE EMPLOYEE
    ),
    db: Session = Depends(get_db)
):
    return create_leave_request_service(db, current_user=current_user, request_data=request_data)

# --------------------------------------------------
# 2. GET OWN LEAVE REQUESTS
# GET /leave/requests/me
# --------------------------------------------------

@router.get(
    "/me",
    response_model=list[LeaveRequestsOut]
)
def get_my_leave_requests(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):

    return get_employee_leave_requests(
        db,
        current_user.employee_id,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 3. GET LEAVE REQUEST BY ID
# GET /leave/requests/{request_id}
# --------------------------------------------------

@router.get(
    "/{request_id}",
    response_model=LeaveRequestsOut
)
def get_leave_request_details(
    request_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return get_leave_request_details_service(db, request_id, current_user)