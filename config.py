import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    TURSO_DB_URL = os.getenv("TURSO_DB_URL", "file:data/azuriel.db")
    TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")
    SECRET_KEY = os.getenv("SECRET_KEY", "azuriel-ai-secret-key-change-me")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama-3.3-70b-versatile")
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))
    PROJECTS_DIR = os.getenv("PROJECTS_DIR", "projects")
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
