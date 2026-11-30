from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import settings
from app.core.agent_orchestrator import AgentOrchestrator
from app.core.dialog_manager import DialogManager
from app.core.nlg_generator import NlgGenerator
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse, SessionHistoryResponse
from app.services.php_api_client import PhpApiClient
from app.services.rpa_service import RpaAuditService

router = APIRouter(prefix="/api/chat", tags=["Chatbot IA"])

# Instâncias compartilhadas dos módulos arquiteturais do Chatbot
dialog_manager = DialogManager()
php_api_client = PhpApiClient()
rpa_service = RpaAuditService(php_client=php_api_client)
nlg_generator = NlgGenerator()
orchestrator = AgentOrchestrator(
    dialog_manager=dialog_manager,
    php_client=php_api_client,
    rpa_service=rpa_service,
    nlg=nlg_generator,
)


@router.post("/message", response_model=ChatMessageResponse)
async def send_chat_message(payload: ChatMessageRequest) -> ChatMessageResponse:
    """
    Módulo 1: Intermediário de Mensagem.
    Recebe { session_id, message, auth_token }, valida via Pydantic e encaminha ao
    orquestrador de agente mantendo o JWT do usuário autenticado.
    """
    result = await orchestrator.process_message(
        session_id=payload.session_id,
        message=payload.message,
        auth_token=payload.auth_token,
    )
    return ChatMessageResponse(**result)


@router.get("/history/{session_id}", response_model=SessionHistoryResponse)
async def get_session_history(session_id: str) -> SessionHistoryResponse:
    history = dialog_manager.get_history(session_id)
    has_pending = dialog_manager.get_pending_action(session_id) is not None
    return SessionHistoryResponse(
        session_id=session_id,
        messages=history,
        has_pending_confirmation=has_pending,
    )


@router.delete("/session/{session_id}")
async def clear_session(session_id: str) -> dict[str, str]:
    dialog_manager.clear_session(session_id)
    return {"message": f"Sessão {session_id} limpa com sucesso."}


@router.get("/reports/{filename}")
async def download_rpa_report(filename: str) -> FileResponse:
    if filename not in {"relatorio_auditoria.csv", "relatorio_auditoria.json"}:
        raise HTTPException(status_code=404, detail="Arquivo de relatório não permitido ou inexistente.")

    file_path = settings.REPORTS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Relatório ainda não foi gerado. Execute a auditoria RPA primeiro.")

    media_type = "text/csv" if filename.endswith(".csv") else "application/json"
    return FileResponse(path=str(file_path), filename=filename, media_type=media_type)
