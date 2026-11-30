from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    PHP_API_URL: str = os.getenv("PHP_API_URL", "http://localhost:8000/api").rstrip("/")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    LLM_MODEL: str = os.getenv("LLM_MODEL", "").strip()
    CRITICAL_STOCK_THRESHOLD: int = int(os.getenv("CRITICAL_STOCK_THRESHOLD", "5"))
    REPORTS_DIR: Path = BASE_DIR / "reports"
    HISTORY_LIMIT: int = 10

    def resolved_llm_provider(self) -> str:
        if not self.LLM_API_KEY:
            return "local"
        if self.LLM_PROVIDER in {"gemini", "openai"}:
            return self.LLM_PROVIDER
        if self.LLM_API_KEY.startswith("sk-"):
            return "openai"
        return "gemini"


settings = Settings()
settings.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
