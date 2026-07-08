from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, NoDecode


class Settings(BaseSettings):
    """Application configuration loaded from environment variables.

    All values are prefixed with FINOPS_ so the service can coexist with other
    apps in shared enterprise environments.
    """

    model_config = SettingsConfigDict(
        env_prefix="FINOPS_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "FinOps Intelligence Agent"
    environment: str = "local"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:8000"])

    database_path: str = "./data/finops.db"
    data_dir: str = "./app/data"

    enable_chroma: bool = True
    chroma_mode: Literal["persistent", "http"] = "persistent"
    chroma_path: str = "./data/chroma"
    chroma_collection: str = "finops_findings"
    chroma_host: str = "chroma"
    chroma_port: int = 8000

    enable_openai_scoring: bool = False
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1"

    enable_redis_queue: bool = False
    redis_url: str = "redis://redis:6379/0"
    queue_name: str = "finops-events"

    action_auto_enabled: bool = False
    auto_remediate_max_monthly_waste: float = 500.0
    hitl_monthly_waste_threshold: float = 5000.0

    require_api_key: bool = False
    api_key: SecretStr | None = None

    enable_mock_integrations: bool = True
    demo_realized_savings_ratio: float = 0.78
    policy_never_auto_in_prod: bool = True
    policy_block_non_reversible_auto: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            raw_value = value.strip()
            if raw_value.startswith("[") and raw_value.endswith("]"):
                import json

                parsed = json.loads(raw_value)
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw_value.split(",") if item.strip()]
        return value

    @property
    def resolved_database_path(self) -> Path:
        return Path(self.database_path).expanduser().resolve()

    @property
    def resolved_data_dir(self) -> Path:
        return Path(self.data_dir).expanduser().resolve()

    @property
    def resolved_chroma_path(self) -> Path:
        return Path(self.chroma_path).expanduser().resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
