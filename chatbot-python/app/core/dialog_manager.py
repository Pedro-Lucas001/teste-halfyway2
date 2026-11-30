from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from app.config import settings


@dataclass
class PendingAction:
    action_type: str  # "delete_item" | "delete_servico"
    target: dict[str, Any]
    original_prompt: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class DialogSession:
    session_id: str
    history: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=settings.HISTORY_LIMIT))
    pending_action: Optional[PendingAction] = None
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class DialogManager:
    """
    Módulo 2: Intermediário de Bot / Controlador & Gerenciamento de Diálogo.
    Mantém o estado por session_id, histórico das últimas 10 mensagens e fluxo
    de confirmação para operações destrutivas (exclusão de itens e serviços).
    """

    AFFIRMATIVE_TOKENS = {
        "sim",
        "s",
        "confirmar",
        "confirmo",
        "ok",
        "pode",
        "pode excluir",
        "pode remover",
        "excluir",
        "yes",
        "claro",
        "positivo",
    }
    NEGATIVE_TOKENS = {
        "nao",
        "não",
        "n",
        "cancelar",
        "cancela",
        "abortar",
        "parar",
        "no",
        "negativo",
        "desistir",
    }

    def __init__(self) -> None:
        self._sessions: dict[str, DialogSession] = {}

    def get_or_create_session(self, session_id: str) -> DialogSession:
        if session_id not in self._sessions:
            self._sessions[session_id] = DialogSession(session_id=session_id)
        return self._sessions[session_id]

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        intent: Optional[str] = None,
    ) -> None:
        session = self.get_or_create_session(session_id)
        now = datetime.now(timezone.utc).isoformat()
        session.history.append(
            {
                "role": role,
                "content": content,
                "intent": intent,
                "timestamp": now,
            }
        )
        session.updated_at = now

    def get_history(self, session_id: str) -> list[dict[str, Any]]:
        session = self.get_or_create_session(session_id)
        return list(session.history)

    def set_pending_action(
        self,
        session_id: str,
        action_type: str,
        target: dict[str, Any],
        original_prompt: str,
    ) -> None:
        session = self.get_or_create_session(session_id)
        session.pending_action = PendingAction(
            action_type=action_type,
            target=target,
            original_prompt=original_prompt,
        )
        session.updated_at = datetime.now(timezone.utc).isoformat()

    def get_pending_action(self, session_id: str) -> Optional[PendingAction]:
        return self.get_or_create_session(session_id).pending_action

    def clear_pending_action(self, session_id: str) -> None:
        session = self.get_or_create_session(session_id)
        session.pending_action = None
        session.updated_at = datetime.now(timezone.utc).isoformat()

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def evaluate_confirmation(self, message: str) -> Optional[bool]:
        cleaned = message.strip().lower().strip("!.?, ")
        if cleaned in self.AFFIRMATIVE_TOKENS or cleaned.startswith("sim ") or cleaned.startswith("confirm"):
            return True
        if cleaned in self.NEGATIVE_TOKENS or cleaned.startswith("nao ") or cleaned.startswith("não "):
            return False
        return None
