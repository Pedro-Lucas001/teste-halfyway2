from __future__ import annotations

from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as chat_router
from app.config import settings

app = FastAPI(
    title="Projeto Integrador — Microsserviço de I.A. & RPA",
    description=(
        "Microsserviço FastAPI responsável por PLN, Gerenciamento de Diálogo, "
        "Orquestração de Agente com Tool Calling (LLM + Fallback Determinístico Local), "
        "Integração REST com Back-End PHP e Automação RPA de Auditoria."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/api/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "chatbot-python",
        "php_api_url": settings.PHP_API_URL,
        "nlp_engine": settings.resolved_llm_provider(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
