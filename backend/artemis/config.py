from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    env: Literal["DEV", "PROD", "TEST"] = "DEV"

    jwt_secret_key: SecretStr = SecretStr("your-secret-key-change-this-in-production")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7 * 52  ## 1 year

    database_url: SecretStr = SecretStr(
        "postgresql://postgres:postgres@localhost:5442/artemis"
    )

    anthropic_api_key: SecretStr = SecretStr("your-api-key-change-this-in-production")
    claude_model: str = "claude-haiku-5-5"

    s3_bucket: str = ""
    cdn_root_url: str = ""

    aws_access_key_id: SecretStr = SecretStr(
        "your-access-key-change-this-in-production"
    )
    aws_secret_access_key: SecretStr = SecretStr(
        "your-secret-key-change-this-in-production"
    )
    aws_endpoint_url: str | None = None
    aws_default_region: str = "us-east-1"

    otel_exporter_otlp_endpoint: str | None = None
    otel_exporter_service_name: str | None = None
    otel_exporter_sample_ratio: float = 1

    llm_parsing_enabled: bool = True

    model_config = SettingsConfigDict(
        extra="ignore",
        env_file=".env",
    )


settings = Settings()
