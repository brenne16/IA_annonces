from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db
from app.services.chatbot_service import ChatbotService
from typing import Optional

router = APIRouter()

class MessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None

@router.post("/message")
def envoyer_message(
    request: MessageRequest,
    db: Session = Depends(get_db)
):
    service = ChatbotService(db)
    return service.traiter_message(
        request.message,
        request.session_id,
        request.user_id
    )

@router.get("/session/{session_id}")
def get_historique(session_id: str, db: Session = Depends(get_db)):
    service = ChatbotService(db)
    return service.get_historique(session_id)