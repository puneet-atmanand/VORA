from pydantic_settings import BaseSettings
from pathlib import Path

# Always resolve .env relative to THIS file, not the process cwd
_ENV_FILE = Path(__file__).parent / ".env"

import os
# Force clear phantom environment variables from Powershell session
for key in ["MONGODB_URI", "MONGODB_DB_NAME", "GOOGLE_API_KEY", "TAVILY_API_KEY", "FRONTEND_URL", "GEMINI_MODEL", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"]:
    if key in os.environ:
        del os.environ[key]

class Settings(BaseSettings):
    # Load explicit values to bypass phantom environment variables
    from dotenv import dotenv_values
    _vals = dotenv_values(str(_ENV_FILE))
    
    # Gemini (Google AI)
    google_api_key: str = _vals.get("GOOGLE_API_KEY", "")
    gemini_model: str = _vals.get("GEMINI_MODEL", "gemini-3.5-flash")

    # Tavily
    tavily_api_key: str = _vals.get("TAVILY_API_KEY", "")

    # Resend (email notifications)
    resend_api_key: str = _vals.get("RESEND_API_KEY", "")

    # Google OAuth
    google_client_id: str = _vals.get("GOOGLE_CLIENT_ID", "")
    google_client_secret: str = _vals.get("GOOGLE_CLIENT_SECRET", "")

    # MongoDB
    mongodb_uri: str = _vals.get("MONGODB_URI", "mongodb://localhost:27017")
    mongodb_db_name: str = _vals.get("MONGODB_DB_NAME", "vora")

    # JWT
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30

    # Redis
    redis_url: str = "redis://localhost:6379"

    # ChromaDB
    chroma_persist_path: str = "./chroma_db"

    # App
    app_env: str = "development"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"

    model_config = {
        "env_file": str(_ENV_FILE),
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }
def get_settings() -> Settings:
    return Settings()


settings = Settings()
