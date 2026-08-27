from functools import lru_cache
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv
import os


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
EXPORT_DIR = DATA_DIR / "exports"
UPLOAD_DIR = DATA_DIR / "uploads"
SAMPLE_COURSE_DIR = DATA_DIR / "sample_course"
RUNTIME_LLM_CONFIG = DATA_DIR / "runtime_llm_config.json"
RUNTIME_IFLYTEK_CONFIG = DATA_DIR / "runtime_iflytek_config.json"
RUNTIME_LEARNING_SESSION = DATA_DIR / "runtime_learning_session.json"

load_dotenv(ROOT_DIR / ".env")
load_dotenv(ROOT_DIR.parent / ".env")


class Settings(BaseModel):
    app_name: str = "EduAgent"
    database_url: str = f"sqlite:///{DATA_DIR / 'eduagent.db'}"
    llm_provider: str = os.getenv("LLM_PROVIDER", "mock")
    llm_api_key: str | None = os.getenv("LLM_API_KEY")
    llm_base_url: str | None = os.getenv("LLM_BASE_URL")
    llm_model: str | None = os.getenv("LLM_MODEL")
    deepseek_api_key: str | None = os.getenv("DEEPSEEK_API_KEY")
    qwen_api_key: str | None = os.getenv("QWEN_API_KEY")
    xfyun_appid: str | None = os.getenv("XFYUN_APPID")
    xfyun_api_key: str | None = os.getenv("XFYUN_API_KEY")
    xfyun_api_secret: str | None = os.getenv("XFYUN_API_SECRET")
    xfyun_spark_url: str | None = os.getenv("XFYUN_SPARK_URL")
    xfyun_spark_domain: str | None = os.getenv("XFYUN_SPARK_DOMAIN")
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def mock_mode(self) -> bool:
        provider = (self.llm_provider or "mock").lower()
        has_spark = bool(self.xfyun_appid and self.xfyun_api_key and self.xfyun_api_secret)
        has_compatible = bool(self.llm_api_key or self.deepseek_api_key or self.qwen_api_key)
        return provider == "mock" or not (has_spark or has_compatible)


@lru_cache
def get_settings() -> Settings:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
