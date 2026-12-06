from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    repoatlas_data_dir: str = str(Path(__file__).resolve().parents[1] / "data")
    repoatlas_default_provider: str = "static"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"

    @property
    def data_path(self) -> Path:
        p = Path(self.repoatlas_data_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def repos_dir(self) -> Path:
        p = self.data_path / "repos"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def db_path(self) -> Path:
        return self.data_path / "repoatlas.db"


settings = Settings()
