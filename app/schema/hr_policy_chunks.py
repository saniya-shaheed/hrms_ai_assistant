from pydantic import BaseModel, ConfigDict
from datetime import datetime


class HRPolicyChunksBase(BaseModel):
    policy_version_id: int
    chunk_number: int
    section_heading: str | None = None
    chunk_text: str
    page_number: int | None = None
    source_reference: str | None = None


class HRPolicyChunksCreate(HRPolicyChunksBase):
    embedding_model: str | None = None
    embedding_dimension: int | None = None
    embedding: list[float] | None = None
    search_vector: str | None = None



class HRPolicyChunksUpdate(BaseModel):
    chunk_number: int | None = None
    section_heading: str | None = None
    chunk_text: str | None = None
    page_number: int | None = None
    source_reference: str | None = None


class HRPolicyChunksOut(HRPolicyChunksBase):
    model_config = ConfigDict(from_attributes=True)

    policy_chunk_id: int
    created_at: datetime
    updated_at: datetime