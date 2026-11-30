from sqlalchemy.orm import Session

from app.models.hr_policies import HRPolicies
from app.models.hr_policy_chunks import HRPolicyChunks
from app.models.hr_policy_versions import HRPolicyVersions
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

def search_hr_policy(
    db: Session,
    query_embedding: list[float],
    policy_category: str | None = None,
    top_k: int = 5
):
    distance = HRPolicyChunks.embedding.cosine_distance(
        query_embedding
    )

    query = (
        db.query(
            HRPolicyChunks,
            HRPolicyVersions,
            HRPolicies,
            distance.label("distance")
        )
        .join(
            HRPolicyVersions,
            HRPolicyChunks.policy_version_id
            == HRPolicyVersions.policy_version_id
        )
        .join(
            HRPolicies,
            HRPolicyVersions.policy_id
            == HRPolicies.policy_id
        )
        .filter(
            HRPolicyVersions.status.in_(["approved", "published"]),
            HRPolicyChunks.embedding.isnot(None)
        )
    )

    if policy_category:
        query = query.filter(
            HRPolicyVersions.policy.has(
                policy_category=policy_category
            )
        )

    results = (
        query
        .order_by(distance)
        .limit(top_k)
        .all()
    )

    return [
        {
            "policy_chunk_id": chunk.policy_chunk_id,
            "policy_version_id": version.policy_version_id,
            "policy_title": policy.policy_title,
            "version_number": version.version_number,
            "policy_status": version.status,
            "section_heading": chunk.section_heading,
            "chunk_text": chunk.chunk_text,
            "page_number": chunk.page_number,
            "similarity": (
                round(1 - distance_value, 4)
                if distance_value is not None
                else None
            )
        }
        for chunk, version, policy, distance_value in results
    ]


