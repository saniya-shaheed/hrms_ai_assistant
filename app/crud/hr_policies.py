from sqlalchemy.orm import Session

from app.models.hr_policies import HRPolicies
from app.schema.hr_policies import (
    HRPoliciesCreate,
    HRPoliciesUpdate
)


def create_hr_policy(
    db: Session,
    policy_data: HRPoliciesCreate
):
    policy = HRPolicies(
        policy_code=policy_data.policy_code,
        policy_title=policy_data.policy_title,
        policy_category=policy_data.policy_category,
        description=policy_data.description,
        department_id=policy_data.department_id,
        owner_user_id=policy_data.owner_user_id,
        status=policy_data.status
    )

    db.add(policy)
    db.commit()
    db.refresh(policy)

    return policy


def get_hr_policy_by_id(
    db: Session,
    policy_id: int
):
    return (
        db.query(HRPolicies)
        .filter(HRPolicies.policy_id == policy_id)
        .first()
    )


def get_hr_policies(
    db: Session
):
    return (
        db.query(HRPolicies)
        .order_by(HRPolicies.policy_id)
        .all()
    )


def update_hr_policy(
    db: Session,
    policy_id: int,
    policy_data: HRPoliciesUpdate
):
    policy = (
        db.query(HRPolicies)
        .filter(HRPolicies.policy_id == policy_id)
        .first()
    )

    if not policy:
        return None

    update_data = policy_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(policy, field, value)

    db.commit()
    db.refresh(policy)

    return policy


