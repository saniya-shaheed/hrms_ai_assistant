from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import require_permission

from app.repositories.leave_entitlement_rules import get_all_entitlement_rules
from app.schema.leave_entitlement_rules import (
    LeaveEntitlementRulesCreate,
    LeaveEntitlementRulesUpdate,
    LeaveEntitlementRulesOut
)
from app.services.leave_service import create_leave_entitlement_rule_service, update_entitlement_rule_service


router = APIRouter(
    prefix="/leave/entitlements",
    tags=["Leave Entitlements"]
)


# --------------------------------------------------
# 1. GET ALL ENTITLEMENT RULES
# GET /leave/entitlements
# --------------------------------------------------

@router.get(
    "",
    response_model=list[LeaveEntitlementRulesOut]
)
def list_entitlement_rules(
    current_user=Depends(
        require_permission("leave.entitlement.read") # Accessible for HR and Admin only
    ),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    return get_all_entitlement_rules(
        db,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 2. CREATE ENTITLEMENT RULE
# POST /leave/entitlements
# --------------------------------------------------

@router.post(
    "",
    response_model=LeaveEntitlementRulesOut,
    status_code=status.HTTP_201_CREATED
)
def create_entitlement_rule(
    rule_data: LeaveEntitlementRulesCreate,
    current_user=Depends(
        require_permission("leave.entitlement.create") # Accessible for HR and Admin only
    ),
    db: Session = Depends(get_db)
):
    

        return create_leave_entitlement_rule_service(
            db,
            rule_data
        )



# --------------------------------------------------
# 3. UPDATE ENTITLEMENT RULE
# PATCH /leave/entitlements/{id}
# --------------------------------------------------

@router.patch(
    "/{entitlement_rule_id}",
    response_model=LeaveEntitlementRulesOut
)
def update_entitlement_rule(
    entitlement_rule_id: int,
    rule_data: LeaveEntitlementRulesUpdate,
    current_user=Depends(
        require_permission("leave.entitlement.update")
    ),
    db: Session = Depends(get_db)
):
      return update_entitlement_rule_service(db, entitlement_rule_id, rule_data)