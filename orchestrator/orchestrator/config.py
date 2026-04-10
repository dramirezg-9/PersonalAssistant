from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/personalassistant"
    redis_url: str = "redis://redis:6379/0"
    redis_email_queue: str = "queue:emails"
    ollama_url: str = "http://ollama:11434"
    ollama_model: str = "gemma4:e2b"

    class Config:
        env_file = ".env"


settings = Settings()
