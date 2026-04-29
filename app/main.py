from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import recommandations, categorisation, chatbot

app = FastAPI(
    title="Marketplace IA Service",
    description="Microservice Python pour les fonctionnalités IA",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(recommandations.router, prefix="/api/recommandations", tags=["Recommandations"])
app.include_router(categorisation.router, prefix="/api/categorisation", tags=["Catégorisation"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["Chatbot"])

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "ia-service"}