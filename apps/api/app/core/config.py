from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="VISIA_", extra="ignore")
    env: str = "development"
    database_url: str = "sqlite:///./visia-dev.db"
    secret_key: str = "local-development-key-change-before-production"
    access_token_minutes: int = 480
    # Horas que la credencial anterior de un dispositivo sigue válida tras una rotación programada (0 = revocación inmediata).
    device_credential_grace_hours: int = Field(default=24, ge=0, le=168)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_list(self) -> list[str]:
        return [value.strip() for value in self.cors_origins.split(",")]

settings = Settings()

