from fastapi import APIRouter
from pydantic import BaseModel
from app.services.categorisation_service import CategorisationService

router = APIRouter()
service = CategorisationService()

class AnnonceTexte(BaseModel):
    titre: str
    description: str

@router.post("/categorie")
def predire_categorie(annonce: AnnonceTexte):
    return service.predire_categorie(annonce.titre, annonce.description)

@router.post("/tags")
def generer_tags(annonce: AnnonceTexte):
    return service.generer_tags(annonce.titre, annonce.description)