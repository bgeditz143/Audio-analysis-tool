from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_ENV: str = "development"
    SECRET_KEY: str = "change-me"
    # Comma-separated list of allowed CORS origins (add your Vercel URL in prod)
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALGORITHM: str = "HS256"

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "callai"

    REDIS_URL: str = "redis://localhost:6379/0"

    # AWS S3 (real S3). Leave S3_ENDPOINT empty to use AWS default endpoints.
    S3_ENDPOINT: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    S3_BUCKET: str = "call-recordings"
    S3_REGION: str = "us-east-1"

    # AI providers
    ELEVENLABS_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    STT_MODEL: str = "scribe_v1"

    # Audio validation
    MAX_UPLOAD_MB: int = 200
    MIN_DURATION_SECONDS: int = 20
    ALLOWED_AUDIO_TYPES: str = "mp3,wav,m4a,aac,ogg,mpeg,mpga,flac,webm"

    @property
    def allowed_types(self) -> set[str]:
        return {t.strip().lower() for t in self.ALLOWED_AUDIO_TYPES.split(",")}

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
