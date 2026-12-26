from typing import Literal, List, Union

from cryptography.fernet import Fernet
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        case_sensitive=False,
    )

    PROJECT_NAME: str = "HealthMitra"
    APP_VERSION: str = "3.0.0"
    API_V1_STR: str = "/api/v1"

    # Environment mode — controls docs, CORS strictness, debug output
    ENVIRONMENT: Literal["development", "production"] = Field(
        default="development",
    )

    # Mandatory secrets (no weak defaults allowed in production)
    SECRET_KEY: str = Field(min_length=32)
    ENCRYPTION_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, ge=5, le=1440)
    ALGORITHM: str = Field(default="HS256")
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Database
    MONGODB_URI: str = Field(default="mongodb://localhost:27017")
    MONGODB_DB_NAME: str = Field(default="healthmitra")

    # AI Provider (Groq Cloud)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_FALLBACK_MODELS: List[str] = ["llama-3.1-8b-instant"]
    GROQ_TIMEOUT_SECONDS: float = Field(default=14.0, ge=2.0, le=60.0)

    # ASHA Worker registration passcode — must be set via environment variable.
    # Never hardcode or leak this value in error messages.
    ASHA_REGISTRATION_PASSCODE: str = ""

    # Upload limits
    MAX_UPLOAD_MB: int = Field(default=10, ge=1, le=25)

    # Interactive API docs — auto-disabled in production unless overridden
    DOCS_ENABLED: bool | None = None

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def show_docs(self) -> bool:
        if self.DOCS_ENABLED is not None:
            return self.DOCS_ENABLED
        return not self.is_production

    @property
    def groq_model_chain(self) -> List[str]:
        chain = [self.GROQ_MODEL, *self.GROQ_FALLBACK_MODELS]
        deduped: List[str] = []
        for m in chain:
            clean = (m or "").strip()
            if clean and clean not in deduped:
                deduped.append(clean)
        return deduped

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            raw = value.strip()
            if raw.startswith("["):
                import json
                return [str(item).strip() for item in json.loads(raw) if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        return value

    @field_validator("GROQ_FALLBACK_MODELS", mode="before")
    @classmethod
    def parse_fallback_models(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            raw = value.strip()
            if raw.startswith("["):
                import json
                return [str(item).strip() for item in json.loads(raw) if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        return value

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if value.startswith("REPLACE_") or len(value) < 32:
            raise ValueError("SECRET_KEY must be a unique random string of at least 32 characters")
        return value

    @field_validator("ENCRYPTION_KEY")
    @classmethod
    def validate_encryption_key(cls, value: str) -> str:
        try:
            Fernet(value.encode("ascii"))
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError(
                "ENCRYPTION_KEY must be a valid Fernet key generated with Fernet.generate_key()"
            ) from exc
        return value


settings = Settings()
