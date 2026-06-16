from functools import lru_cache
from pathlib import Path
import os


class Settings:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parents[1]
        data_dir = Path(os.getenv("AGENT_X_DATA_DIR", root / ".data"))
        data_dir.mkdir(parents=True, exist_ok=True)

        self.app_name = "Agent X"
        self.database_url = os.getenv("DATABASE_URL", f"sqlite:///{data_dir / 'agent_x.db'}")
        self.chroma_path = os.getenv("CHROMA_PATH", str(data_dir / "chroma"))
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:4b")


@lru_cache
def get_settings() -> Settings:
    return Settings()
