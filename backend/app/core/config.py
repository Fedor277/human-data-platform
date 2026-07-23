from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    environment: str = "development"
    app_name: str = "Human Data Platform"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    cors_origins: list[str] | str = ["http://localhost:3000"]

    database_url: str = "postgresql+psycopg://human_data:human_data@postgres:5432/human_data"
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    s3_endpoint_url: str = "http://minio:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "human-data"
    s3_region: str = "us-east-1"
    s3_secure: bool = False

    max_upload_bytes: int = 50 * 1024 * 1024
    allowed_content_types: list[str] = [
        "application/pdf", "image/png", "image/jpeg", "image/tiff", "text/plain"
    ]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache

def get_settings() -> Settings:
    return Settings()


settings = get_settings()
