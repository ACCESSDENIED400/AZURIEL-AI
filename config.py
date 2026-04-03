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
    AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama")  # "ollama" or "groq"
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
    MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))  # 10MB
