from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies.authorization import require_permission
from app.repositories.hr_policies import create_hr_policy
from app.schema.hr_policies import HRPoliciesCreate, HRPoliciesOut
from app.schema.hr_policy_versions import HRPolicyVersionStatusUpdate, HRPolicyVersionsOut, HRPolicyVersionsCreate
from app.repositories.hr_policy_versions import create_hr_policy_version
from fastapi import UploadFile, File

from app.services.hr_policies_service import (
    change_policy_version_status
)

from app.services.hr_policy_version_service import process_hr_policy_document_service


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
        require_permission("policy.create") # HR and Admin can only create policy
    ),
    db: Session = Depends(get_db)
):

    return create_hr_policy(
        db=db,
        policy_data=policy_data,
        owner_user_id = current_user.user_id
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
        require_permission("policy.create") # only for HR and Admin
    ),
    db: Session = Depends(get_db)
):

    return create_hr_policy_version(
        db=db,
        policy_id=policy_id,
        version_data=version_data, # type: ignore
        current_user=current_user
    )

@hr_policies_router.post(
    "/versions/{policy_version_id}/process",
    status_code=status.HTTP_200_OK
)
def process_hr_policy_document(
    policy_version_id: int,
    file: UploadFile = File(...),
    current_user=Depends(
        require_permission("policy.process")
    ),
    db: Session = Depends(get_db)
):
    return process_hr_policy_document_service(db=db, policy_version_id=policy_version_id, file=file) 

@hr_policies_router.patch(
    "/versions/{policy_version_id}/status",
    response_model=HRPolicyVersionsOut,
)
def change_policy_version_status_endpoint(
    policy_version_id: int,
    status_data: HRPolicyVersionStatusUpdate,
    current_user=Depends(require_permission("policy.process")),
    db: Session = Depends(get_db)
):
    return change_policy_version_status(
        db=db,
        policy_version_id=policy_version_id,
        status=status_data.status,
        approved_by_user_id=current_user.user_id
    )
