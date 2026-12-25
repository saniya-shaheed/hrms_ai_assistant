from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token : str
    token_type: str = "bearer"
    
class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


class ResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8)


class PasswordOperationResponse(BaseModel):
    message: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

class AuditLogsBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    audit_log_id: int
    actor_user_id: int
    action: str
    entity_type: str
    entity_id: str
    details: dict[str, Any]
    created_at: datetime
