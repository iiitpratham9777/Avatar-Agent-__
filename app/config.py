from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-120b"
    stt_model: str = "whisper-large-v3-turbo"
    tts_provider: str = "browser"
    stt_provider: str = "browser"
    session_ttl_seconds: int = 3600
    max_llm_retries: int = 2
    llm_timeout_seconds: int = 20

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


