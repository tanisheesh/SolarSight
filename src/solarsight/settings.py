"""Settings from environment variables or a local .env file."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from solarsight.errors import SourceError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    gee_project_id: str = ""
    # Either the JSON text of the key or the path of the key file.
    gee_service_account_key: SecretStr = SecretStr("")
    http_user_agent: str = Field("python-geospatial-client/1.0", min_length=3)
    http_timeout_seconds: float = Field(40, gt=0, le=120)
    max_area_km2: float = Field(1.0, gt=0, le=25)
    max_land_km2: float = Field(100, gt=0, le=400)
    max_buildings: int = Field(2500, ge=1, le=5000)
    analyses_per_hour: int = Field(20, ge=1)
    vercel: bool = False  # Vercel sets VERCEL=1

    @property
    def has_earth_engine(self) -> bool:
        return bool(self.gee_project_id and self.gee_service_account_key.get_secret_value())

    def service_account(self) -> dict[str, Any]:
        """Read the key. Errors never repeat its content."""
        raw = self.gee_service_account_key.get_secret_value().strip()
        try:
            text = raw if raw.startswith("{") else Path(raw).read_text(encoding="utf-8")
            info = json.loads(text)
        except (OSError, ValueError):
            # A failed read names its path, and that is the key itself when the text is damaged.
            reason = "the service account key cannot be read"
            raise SourceError("Google Earth Engine", reason) from None
        if not isinstance(info, dict) or info.get("type") != "service_account":
            raise SourceError("Google Earth Engine", "the key is not a service account key")
        return info


@lru_cache
def get_settings() -> Settings:
    return Settings()
