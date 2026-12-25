from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.models.users import Users
from app.schema.ai_chat import AIChatRequest, AIChatResponse
from app.services.chat_service import chat_service


router = APIRouter(
    prefix="/chat",
    tags=["AI Chat"]
)


@router.post(
    "",
    response_model=AIChatResponse,
    status_code=status.HTTP_200_OK
)
def chat(
    request: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return chat_service(db, request, current_user)