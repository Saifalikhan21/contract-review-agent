from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    langchain_api_key: str = ""
    langchain_tracing_v2: bool = False
    langchain_project: str = "contract-review-agent"
    chroma_persist_dir: str = "./chroma_db"
    reports_dir: str = "./reports"
    log_level: str = "INFO"

    claude_model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096


@lru_cache
def get_settings() -> Settings:
    return Settings()
