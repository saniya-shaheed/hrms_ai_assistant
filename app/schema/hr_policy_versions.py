from datetime import date, datetime

from pydantic import BaseModel


class HRPolicyVersionsBase(BaseModel):
    policy_id : int
    version_number : int
    version_label : str | None = None
    status : str = "draft" 
    effective_from : date | None = None
    effective_to : date | None = None
    published_at : datetime | None = None
    source_file_name : str | None = None
    source_reference : str | None = None
    change_summary : str | None = None
    created_by_user_id : int | None = None

class HRPolicyVersionsCreate(BaseModel):
    # policy_id : int
    version_number: int
    version_label: str | None = None
    status: str = "draft"
    effective_from: date | None = None
    effective_to: date | None = None
    source_file_name: str | None = None
    source_reference: str | None = None
    change_summary: str | None = None

class HRPolicyVersionStatusUpdate(BaseModel):
    status: str

class HRPolicyVersionsOut(HRPolicyVersionsBase):
    policy_version_id : int
    submitted_at: datetime
    approved_by_user_id : int | None = None
    approved_at : datetime | None = None
    created_at  : datetime
    updated_at : datetime





