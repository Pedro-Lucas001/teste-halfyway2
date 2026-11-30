from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, description="Identificador único da sessão do diálogo.")
    message: str = Field(..., min_length=1, max_length=2000, description="Mensagem enviada pelo usuário em linguagem natural.")
    auth_token: str = Field(..., min_length=10, description="Token JWT obtido na autenticação do Back-End PHP.")


class ChatMessageResponse(BaseModel):
    session_id: str
    intent: str
    action_executed: str
    response: str
    data_mutated: bool = False
    entity_affected: Optional[str] = None
    requires_confirmation: bool = False
    engine: str = "local_pln"
    data: Optional[Any] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class HistoryMessage(BaseModel):
    role: str
    content: str
    intent: Optional[str] = None
    timestamp: str


class SessionHistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
    has_pending_confirmation: bool = False
