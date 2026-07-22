from functools import lru_cache
from typing import Literal

from platformdirs import user_cache_dir
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_cache_dir() -> str:
    return user_cache_dir("undata-mcp")


class UNdataSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    base_url: str = Field(
        default="https://data.un.org/ws/rest",
        alias="UNDATA_BASE_URL",
    )
    cache_ttl: int = Field(default=600, alias="UNDATA_CACHE_TTL", ge=0)
    timeout: float = Field(default=60.0, alias="UNDATA_TIMEOUT", gt=0)
    max_retries: int = Field(default=2, alias="UNDATA_MAX_RETRIES", ge=0, le=5)

    # Cache backend: "memory" suits the long-lived MCP server; "disk" persists
    # across the short-lived processes the CLI spawns. Overridable per entrypoint.
    cache_backend: Literal["memory", "disk"] = Field(
        default="memory", alias="UNDATA_CACHE_BACKEND"
    )
    cache_dir: str = Field(
        default_factory=_default_cache_dir, alias="UNDATA_CACHE_DIR"
    )


@lru_cache(maxsize=1)
def get_settings() -> UNdataSettings:
    return UNdataSettings()
