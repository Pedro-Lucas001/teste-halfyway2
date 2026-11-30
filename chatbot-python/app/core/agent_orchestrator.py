from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from app.config import settings
from app.core.dialog_manager import DialogManager
from app.core.nlg_generator import NlgGenerator
from app.services.php_api_client import PhpApiClient, PhpApiError
from app.services.rpa_service import RpaAuditService


@dataclass
class ParsedIntent:
    intent: str
    params: dict[str, Any] = field(default_factory=dict)
    engine: str = "local_pln"


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.lower().strip()


def _parse_number(raw: str) -> float:
    cleaned = raw.strip().replace("R$", "").replace("r$", "").strip()
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    return float(cleaned)


class LocalPlnParser:
    """
    Motor PLN / Intent Parser Determinístico Local em Python.
    Garante funcionamento 100% offline quando LLM_API_KEY não estiver configurada.
    """

    def parse(self, message: str) -> ParsedIntent:
        text = message.strip()
        norm = _normalize(text)

        # 1. Auditoria RPA / Relatório
        if any(
            kw in norm
            for kw in (
                "auditoria",
                "rpa",
                "relatorio",
                "estoque critico",
                "gerar csv",
                "analise de estoque",
            )
        ):
            return ParsedIntent(intent="run_rpa_audit")

        # 2. Ajuda / Saudações
        if norm in {"oi", "ola", "bom dia", "boa tarde", "boa noite", "ajuda", "help", "menu", "comandos"} or (
            "o que voce" in norm or "como funciona" in norm or "quais comandos" in norm
        ):
            return ParsedIntent(intent="help")

        is_service = any(kw in norm for kw in ("servico", "servicos"))
        is_item = any(kw in norm for kw in ("item", "itens", "estoque", "produto", "produtos", "unidades", "unidade"))

        # 3. Ativar / Inativar serviço
        if any(kw in norm for kw in ("inativar", "desativar", "pausar")):
            target_id, target_name = self._extract_target(text, ("servico", "servicos"))
            return ParsedIntent(
                intent="toggle_servico_status",
                params={"id": target_id, "titulo": target_name, "status": "INATIVO"},
            )

        if any(kw in norm for kw in ("ativar", "reativar", "habilitar")):
            target_id, target_name = self._extract_target(text, ("servico", "servicos"))
            return ParsedIntent(
                intent="toggle_servico_status",
                params={"id": target_id, "titulo": target_name, "status": "ATIVO"},
            )

        # 4. Excluir / Remover / Deletar
        if any(kw in norm for kw in ("excluir", "exclua", "remover", "remova", "deletar", "delete", "apagar", "apague")):
            if is_service:
                target_id, target_name = self._extract_target(text, ("servico", "servicos"))
                return ParsedIntent(intent="delete_servico", params={"id": target_id, "titulo": target_name})
            target_id, target_name = self._extract_target(text, ("item", "itens", "produto", "produtos"))
            return ParsedIntent(intent="delete_item", params={"id": target_id, "nome": target_name})

        # 5. Criar / Cadastrar / Adicionar / Novo
        if any(
            kw in norm
            for kw in ("cadastr", "crie", "criar", "adicion", "incluir", "inclua", "registr", "novo ", "nova ")
        ):
            if is_service:
                return ParsedIntent(intent="create_servico", params=self._extract_create_servico(text))
            return ParsedIntent(intent="create_item", params=self._extract_create_item(text))

        # 6. Atualizar / Alterar / Editar / Modificar
        if any(kw in norm for kw in ("atualiz", "alter", "edit", "modific", "mudar", "mude", "reajust")):
            if is_service:
                return ParsedIntent(intent="update_servico", params=self._extract_update_servico(text))
            return ParsedIntent(intent="update_item", params=self._extract_update_item(text))

        # 7. Buscar / Pesquisar / Procurar
        if any(kw in norm for kw in ("buscar", "busque", "pesquisar", "pesquise", "procurar", "procure", "encontr", "filtr")):
            if is_service:
                _, term = self._extract_target(text, ("servico", "servicos"))
                return ParsedIntent(intent="list_servicos", params={"search": term})
            _, term = self._extract_target(text, ("item", "itens", "produto", "produtos"))
            return ParsedIntent(intent="search_itens", params={"search": term})

        # 8. Listar / Mostrar / Ver / Consultar
        if any(kw in norm for kw in ("listar", "liste", "lista", "mostrar", "mostre", "ver ", "exibir", "consultar", "quais")):
            if is_service:
                status_filter = None
                if "inativ" in norm:
                    status_filter = "INATIVO"
                elif "ativ" in norm:
                    status_filter = "ATIVO"
                return ParsedIntent(intent="list_servicos", params={"status": status_filter})
            if is_item or "todos" in norm:
                return ParsedIntent(intent="list_itens")

        return ParsedIntent(intent="unknown", params={"raw": text})

    def _extract_target(self, text: str, entity_words: tuple[str, ...]) -> tuple[Optional[int], Optional[str]]:
        id_match = re.search(r"(?:#|\bid\s*[:=]?\s*)(\d+)", text, flags=re.IGNORECASE)
        if id_match:
            return int(id_match.group(1)), None

        # Match standalone number after entity word, e.g. "excluir item 3"
        entity_pattern = "|".join(entity_words)
        num_after_entity = re.search(rf"(?:{entity_pattern})\s+(?:n[ºo°]?\s*)?(\d+)\b", text, flags=re.IGNORECASE)
        if num_after_entity:
            return int(num_after_entity.group(1)), None

        # Extract name after command/entity words
        cleaned = re.sub(
            r"^(?:por favor\s+)?(?:excluir|exclua|remover|remova|deletar|delete|apagar|apague|"
            r"buscar|busque|pesquisar|pesquise|procurar|procure|encontrar|encontre|filtrar|"
            r"ativar|reativar|habilitar|inativar|desativar|pausar)\s+",
            "",
            text.strip(),
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(
            r"^(?:o|a|os|as|um|uma|do|da|pelo|pela)?\s*(?:item|itens|produto|produtos|servi[cç]o|servi[cç]os)\s*(?:chamado|de|com nome|com t[ií]tulo)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = cleaned.strip(" \"'.,?!")
        return None, (cleaned if cleaned else None)

    def _extract_create_item(self, text: str) -> dict[str, Any]:
        quantidade = 1
        preco = 0.0
        categoria = "Geral"
        descricao = ""

        # Quantidade: "15 unidades", "quantidade 15", "qtd: 15", "15 un"
        qtd_patterns = [
            r"(?:quantidade|qtd|estoque)\s*(?:de|=|:)?\s*(\d+)",
            r"\b(\d+)\s*(?:unidades?|un\.?|pe[cç]as?)\b",
        ]
        for pat in qtd_patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                quantidade = int(m.group(1))
                break

        # Preço: "por 120 reais", "R$ 120,50", "preço 120", "valor 99.90"
        price_patterns = [
            r"(?:por|pre[cç]o|valor|custa(?:ndo)?)\s*(?:de|=|:)?\s*(?:r\$\s*)?(\d+(?:[.,]\d{1,2})?)\s*(?:reais|real)?",
            r"r\$\s*(\d+(?:[.,]\d{1,2})?)",
            r"(\d+(?:[.,]\d{1,2})?)\s*(?:reais|real)\b",
        ]
        for pat in price_patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                preco = _parse_number(m.group(1))
                break

        # Categoria: "na categoria Periféricos", "categoria: Hardware"
        cat_match = re.search(
            r"(?:na\s+)?categoria\s*(?:de|=|:)?\s*[\"']?([^,;.\n\"']+?)[\"']?(?=\s+(?:por|pre[cç]o|valor|quantidade|qtd|com|descri[cç][aã]o)\b|$|[,;.])",
            text,
            flags=re.IGNORECASE,
        )
        if cat_match:
            categoria = cat_match.group(1).strip()

        # Descrição opcional
        desc_match = re.search(
            r"(?:descri[cç][aã]o)\s*(?:de|=|:)?\s*[\"']?([^;\n\"']+)[\"']?",
            text,
            flags=re.IGNORECASE,
        )
        if desc_match:
            descricao = desc_match.group(1).strip()

        # Nome: remove prefix commands and trailing attribute clauses
        nome_work = text
        # Pattern: "Cadastre 15 unidades de Mouse Gamer por ..."
        m_units = re.search(
            r"(?:unidades?|un\.?|pe[cç]as?)\s+(?:de|do|da)\s+(.+)",
            nome_work,
            flags=re.IGNORECASE,
        )
        if m_units:
            nome_work = m_units.group(1)
        else:
            nome_work = re.sub(
                r"^(?:por favor\s+)?(?:cadastre|cadastrar|crie|criar|adicione|adicionar|inclua|incluir|registre|registrar|novo|nova)\s+",
                "",
                nome_work,
                flags=re.IGNORECASE,
            )
            nome_work = re.sub(
                r"^(?:o|a|um|uma)?\s*(?:novo\s+)?(?:item|produto)\s*(?:chamado|de|nome|:)?\s*",
                "",
                nome_work,
                flags=re.IGNORECASE,
            )

        # Cut at first attribute marker
        nome_work = re.split(
            r"\s+(?:por\s+(?:r\$\s*)?\d|pre[cç]o\b|valor\b|quantidade\b|qtd\b|estoque\b|na\s+categoria\b|categoria\b|com\s+descri[cç][aã]o\b|descri[cç][aã]o\b|r\$\s*\d)",
            nome_work,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]
        nome = nome_work.strip(" \"'.,:-")

        return {
            "nome": nome,
            "descricao": descricao,
            "categoria": categoria,
            "quantidade": quantidade,
            "preco": preco,
        }

    def _extract_update_item(self, text: str) -> dict[str, Any]:
        target_id, _ = self._extract_target(text, ("item", "itens", "produto", "produtos"))
        updates: dict[str, Any] = {}

        qtd_m = re.search(r"(?:quantidade|qtd|estoque)\s*(?:para|de|=|:)?\s*(\d+)", text, flags=re.IGNORECASE)
        if qtd_m:
            updates["quantidade"] = int(qtd_m.group(1))

        price_m = re.search(
            r"(?:pre[cç]o|valor)\s*(?:para|de|=|:)?\s*(?:r\$\s*)?(\d+(?:[.,]\d{1,2})?)",
            text,
            flags=re.IGNORECASE,
        )
        if price_m:
            updates["preco"] = _parse_number(price_m.group(1))

        cat_m = re.search(
            r"categoria\s*(?:para|de|=|:)?\s*[\"']?([^,;.\n\"']+?)[\"']?(?=\s+(?:pre[cç]o|valor|quantidade|qtd)\b|$|[,;.])",
            text,
            flags=re.IGNORECASE,
        )
        if cat_m:
            updates["categoria"] = cat_m.group(1).strip()

        # Extract item name target if ID not provided
        nome_target = None
        if target_id is None:
            work = re.sub(
                r"^(?:atualize|atualizar|altere|alterar|edite|editar|modifique|modificar|mude|mudar)\s+",
                "",
                text.strip(),
                flags=re.IGNORECASE,
            )
            work = re.sub(
                r"^(?:o|a)?\s*(?:pre[cç]o|valor|quantidade|qtd|estoque|categoria)?\s*(?:do|da)?\s*(?:item|produto)\s*",
                "",
                work,
                flags=re.IGNORECASE,
            )
            work = re.split(
                r"\s+(?:para\b|pre[cç]o\b|valor\b|quantidade\b|qtd\b|estoque\b|categoria\b|com\b)",
                work,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0]
            nome_target = work.strip(" \"'.,:-") or None

        return {"id": target_id, "target_nome": nome_target, "updates": updates}

    def _extract_create_servico(self, text: str) -> dict[str, Any]:
        valor_hora = 0.0
        duracao_estimada = "1h"
        status = "ATIVO"
        descricao = ""

        if re.search(r"\binativo\b", text, flags=re.IGNORECASE):
            status = "INATIVO"

        # Valor/hora
        val_patterns = [
            r"(?:por|valor(?:[_\s/]*hora)?|pre[cç]o)\s*(?:de|=|:)?\s*(?:r\$\s*)?(\d+(?:[.,]\d{1,2})?)\s*(?:reais|real)?(?:\s*(?:a|por|/)\s*hora|/h)?",
            r"r\$\s*(\d+(?:[.,]\d{1,2})?)",
            r"(\d+(?:[.,]\d{1,2})?)\s*(?:reais|real)(?:\s*(?:a|por|/)\s*hora)?",
        ]
        for pat in val_patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                valor_hora = _parse_number(m.group(1))
                break

        # Duração estimada: "com duração de 2h", "duração 1h30", "2 horas", "45 min"
        dur_patterns = [
            r"(?:com\s+)?dura[cç][aã]o\s*(?:estimada)?\s*(?:de|=|:)?\s*(\d+\s*(?:h\d*|horas?|hrs?|min(?:utos?)?))",
            r"\b(\d+\s*h\d+|\d+\s*(?:horas?|hrs?|h)\b|\d+\s*min(?:utos?)?)\b",
        ]
        for pat in dur_patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                duracao_estimada = re.sub(r"\s+", "", m.group(1).lower()).replace("horas", "h").replace("hora", "h").replace("hrs", "h")
                break

        desc_match = re.search(
            r"descri[cç][aã]o\s*(?:de|=|:)?\s*[\"']?([^;\n\"']+)[\"']?",
            text,
            flags=re.IGNORECASE,
        )
        if desc_match:
            descricao = desc_match.group(1).strip()

        titulo_work = re.sub(
            r"^(?:por favor\s+)?(?:cadastre|cadastrar|crie|criar|adicione|adicionar|inclua|incluir|registre|registrar|novo|nova)\s+",
            "",
            text.strip(),
            flags=re.IGNORECASE,
        )
        titulo_work = re.sub(
            r"^(?:o|a|um|uma)?\s*(?:novo\s+)?servi[cç]o\s*(?:chamado|de|t[ií]tulo|:)?\s*",
            "",
            titulo_work,
            flags=re.IGNORECASE,
        )
        titulo_work = re.split(
            r"\s+(?:por\s+(?:r\$\s*)?\d|valor\b|pre[cç]o\b|com\s+dura[cç][aã]o\b|dura[cç][aã]o\b|status\b|descri[cç][aã]o\b|r\$\s*\d)",
            titulo_work,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]
        titulo = titulo_work.strip(" \"'.,:-")

        return {
            "titulo": titulo,
            "descricao": descricao,
            "valor_hora": valor_hora,
            "duracao_estimada": duracao_estimada,
            "status": status,
        }

    def _extract_update_servico(self, text: str) -> dict[str, Any]:
        target_id, _ = self._extract_target(text, ("servico", "servicos"))
        updates: dict[str, Any] = {}

        val_m = re.search(
            r"(?:valor(?:[_\s/]*hora)?|pre[cç]o)\s*(?:para|de|=|:)?\s*(?:r\$\s*)?(\d+(?:[.,]\d{1,2})?)",
            text,
            flags=re.IGNORECASE,
        )
        if val_m:
            updates["valor_hora"] = _parse_number(val_m.group(1))

        dur_m = re.search(
            r"dura[cç][aã]o\s*(?:para|de|=|:)?\s*(\d+\s*(?:h\d*|horas?|h|min(?:utos?)?))",
            text,
            flags=re.IGNORECASE,
        )
        if dur_m:
            updates["duracao_estimada"] = re.sub(r"\s+", "", dur_m.group(1).lower()).replace("horas", "h").replace("hora", "h")

        if re.search(r"\binativo\b", text, flags=re.IGNORECASE):
            updates["status"] = "INATIVO"
        elif re.search(r"\bativo\b", text, flags=re.IGNORECASE):
            updates["status"] = "ATIVO"

        titulo_target = None
        if target_id is None:
            work = re.sub(
                r"^(?:atualize|atualizar|altere|alterar|edite|editar|modifique|modificar)\s+",
                "",
                text.strip(),
                flags=re.IGNORECASE,
            )
            work = re.sub(
                r"^(?:o|a)?\s*(?:valor|pre[cç]o|status|dura[cç][aã]o)?\s*(?:do)?\s*servi[cç]o\s*",
                "",
                work,
                flags=re.IGNORECASE,
            )
            work = re.split(
                r"\s+(?:para\b|valor\b|pre[cç]o\b|dura[cç][aã]o\b|status\b|com\b)",
                work,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0]
            titulo_target = work.strip(" \"'.,:-") or None

        return {"id": target_id, "target_titulo": titulo_target, "updates": updates}


class AgentOrchestrator:
    """
    Módulo 3: Processamento de Linguagem Natural & Orquestração de Agente.
    Orquestra LLM com Function Calling (Gemini/OpenAI) quando LLM_API_KEY está
    configurada, ou utiliza o Motor PLN Local Determinístico como fallback offline.
    """

    TOOL_DECLARATIONS = [
        {
            "name": "create_item",
            "description": "Cadastra um novo item no estoque via API PHP.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string"},
                    "descricao": {"type": "string"},
                    "categoria": {"type": "string"},
                    "quantidade": {"type": "integer"},
                    "preco": {"type": "number"},
                },
                "required": ["nome"],
            },
        },
        {
            "name": "list_itens",
            "description": "Lista todos os itens cadastrados no inventário.",
            "parameters": {"type": "object", "properties": {}},
        },
        {
            "name": "search_itens",
            "description": "Busca itens pelo nome, descrição ou categoria.",
            "parameters": {
                "type": "object",
                "properties": {"search": {"type": "string"}},
                "required": ["search"],
            },
        },
        {
            "name": "update_item",
            "description": "Atualiza dados de um item existente por ID ou nome.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "target_nome": {"type": "string"},
                    "nome": {"type": "string"},
                    "categoria": {"type": "string"},
                    "quantidade": {"type": "integer"},
                    "preco": {"type": "number"},
                },
            },
        },
        {
            "name": "delete_item",
            "description": "Solicita confirmação para excluir um item por ID ou nome.",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "nome": {"type": "string"}},
            },
        },
        {
            "name": "create_servico",
            "description": "Cadastra um novo serviço via API PHP.",
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {"type": "string"},
                    "descricao": {"type": "string"},
                    "valor_hora": {"type": "number"},
                    "duracao_estimada": {"type": "string"},
                    "status": {"type": "string", "enum": ["ATIVO", "INATIVO"]},
                },
                "required": ["titulo"],
            },
        },
        {
            "name": "list_servicos",
            "description": "Lista serviços cadastrados, com filtro opcional de status ou termo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string"},
                    "status": {"type": "string", "enum": ["ATIVO", "INATIVO"]},
                },
            },
        },
        {
            "name": "toggle_servico_status",
            "description": "Ativa ou inativa um serviço existente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "titulo": {"type": "string"},
                    "status": {"type": "string", "enum": ["ATIVO", "INATIVO"]},
                },
                "required": ["status"],
            },
        },
        {
            "name": "update_servico",
            "description": "Atualiza dados de um serviço existente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "target_titulo": {"type": "string"},
                    "valor_hora": {"type": "number"},
                    "duracao_estimada": {"type": "string"},
                    "status": {"type": "string", "enum": ["ATIVO", "INATIVO"]},
                },
            },
        },
        {
            "name": "delete_servico",
            "description": "Solicita confirmação para excluir um serviço por ID ou título.",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "titulo": {"type": "string"}},
            },
        },
        {
            "name": "run_rpa_audit",
            "description": "Executa a auditoria RPA de estoque e serviços, identificando estoque crítico (<5) e gerando CSV/JSON.",
            "parameters": {"type": "object", "properties": {}},
        },
    ]

    def __init__(
        self,
        dialog_manager: DialogManager,
        php_client: PhpApiClient,
        rpa_service: RpaAuditService,
        nlg: NlgGenerator,
    ) -> None:
        self.dialog_manager = dialog_manager
        self.php_client = php_client
        self.rpa_service = rpa_service
        self.nlg = nlg
        self.local_parser = LocalPlnParser()

    async def process_message(
        self,
        *,
        session_id: str,
        message: str,
        auth_token: str,
    ) -> dict[str, Any]:
        self.dialog_manager.append_message(session_id, "user", message)

        # 1. Verifica se há confirmação pendente no Gerenciador de Diálogo
        pending = self.dialog_manager.get_pending_action(session_id)
        if pending is not None:
            decision = self.dialog_manager.evaluate_confirmation(message)
            if decision is True:
                return await self._execute_pending_confirmation(session_id, message, auth_token, pending)
            if decision is False:
                self.dialog_manager.clear_pending_action(session_id)
                reply = self.nlg.format_action_cancelled()
                return await self._finalize(
                    session_id=session_id,
                    prompt=message,
                    auth_token=auth_token,
                    intent="cancel_pending_action",
                    action_executed="dialog_cancelled",
                    response=reply,
                    engine="dialog_manager",
                )
            # Se o usuário enviou um comando completamente novo, limpa pendência e segue
            self.dialog_manager.clear_pending_action(session_id)

        # 2. Detecta intenção via LLM (se LLM_API_KEY presente) ou Fallback Determinístico Local
        parsed = await self._detect_intent(session_id, message)

        # 3. Executa a ferramenta correspondente contra o Back-End PHP / RPA
        try:
            result = await self._dispatch_intent(session_id, message, auth_token, parsed)
        except PhpApiError as exc:
            reply = self.nlg.format_error(str(exc))
            result = {
                "intent": parsed.intent,
                "action_executed": f"error_{exc.status_code}",
                "response": reply,
                "data_mutated": False,
                "entity_affected": None,
                "requires_confirmation": False,
                "engine": parsed.engine,
                "data": None,
            }

        return await self._finalize(
            session_id=session_id,
            prompt=message,
            auth_token=auth_token,
            **result,
        )

    async def _execute_pending_confirmation(
        self,
        session_id: str,
        message: str,
        auth_token: str,
        pending: Any,
    ) -> dict[str, Any]:
        self.dialog_manager.clear_pending_action(session_id)
        try:
            if pending.action_type == "delete_item":
                item_id = int(pending.target["id"])
                await self.php_client.delete_item(auth_token, item_id)
                reply = self.nlg.format_item_deleted(pending.target)
                return await self._finalize(
                    session_id=session_id,
                    prompt=message,
                    auth_token=auth_token,
                    intent="confirm_delete_item",
                    action_executed=f"DELETE /api/itens/{item_id}",
                    response=reply,
                    data_mutated=True,
                    entity_affected="itens",
                    engine="dialog_manager",
                    data=pending.target,
                )

            if pending.action_type == "delete_servico":
                servico_id = int(pending.target["id"])
                await self.php_client.delete_servico(auth_token, servico_id)
                reply = self.nlg.format_servico_deleted(pending.target)
                return await self._finalize(
                    session_id=session_id,
                    prompt=message,
                    auth_token=auth_token,
                    intent="confirm_delete_servico",
                    action_executed=f"DELETE /api/servicos/{servico_id}",
                    response=reply,
                    data_mutated=True,
                    entity_affected="servicos",
                    engine="dialog_manager",
                    data=pending.target,
                )
        except PhpApiError as exc:
            return await self._finalize(
                session_id=session_id,
                prompt=message,
                auth_token=auth_token,
                intent="confirm_delete_error",
                action_executed=f"error_{exc.status_code}",
                response=self.nlg.format_error(str(exc)),
                engine="dialog_manager",
            )

        return await self._finalize(
            session_id=session_id,
            prompt=message,
            auth_token=auth_token,
            intent="unknown",
            action_executed="none",
            response=self.nlg.format_action_cancelled(),
            engine="dialog_manager",
        )

    async def _detect_intent(self, session_id: str, message: str) -> ParsedIntent:
        provider = settings.resolved_llm_provider()
        if provider == "openai":
            llm_parsed = await self._call_openai_tools(session_id, message)
            if llm_parsed is not None:
                return llm_parsed
        elif provider == "gemini":
            llm_parsed = await self._call_gemini_tools(session_id, message)
            if llm_parsed is not None:
                return llm_parsed

        return self.local_parser.parse(message)

    async def _call_openai_tools(self, session_id: str, message: str) -> Optional[ParsedIntent]:
        model = settings.LLM_MODEL or "gpt-4o-mini"
        history = self.dialog_manager.get_history(session_id)
        messages = [
            {
                "role": "system",
                "content": (
                    "Você é o orquestrador de um sistema corporativo de gestão de Itens e Serviços. "
                    "Sempre que o usuário solicitar uma operação sobre itens, serviços ou auditoria RPA, "
                    "invoque a ferramenta correspondente com argumentos limpos em português."
                ),
            }
        ]
        for entry in history[-6:]:
            messages.append({"role": entry["role"], "content": entry["content"]})

        tools = [{"type": "function", "function": decl} for decl in self.TOOL_DECLARATIONS]
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                    json={"model": model, "messages": messages, "tools": tools, "tool_choice": "auto"},
                )
            if resp.status_code != 200:
                return None
            payload = resp.json()
            choice = payload["choices"][0]["message"]
            tool_calls = choice.get("tool_calls") or []
            if tool_calls:
                fn = tool_calls[0]["function"]
                args = json.loads(fn.get("arguments") or "{}")
                return self._normalize_llm_tool_call(fn["name"], args, "llm_openai")
            if choice.get("content"):
                return ParsedIntent(intent="llm_direct_reply", params={"reply": choice["content"]}, engine="llm_openai")
        except Exception:
            return None
        return None

    async def _call_gemini_tools(self, session_id: str, message: str) -> Optional[ParsedIntent]:
        model = settings.LLM_MODEL or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings.LLM_API_KEY}"
        body = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": (
                            "Você é o orquestrador de um sistema de gestão de Itens, Serviços e Auditoria RPA. "
                            "Use as function declarations para executar ações solicitadas pelo usuário."
                        )
                    }
                ]
            },
            "contents": [{"role": "user", "parts": [{"text": message}]}],
            "tools": [{"functionDeclarations": self.TOOL_DECLARATIONS}],
        }
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(url, json=body)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for part in parts:
                if "functionCall" in part:
                    fc = part["functionCall"]
                    return self._normalize_llm_tool_call(fc["name"], fc.get("args") or {}, "llm_gemini")
            text_parts = [p["text"] for p in parts if "text" in p]
            if text_parts:
                return ParsedIntent(
                    intent="llm_direct_reply",
                    params={"reply": "\n".join(text_parts)},
                    engine="llm_gemini",
                )
        except Exception:
            return None
        return None

    @staticmethod
    def _normalize_llm_tool_call(name: str, args: dict[str, Any], engine: str) -> ParsedIntent:
        if name == "update_item":
            updates = {k: v for k, v in args.items() if k in {"nome", "categoria", "quantidade", "preco", "descricao"}}
            return ParsedIntent(
                intent="update_item",
                params={"id": args.get("id"), "target_nome": args.get("target_nome"), "updates": updates},
                engine=engine,
            )
        if name == "update_servico":
            updates = {k: v for k, v in args.items() if k in {"titulo", "valor_hora", "duracao_estimada", "status", "descricao"}}
            return ParsedIntent(
                intent="update_servico",
                params={"id": args.get("id"), "target_titulo": args.get("target_titulo"), "updates": updates},
                engine=engine,
            )
        return ParsedIntent(intent=name, params=args, engine=engine)

    async def _dispatch_intent(
        self,
        session_id: str,
        message: str,
        auth_token: str,
        parsed: ParsedIntent,
    ) -> dict[str, Any]:
        intent = parsed.intent
        params = parsed.params
        engine = parsed.engine

        if intent == "llm_direct_reply":
            return {
                "intent": "conversational",
                "action_executed": "llm_reply",
                "response": params.get("reply", ""),
                "engine": engine,
            }

        if intent == "help":
            return {
                "intent": "help",
                "action_executed": "show_help",
                "response": self.nlg.format_help(),
                "engine": engine,
            }

        # --- ITENS ---
        if intent == "list_itens":
            itens = await self.php_client.list_itens(auth_token)
            return {
                "intent": intent,
                "action_executed": "GET /api/itens",
                "response": self.nlg.format_itens_list(itens),
                "engine": engine,
                "data": itens,
            }

        if intent == "search_itens":
            term = (params.get("search") or "").strip()
            itens = await self.php_client.list_itens(auth_token, search=term or None)
            return {
                "intent": intent,
                "action_executed": f"GET /api/itens?search={term}",
                "response": self.nlg.format_itens_list(itens, search_term=term or None),
                "engine": engine,
                "data": itens,
            }

        if intent == "create_item":
            nome = (params.get("nome") or "").strip()
            if not nome:
                return {
                    "intent": intent,
                    "action_executed": "validation_missing_nome",
                    "response": (
                        "Informe o **nome do item** para cadastrar. Exemplo:\n"
                        "*\"Cadastre 15 unidades de Mouse Gamer por 120 reais na categoria Periféricos\"*"
                    ),
                    "engine": engine,
                }
            payload = {
                "nome": nome,
                "descricao": params.get("descricao") or f"Item cadastrado via Assistente IA ({params.get('categoria') or 'Geral'}).",
                "categoria": params.get("categoria") or "Geral",
                "quantidade": int(params.get("quantidade", 1)),
                "preco": float(params.get("preco", 0.0)),
            }
            created = await self.php_client.create_item(auth_token, payload)
            return {
                "intent": intent,
                "action_executed": f"POST /api/itens (id={created.get('id')})",
                "response": self.nlg.format_item_created(created),
                "data_mutated": True,
                "entity_affected": "itens",
                "engine": engine,
                "data": created,
            }

        if intent == "update_item":
            item = await self._resolve_item(auth_token, params.get("id"), params.get("target_nome"))
            if not item:
                return {
                    "intent": intent,
                    "action_executed": "item_not_found",
                    "response": self.nlg.format_error("Item não encontrado para atualização. Informe o ID ou nome exato."),
                    "engine": engine,
                }
            updates = params.get("updates") or {}
            if not updates:
                return {
                    "intent": intent,
                    "action_executed": "validation_missing_updates",
                    "response": (
                        f"Encontrei o item **#{item['id']} — {item['nome']}**, mas não identifiquei quais campos alterar.\n"
                        f"Exemplo: *\"Atualizar item {item['nome']} quantidade 20 preço 150\"*"
                    ),
                    "engine": engine,
                }
            updated = await self.php_client.update_item(auth_token, int(item["id"]), updates)
            return {
                "intent": intent,
                "action_executed": f"PUT /api/itens/{item['id']}",
                "response": self.nlg.format_item_updated(updated),
                "data_mutated": True,
                "entity_affected": "itens",
                "engine": engine,
                "data": updated,
            }

        if intent == "delete_item":
            item = await self._resolve_item(auth_token, params.get("id"), params.get("nome"))
            if not item:
                return {
                    "intent": intent,
                    "action_executed": "item_not_found",
                    "response": self.nlg.format_error("Não encontrei o item informado para exclusão."),
                    "engine": engine,
                }
            self.dialog_manager.set_pending_action(session_id, "delete_item", item, message)
            return {
                "intent": intent,
                "action_executed": f"await_confirmation_delete_item_{item['id']}",
                "response": self.nlg.format_delete_confirmation("item", item),
                "requires_confirmation": True,
                "engine": engine,
                "data": item,
            }

        # --- SERVIÇOS ---
        if intent == "list_servicos":
            status = params.get("status")
            search = params.get("search")
            servicos = await self.php_client.list_servicos(auth_token, search=search, status=status)
            label = status or search
            return {
                "intent": intent,
                "action_executed": "GET /api/servicos",
                "response": self.nlg.format_servicos_list(servicos, filter_label=label),
                "engine": engine,
                "data": servicos,
            }

        if intent == "create_servico":
            titulo = (params.get("titulo") or "").strip()
            if not titulo:
                return {
                    "intent": intent,
                    "action_executed": "validation_missing_titulo",
                    "response": (
                        "Informe o **título do serviço** para cadastrar. Exemplo:\n"
                        "*\"Crie o serviço Manutenção Preventiva por 80 reais a hora com duração de 2h\"*"
                    ),
                    "engine": engine,
                }
            payload = {
                "titulo": titulo,
                "descricao": params.get("descricao") or "Serviço cadastrado via Assistente IA.",
                "valor_hora": float(params.get("valor_hora", 0.0)),
                "duracao_estimada": params.get("duracao_estimada") or "1h",
                "status": params.get("status") or "ATIVO",
            }
            created = await self.php_client.create_servico(auth_token, payload)
            return {
                "intent": intent,
                "action_executed": f"POST /api/servicos (id={created.get('id')})",
                "response": self.nlg.format_servico_created(created),
                "data_mutated": True,
                "entity_affected": "servicos",
                "engine": engine,
                "data": created,
            }

        if intent == "toggle_servico_status":
            servico = await self._resolve_servico(auth_token, params.get("id"), params.get("titulo"))
            if not servico:
                return {
                    "intent": intent,
                    "action_executed": "servico_not_found",
                    "response": self.nlg.format_error("Serviço não encontrado para alteração de status."),
                    "engine": engine,
                }
            new_status = params.get("status", "ATIVO")
            updated = await self.php_client.update_servico(auth_token, int(servico["id"]), {"status": new_status})
            return {
                "intent": intent,
                "action_executed": f"PUT /api/servicos/{servico['id']} (status={new_status})",
                "response": self.nlg.format_servico_updated(updated),
                "data_mutated": True,
                "entity_affected": "servicos",
                "engine": engine,
                "data": updated,
            }

        if intent == "update_servico":
            servico = await self._resolve_servico(auth_token, params.get("id"), params.get("target_titulo"))
            if not servico:
                return {
                    "intent": intent,
                    "action_executed": "servico_not_found",
                    "response": self.nlg.format_error("Serviço não encontrado para atualização."),
                    "engine": engine,
                }
            updates = params.get("updates") or {}
            if not updates:
                return {
                    "intent": intent,
                    "action_executed": "validation_missing_updates",
                    "response": (
                        f"Encontrei o serviço **#{servico['id']} — {servico['titulo']}**, mas não identifiquei quais campos atualizar.\n"
                        f"Exemplo: *\"Atualizar serviço {servico['titulo']} valor 120 duração 3h\"*"
                    ),
                    "engine": engine,
                }
            updated = await self.php_client.update_servico(auth_token, int(servico["id"]), updates)
            return {
                "intent": intent,
                "action_executed": f"PUT /api/servicos/{servico['id']}",
                "response": self.nlg.format_servico_updated(updated),
                "data_mutated": True,
                "entity_affected": "servicos",
                "engine": engine,
                "data": updated,
            }

        if intent == "delete_servico":
            servico = await self._resolve_servico(auth_token, params.get("id"), params.get("titulo"))
            if not servico:
                return {
                    "intent": intent,
                    "action_executed": "servico_not_found",
                    "response": self.nlg.format_error("Não encontrei o serviço informado para exclusão."),
                    "engine": engine,
                }
            self.dialog_manager.set_pending_action(session_id, "delete_servico", servico, message)
            return {
                "intent": intent,
                "action_executed": f"await_confirmation_delete_servico_{servico['id']}",
                "response": self.nlg.format_delete_confirmation("servico", servico),
                "requires_confirmation": True,
                "engine": engine,
                "data": servico,
            }

        # --- RPA AUDITORIA ---
        if intent == "run_rpa_audit":
            report = await self.rpa_service.executar_auditoria_estoque(auth_token)
            return {
                "intent": intent,
                "action_executed": "RPA_AUDIT_STOCK_AND_SERVICES",
                "response": self.nlg.format_rpa_audit_report(report),
                "data_mutated": False,
                "entity_affected": "all",
                "engine": engine,
                "data": report,
            }

        return {
            "intent": "unknown",
            "action_executed": "fallback_help",
            "response": (
                "Não consegui identificar exatamente a ação desejada. "
                "Digite **ajuda** ou utilize um dos exemplos abaixo:\n\n"
                "- *\"Listar itens\"*\n"
                "- *\"Cadastre 15 unidades de Mouse Gamer por 120 reais na categoria Periféricos\"*\n"
                "- *\"Crie o serviço Manutenção Preventiva por 80 reais a hora com duração de 2h\"*\n"
                "- *\"Executar auditoria de estoque e gerar relatório\"*"
            ),
            "engine": engine,
        }

    async def _resolve_item(
        self,
        auth_token: str,
        item_id: Optional[int],
        nome: Optional[str],
    ) -> Optional[dict[str, Any]]:
        if item_id is not None:
            try:
                return await self.php_client.get_item(auth_token, int(item_id))
            except PhpApiError:
                return None

        if nome:
            matches = await self.php_client.list_itens(auth_token, search=nome)
            if matches:
                norm_target = _normalize(nome)
                for candidate in matches:
                    if _normalize(str(candidate.get("nome", ""))) == norm_target:
                        return candidate
                return matches[0]
        return None

    async def _resolve_servico(
        self,
        auth_token: str,
        servico_id: Optional[int],
        titulo: Optional[str],
    ) -> Optional[dict[str, Any]]:
        if servico_id is not None:
            try:
                return await self.php_client.get_servico(auth_token, int(servico_id))
            except PhpApiError:
                return None

        if titulo:
            matches = await self.php_client.list_servicos(auth_token, search=titulo)
            if matches:
                norm_target = _normalize(titulo)
                for candidate in matches:
                    if _normalize(str(candidate.get("titulo", ""))) == norm_target:
                        return candidate
                return matches[0]
        return None

    async def _finalize(
        self,
        *,
        session_id: str,
        prompt: str,
        auth_token: str,
        intent: str,
        action_executed: str,
        response: str,
        data_mutated: bool = False,
        entity_affected: Optional[str] = None,
        requires_confirmation: bool = False,
        engine: str = "local_pln",
        data: Optional[Any] = None,
    ) -> dict[str, Any]:
        self.dialog_manager.append_message(session_id, "assistant", response, intent=intent)
        await self.php_client.create_chat_log(
            auth_token,
            session_id=session_id,
            prompt_usuario=prompt,
            intencao_detectada=intent,
            acao_executada=action_executed,
            resposta_bot=response,
        )
        return {
            "session_id": session_id,
            "intent": intent,
            "action_executed": action_executed,
            "response": response,
            "data_mutated": data_mutated,
            "entity_affected": entity_affected,
            "requires_confirmation": requires_confirmation,
            "engine": engine,
            "data": data,
        }
