from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class UNdataSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    base_url: str = Field(
        default="https://data.un.org/ws/rest",
        alias="UNDATA_BASE_URL",
    )
    cache_ttl: int = Field(default=600, alias="UNDATA_CACHE_TTL", ge=0)
    timeout: float = Field(default=60.0, alias="UNDATA_TIMEOUT", gt=0)
    max_retries: int = Field(default=2, alias="UNDATA_MAX_RETRIES", ge=0, le=5)


@lru_cache(maxsize=1)
def get_settings() -> UNdataSettings:
    return UNdataSettings()
