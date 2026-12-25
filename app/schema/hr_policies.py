from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HRPoliciesBase(BaseModel):
    policy_code : str
    policy_title : str
    policy_category : str
    description : str | None = None
    department_id : int | None = None
    status : str = "active"

class HRPoliciesCreate(HRPoliciesBase):
    pass

class HRPoliciesOut(HRPoliciesBase):
    model_config = ConfigDict(from_attributes=True)
    policy_id : int
    owner_user_id : int
    created_at : datetime
    updated_at : datetime


