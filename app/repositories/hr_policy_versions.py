from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.hr_policy_versions import HRPolicyVersions
from app.repositories.hr_policies import get_hr_policy_by_id
from app.schema.hr_policy_versions import (
    HRPolicyVersionsUpdate
)


def create_hr_policy_version(
    db: Session,
    policy_id: int,
    version_data,
    current_user
):
    try:
        policy = get_hr_policy_by_id(db, policy_id)
        
        if not policy:
            raise HTTPException(
                status_code=404,
                detail="HR policy not found"
            )

        if version_data.effective_to is not None:
            if version_data.effective_from > version_data.effective_to :
                raise HTTPException(
                    status_code=400,
                    detail="Effective from date must be lesser than effective to date"
                )

        policy_version = HRPolicyVersions(
            policy_id=policy_id,
            created_by_user_id=current_user.user_id,
            **version_data.model_dump(),
            submitted_at=datetime.now()            
        )

        db.add(policy_version)
        db.commit()
        db.refresh(policy_version)

        return policy_version
    except Exception as e:
        db.rollback()
        raise e


def get_hr_policy_version_by_id(
    db: Session,
    policy_version_id: int
):
    return (
        db.query(HRPolicyVersions)
        .filter(
            HRPolicyVersions.policy_version_id == policy_version_id
        )
        .first()
    )


def update_hr_policy_version_status(
    db: Session,
    policy_version_id: int,
    status: str,
    approved_by_user_id: int
):
    policy_version = (
        db.query(HRPolicyVersions)
        .filter(
            HRPolicyVersions.policy_version_id == policy_version_id
        )
        .first()
    )

    if not policy_version:
        return None

    policy_version.status = status # type: ignore

    if status == "published":
        policy_version.published_at = datetime.utcnow() # type: ignore
        policy_version.approved_by_user_id=approved_by_user_id # type: ignore
        policy_version.approved_at=datetime.now() # type: ignore
    else:
        policy_version.published_at = None # type: ignore
        policy_version.approved_by_user_id=None # type: ignore
        policy_version.approved_at=None # type: ignore

    db.commit()
    db.refresh(policy_version)

    return policy_version