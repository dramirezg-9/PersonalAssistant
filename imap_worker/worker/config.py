from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    imap_host: str
    imap_port: int = 993
    imap_user: str
    imap_password: str
    imap_starttls: bool = False
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/personalassistant"
    redis_url: str = "redis://redis:6379/0"
    redis_email_queue: str = "queue:emails"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "emails"
    poll_interval: int = 30

    class Config:
        env_file = ".env"


settings = Settings()
