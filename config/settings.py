"""Application settings, read from environment variables or a local .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "shopmate"
    db_password: SecretStr = SecretStr("")
    db_name: str = "shopmate"

    # "sentence-transformers" (semantic) or "hashing" (offline keyword fallback, for tests)
    embedding_backend: str = "sentence-transformers"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_dir: str = str(ROOT / "embeddings" / "chroma")

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.8-flash"
    llm_timeout: int = 30

    api_url: str = "http://127.0.0.1:8000"

    def database_url(self) -> URL:
        # URL.create escapes special characters such as "@" in passwords.
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
