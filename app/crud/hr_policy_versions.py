from sqlalchemy.orm import Session

from app.models.hr_policy_versions import HRPolicyVersions
from app.schema.hr_policy_versions import (
    HRPolicyVersionsCreate,
    HRPolicyVersionsUpdate
)


def create_hr_policy_version(
    db: Session,
    policy_id: int,
    version_data: dict,
    current_user: int
):
    try:
        policy_version = HRPolicyVersions(
            policy_id=policy_id,
            version_number=version_data.version_number,
            version_label=version_data.version_label,
            status=version_data.status,
            effective_from=version_data.effective_from,
            effective_to=version_data.effective_to,
            submitted_at=version_data.submitted_at,
            source_file_name=version_data.source_file_name,
            source_reference=version_data.source_reference,
            change_summary=version_data.change_summary,
            created_by_user_id=current_user.user_id
        )

        db.add(policy_version)
        db.commit()
        db.refresh(policy_version)

        return policy_version
    except Exception as e:
        db.rollback()
        raise e


def get_hr_policy_version(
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


