from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Ticket AI"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./app.db"

    # 第 9 步：AI 分类接入（OpenAI 兼容接口）
    AI_BASE_URL: str = "https://api.openai.com/v1"
    AI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o-mini"
    AI_TIMEOUT: float = 3.0  # 秒：超过就降级，主流程零阻塞

    # 第 10 步：JWT 认证
    JWT_SECRET: str = "dev-only-secret-change-me-please-32b"  # ≥32 字节，生产必须通过 .env 覆盖
    JWT_EXPIRE_MINUTES: int = 60


settings = Settings()
