from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.authorization import require_permission
from app.crud.hr_policies import create_hr_policy, get_hr_policy_by_id
from app.schema.hr_policies import HRPoliciesCreate, HRPoliciesOut
from app.schema.hr_policy_versions import HRPolicyVersionsOut, HRPolicyVersionsCreate
from app.crud.hr_policy_versions import create_hr_policy_version


hr_policies_router = APIRouter(
    prefix="/hr-policies",
    tags=["HR Policies"]
)


@hr_policies_router.post(
    "",
    response_model=HRPoliciesOut,
    status_code=status.HTTP_201_CREATED
)
def create_hr_policy_endpoint(
    policy_data: HRPoliciesCreate,
    current_user=Depends(
        require_permission("policy.create")
    ),
    db: Session = Depends(get_db)
):
    policy_data.owner_user_id = current_user.user_id

    return create_hr_policy(
        db=db,
        policy_data=policy_data
    )

@hr_policies_router.post(
    "/{policy_id}/versions",
    response_model=HRPolicyVersionsOut,
    status_code=status.HTTP_201_CREATED
)
def create_hr_policy_version_endpoint(
    policy_id: int,
    version_data: HRPolicyVersionsCreate,
    current_user=Depends(
        require_permission("policy.create")
    ),
    db: Session = Depends(get_db)
):
    policy = get_hr_policy_by_id(db, policy_id)

    if not policy:
        raise HTTPException(
            status_code=404,
            detail="HR policy not found"
        )

    return create_hr_policy_version(
        db=db,
        policy_id=policy_id,
        version_data=version_data,
        current_user=current_user
    )