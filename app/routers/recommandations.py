from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.recommandation_service import RecommandationService
from typing import List, Optional
import uuid

router = APIRouter()

@router.get("/utilisateur/{user_id}")
def recommandations_utilisateur(
    user_id: str,
    limit: int = Query(default=10, le=50),
    db: Session = Depends(get_db)
):
    service = RecommandationService(db)
    return service.recommander_pour_utilisateur(user_id, limit)

@router.get("/annonce/{annonce_id}")
def recommandations_similaires(
    annonce_id: str,
    limit: int = Query(default=6, le=20),
    db: Session = Depends(get_db)
):
    service = RecommandationService(db)
    return service.annonces_similaires(annonce_id, limit)

@router.post("/interaction")
def enregistrer_interaction(
    user_id: str,
    annonce_id: str,
    type_interaction: str,
    db: Session = Depends(get_db)
):
    service = RecommandationService(db)
    return service.enregistrer_interaction(user_id, annonce_id, type_interaction)