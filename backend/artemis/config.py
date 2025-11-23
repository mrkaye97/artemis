from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    env: Literal["DEV", "PROD", "TEST"] = "DEV"

    jwt_secret_key: SecretStr = SecretStr("your-secret-key-change-this-in-production")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7 * 52  ## 1 year

    database_url: str = "set-a-database-url-in-env"

    openai_api_key: str = ""

    s3_bucket: str = ""
    cdn_root_url: str = ""

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_endpoint_url: str | None = None
    aws_default_region: str = "us-east-1"

    otel_exporter_otlp_endpoint: str | None = None
    otel_exporter_service_name: str | None = None
    otel_exporter_sample_ratio: float = 1

    model_config = SettingsConfigDict(
        extra="ignore",
        env_file=".env",
    )


settings = Settings()
