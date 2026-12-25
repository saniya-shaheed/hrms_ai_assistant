from fastapi import (
    APIRouter,
    Depends,
    Query,
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.schema.leave_requests import LeaveRequestsOut
from app.schema.leave_approvals import (
    LeaveDecisionRequest,
    LeaveApprovalsOut
)
from app.services.leave_service import get_pending_leave_requests_service, decide_leave_request_service

pending_router = APIRouter(
    prefix="/leave/approvals",
    tags=["Leave Approvals"]
)

decision_router = APIRouter(
    prefix="/leave/requests",
    tags=["Leave Approvals"]
)

# --------------------------------------------------
# 1. GET PENDING APPROVALS
# GET /leave/approvals/pending
# --------------------------------------------------

@pending_router.get(
    "/pending",
    response_model=list[LeaveRequestsOut]
)
def get_pending_approvals(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):

    return get_pending_leave_requests_service(db, current_user, skip, limit)

# --------------------------------------------------
# 2. APPROVE OR REJECT A LEAVE REQUEST
# POST /leave/requests/{request_id}/decision
# --------------------------------------------------

@decision_router.post(
    "/{request_id}/decision",
    response_model=LeaveApprovalsOut
)
def decide_leave_request(
    request_id: int,
    decision_data: LeaveDecisionRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return decide_leave_request_service(
        db=db,
        current_user=current_user,
        request_id=request_id,
        decision=decision_data.decision,
        remarks=decision_data.comments
    )