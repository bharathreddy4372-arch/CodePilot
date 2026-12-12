import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "CodePilot AI"
    API_V1_STR: str = "/api"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DATABASE_URL: str = "sqlite:///./codepilot.db"

    # LLM Settings — provider is auto-selected by whichever API key is present unless
    # LLM_PROVIDER pins a specific one ("openai" | "anthropic" | "ollama" | "local" | "auto").
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "auto")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "deepseek-coder")  # Ollama model name
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")

    # Sandbox Settings
    DOCKER_ENABLED: bool = os.getenv("DOCKER_ENABLED", "true").lower() != "false"
    SANDBOX_TIMEOUT: int = 60
    SANDBOX_CPU_LIMIT: float = 1.0
    SANDBOX_MEMORY_LIMIT: str = "512m"
    WORKSPACES_DIR: str = os.path.join(os.path.dirname(__file__), "workspaces")

    ALLOWED_COMMANDS: list[str] = [
        # generic / git / shell utilities
        "git", "mkdir", "touch", "ls", "cat", "echo", "docker", "docker-compose",
        # python
        "python", "python3", "pytest", "pip", "pip3",
        # node / typescript
        "npm", "npx", "node", "yarn", "pnpm",
        # go
        "go",
        # rust
        "cargo", "rustc",
        # java / kotlin
        "mvn", "gradle", "java", "javac", "kotlinc",
        # c# / .net
        "dotnet",
        # c / c++
        "gcc", "g++", "make", "cmake",
        # php
        "php", "composer",
        # ruby
        "ruby", "gem", "bundle", "rspec",
        # swift
        "swift",
    ]

    # Infra Settings (Postgres/Redis/Celery — see docker-compose.yml). DATABASE_URL default
    # above stays SQLite for zero-config local dev/tests; docker-compose overrides it via env.
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "")

    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")

    class Config:
        case_sensitive = True

settings = Settings()

if not settings.CELERY_BROKER_URL:
    settings.CELERY_BROKER_URL = settings.REDIS_URL
if not settings.CELERY_RESULT_BACKEND:
    settings.CELERY_RESULT_BACKEND = settings.REDIS_URL

os.makedirs(settings.WORKSPACES_DIR, exist_ok=True)
