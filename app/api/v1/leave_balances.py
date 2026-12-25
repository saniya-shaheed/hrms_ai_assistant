from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.core.dependencies.authorization import require_permission

from app.repositories.leave_balances import (
    get_balances_by_employee,
)


from app.schema.leave_balances_trasactions import (
    LeaveBalancesCreate,
    LeaveBalancesOut,
    LeaveBalanceAdjustment,
    LeaveBalanceAdjustmentOut
)
from app.services.leave_service import create_leave_balance_service, get_leave_balance_by_employee_service, update_leave_balance_service


router = APIRouter(
    prefix="/leave/balances",
    tags=["Leave Balances"]
)


# --------------------------------------------------
# 1. GET OWN LEAVE BALANCES
# GET /leave/balances/me
# --------------------------------------------------

@router.get(
    "/me",
    response_model=list[LeaveBalancesOut]
)
def get_my_leave_balances(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    balance_year: int | None = Query(default=None, ge=2000, le=2100)
):
    return get_balances_by_employee(
        db,
        current_user.employee_id,
        balance_year=balance_year
    )


# --------------------------------------------------
# 2. GET AN EMPLOYEE'S LEAVE BALANCES # hr, manager
# GET /leave/balances/employee/{employee_id}
# --------------------------------------------------

@router.get(
    "/employee/{employee_id}",
    response_model=list[LeaveBalancesOut]
)
def get_employee_leave_balances(
    employee_id: int,
    current_user=Depends(get_current_user),# Accessible by HR and for manager their direct reports
        
    db: Session = Depends(get_db),
    balance_year: int | None = Query(default=None, ge=2000, le=2100)
):
    return get_leave_balance_by_employee_service(db, employee_id, current_user=current_user, balance_year=balance_year)

# --------------------------------------------------
# 4. CREATE LEAVE BALANCE
# POST /leave/balances
# --------------------------------------------------
@router.post(
        "/",
        response_model=LeaveBalancesOut)
def create_leave_balance(
    balance_data: LeaveBalancesCreate,
    current_user=Depends(require_permission("leave.balance.create")),# Accessible by HR and Admin
    db: Session = Depends(get_db)):
    return create_leave_balance_service(db, balance_data) # type: ignore

# --------------------------------------------------
# 4. ADJUST LEAVE BALANCE #admin
# PATCH /leave/balances/{balance_id}
# --------------------------------------------------

@router.patch(
    "/{balance_id}",
    response_model=LeaveBalanceAdjustmentOut
)
def update_leave_balance(
    balance_id: int,
    adjustment_data: LeaveBalanceAdjustment,
    current_user=Depends(
        require_permission("leave.balance.adjust")
    ),
    db: Session = Depends(get_db)
):
    return update_leave_balance_service(db, balance_id=balance_id, adjustment_data=adjustment_data, current_user=current_user)