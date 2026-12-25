from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db

from app.core.dependencies.authorization import get_current_user
from app.core.dependencies.authorization import require_permission

from app.repositories.timesheets import (
    get_employee_timesheets,
)

from app.schema.timesheets import (
    TimesheetCreate,
    TimesheetOut
)

from app.schema.timesheet_entries import (
    TimesheetEntryCreate,
    TimesheetEntryOut
)

from app.schema.timesheet_approvals import (
    TimesheetDecisionRequest,
    TimesheetApprovalOut
)
from app.services.timesheet_service import add_timesheet_entry_service, create_timesheet_service, decide_timesheet_service, get_timesheet_details_service, submit_timesheet_service


router = APIRouter(
    prefix="/timesheets",
    tags=["Timesheets"]
)


# --------------------------------------------------
# 1. CREATE WEEKLY TIMESHEET
# POST /timesheets
# --------------------------------------------------

@router.post(
    "",
    response_model=TimesheetOut,
    status_code=status.HTTP_201_CREATED
)
def create_timesheet(
    timesheet_data: TimesheetCreate,
    current_user=Depends(
        require_permission("timesheet.submit")
    ),
    db: Session = Depends(get_db)
):

    return create_timesheet_service(db, current_user, timesheet_data)

# --------------------------------------------------
# 2. GET OWN TIMESHEETS
# GET /timesheets/me
# --------------------------------------------------

@router.get(
    "/me",
    response_model=list[TimesheetOut]
)
def get_my_timesheets(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):

    return get_employee_timesheets(
        db,
        current_user.employee_id,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 3. GET TIMESHEET BY ID
# GET /timesheets/{timesheet_id}
# --------------------------------------------------

@router.get(
    "/{timesheet_id}",
    response_model=TimesheetOut
)
def get_timesheet_details(
    timesheet_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return get_timesheet_details_service(db, timesheet_id, current_user)


# --------------------------------------------------
# 4. ADD TIMESHEET ENTRY
# POST /timesheets/{timesheet_id}/entries
# --------------------------------------------------

@router.post(
    "/{timesheet_id}/entries",
    response_model=TimesheetEntryOut,
    status_code=status.HTTP_201_CREATED
)
def add_timesheet_entry(
    timesheet_id: int,
    entry_data: TimesheetEntryCreate,
    current_user=Depends(
        require_permission("timesheet.submit")
    ),
    db: Session = Depends(get_db)
):

    return add_timesheet_entry_service(db, timesheet_id, current_user, entry_data)

# --------------------------------------------------
# 5. SUBMIT TIMESHEET
# POST /timesheets/{timesheet_id}/submit
# --------------------------------------------------

@router.post(
    "/{timesheet_id}/submit",
    response_model=TimesheetOut
)
def submit_timesheet(
    timesheet_id: int,
    current_user=Depends(
        require_permission("timesheet.submit")
    ),
    db: Session = Depends(get_db)
):

    return submit_timesheet_service(db, timesheet_id, current_user)


# --------------------------------------------------
# 6. MANAGER APPROVES OR REJECTS TIMESHEET
# POST /timesheets/{timesheet_id}/decision
# --------------------------------------------------

@router.post(
    "/{timesheet_id}/decision",
    response_model=TimesheetApprovalOut
)
def decide_timesheet(
    timesheet_id: int,
    decision_data: TimesheetDecisionRequest,
    current_user=Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):
    return decide_timesheet_service(db, timesheet_id, current_user, decision_data)