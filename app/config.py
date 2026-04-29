from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/marketplace_db"
    openai_api_key: str = ""
    secret_key: str = "votre-secret"
    ia_host: str = "0.0.0.0"
    ia_port: int = 8000

    class Config:
        env_file = ".env"

settings = Settings()