from datetime import datetime

from sqlalchemy.orm import Session

from app.models.hr_policy_versions import HRPolicyVersions
from app.schema.hr_policy_versions import (
    HRPolicyVersionsCreate,
    HRPolicyVersionsUpdate
)


def create_hr_policy_version(
    db: Session,
    policy_id: int,
    version_data,
    current_user
):
    try:
        policy_version = HRPolicyVersions(
            policy_id=policy_id,
            created_by_user_id=current_user.user_id,
            **version_data.model_dump()            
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


def get_hr_policy_versions(
    db: Session,
    policy_id: int | None = None
):
    query = db.query(HRPolicyVersions)

    if policy_id is not None:
        query = query.filter(
            HRPolicyVersions.policy_id == policy_id
        )

    return (
        query
        .order_by(HRPolicyVersions.version_number)
        .all()
    )


def update_hr_policy_version(
    db: Session,
    policy_version_id: int,
    version_data: HRPolicyVersionsUpdate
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

    update_data = version_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(policy_version, field, value)

    db.commit()
    db.refresh(policy_version)

    return policy_version

def update_hr_policy_version_status(
    db: Session,
    policy_version_id: int,
    status: str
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

    policy_version.status = status

    if status == "published":
        policy_version.published_at = datetime.utcnow()
    else:
        policy_version.published_at = None

    db.commit()
    db.refresh(policy_version)

    return policy_version