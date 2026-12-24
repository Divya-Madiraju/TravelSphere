from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "TravelSphere"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str = "travelsphere-dev-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RATE_LIMIT_PER_MINUTE: int = 120

    # Database & Cache
    DATABASE_URL: str = "sqlite:///./travelsphere_dev.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    ENABLE_REDIS: bool = False

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Replaceable Provider Adapters (sandbox by default; no paid keys required)
    PAYMENT_PROVIDER: str = "sandbox"
    EMAIL_PROVIDER: str = "console"
    FLIGHT_PROVIDER: str = "sandbox"
    MAP_PROVIDER: str = "sandbox"
    WEATHER_PROVIDER: str = "sandbox"

    # File uploads
    DOCUMENT_STORAGE_PATH: str = "./uploads/documents"
    MAX_UPLOAD_SIZE_MB: int = 10

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
