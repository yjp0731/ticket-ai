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


settings = Settings()
