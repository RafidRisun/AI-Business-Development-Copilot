from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)
    app_env: Literal["local", "test"]
    org_id: UUID
    operator_id: UUID
    operator_token: SecretStr = Field(min_length=32)
    database_url: SecretStr
    qdrant_url: Literal["http://qdrant:6333"]
    allow_dense_fallback: bool = False

    @field_validator("database_url")
    @classmethod
    def local_database(cls, value: SecretStr):
        url = urlsplit(value.get_secret_value())
        if (
            (url.scheme, url.hostname, url.username, url.path)
            != ("postgresql", "db", "bd", "/copilot")
            or not url.password
            or url.query
        ):
            raise ValueError("Use the internal application database role")
        return value

    @field_validator("allow_dense_fallback")
    @classmethod
    def no_fallback(cls, value: bool):
        if value:
            raise ValueError("Dense fallback is unavailable")
        return value


settings = Settings()
