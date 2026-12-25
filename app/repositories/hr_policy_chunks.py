from sqlalchemy.orm import Session

from app.models.hr_policy_chunks import HRPolicyChunks

def get_hr_policy_chunk_by_version(
    db: Session,
    policy_version_id: int | None = None
):
    query = db.query(HRPolicyChunks)

    if policy_version_id is not None:
        query = query.filter(
            HRPolicyChunks.policy_version_id == policy_version_id
        )

    return (
        query
        .order_by(HRPolicyChunks.chunk_number)
        .all()
    )


