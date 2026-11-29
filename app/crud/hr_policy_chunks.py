from sqlalchemy.orm import Session

from app.models.hr_policy_chunks import HRPolicyChunks
from app.schema.hr_policy_chunks import (
    HRPolicyChunksCreate,
    HRPolicyChunksUpdate
)


def create_hr_policy_chunk(
    db: Session,
    chunk_data: HRPolicyChunksCreate
):
    chunk = HRPolicyChunks(
        policy_version_id=chunk_data.policy_version_id,
        chunk_number=chunk_data.chunk_number,
        section_heading=chunk_data.section_heading,
        chunk_text=chunk_data.chunk_text,
        page_number=chunk_data.page_number,
        source_reference=chunk_data.source_reference,
        embedding_model=chunk_data.embedding_model,
        embedding_dimension=chunk_data.embedding_dimension,
        embedding=chunk_data.embedding,
        search_vector=chunk_data.search_vector
    )

    db.add(chunk)
    db.commit()
    db.refresh(chunk)

    return chunk


def get_hr_policy_chunk_by_id(
    db: Session,
    policy_chunk_id: int
):
    return (
        db.query(HRPolicyChunks)
        .filter(
            HRPolicyChunks.policy_chunk_id == policy_chunk_id
        )
        .first()
    )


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


def update_hr_policy_chunk(
    db: Session,
    policy_chunk_id: int,
    chunk_data: HRPolicyChunksUpdate
):
    chunk = (
        db.query(HRPolicyChunks)
        .filter(
            HRPolicyChunks.policy_chunk_id == policy_chunk_id
        )
        .first()
    )

    if not chunk:
        return None

    update_data = chunk_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(chunk, field, value)

    db.commit()
    db.refresh(chunk)

    return chunk