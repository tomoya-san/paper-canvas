from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="forbid")

    database_url: SecretStr  # contains the DB password
    redis_url: str

    s3_endpoint: str
    s3_access_key: SecretStr
    s3_secret_key: SecretStr
    s3_bucket: str
    s3_region: str

    embedding_model: str
    embedding_dim: int  # must match embedding_model's output size
    queue_name: str
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    return Settings()
