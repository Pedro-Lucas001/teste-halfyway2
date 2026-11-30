from __future__ import annotations

from typing import Any, Optional
import httpx

from app.config import settings


class PhpApiError(Exception):
    def __init__(self, message: str, status_code: int = 500, payload: Optional[Any] = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class PhpApiClient:
    """
    Módulo 4: Execução de Tarefas / Integração Back-End PHP.
    Cliente HTTP assíncrono que consome os endpoints REST do PHP enviando o token JWT
    do usuário autenticado e registra cada interação em POST /api/chat-logs.
    """

    def __init__(self, base_url: Optional[str] = None, timeout: float = 15.0) -> None:
        self.base_url = (base_url or settings.PHP_API_URL).rstrip("/")
        self.timeout = timeout

    def _headers(self, auth_token: str) -> dict[str, str]:
        token = auth_token.strip()
        if token.lower().startswith("bearer "):
            auth_value = token
        else:
            auth_value = f"Bearer {token}"
        return {
            "Authorization": auth_value,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        auth_token: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=self._headers(auth_token),
                    params=params,
                    json=json_body,
                )
            except httpx.RequestError as exc:
                raise PhpApiError(
                    f"Não foi possível conectar ao Back-End PHP em {self.base_url}: {exc}",
                    status_code=503,
                ) from exc

        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        if response.status_code >= 400:
            msg = data.get("message") if isinstance(data, dict) else str(data)
            raise PhpApiError(
                msg or f"Erro HTTP {response.status_code} na API PHP.",
                status_code=response.status_code,
                payload=data,
            )

        return data

    # --- ITENS ---
    async def list_itens(
        self,
        auth_token: str,
        search: Optional[str] = None,
        categoria: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {}
        if search:
            params["search"] = search
        if categoria:
            params["categoria"] = categoria
        result = await self._request("GET", "/itens", auth_token, params=params or None)
        return result if isinstance(result, list) else []

    async def get_item(self, auth_token: str, item_id: int) -> dict[str, Any]:
        return await self._request("GET", f"/itens/{item_id}", auth_token)

    async def create_item(self, auth_token: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/itens", auth_token, json_body=payload)

    async def update_item(self, auth_token: str, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PUT", f"/itens/{item_id}", auth_token, json_body=payload)

    async def delete_item(self, auth_token: str, item_id: int) -> dict[str, Any]:
        return await self._request("DELETE", f"/itens/{item_id}", auth_token)

    # --- SERVIÇOS ---
    async def list_servicos(
        self,
        auth_token: str,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {}
        if search:
            params["search"] = search
        if status:
            params["status"] = status
        result = await self._request("GET", "/servicos", auth_token, params=params or None)
        return result if isinstance(result, list) else []

    async def get_servico(self, auth_token: str, servico_id: int) -> dict[str, Any]:
        return await self._request("GET", f"/servicos/{servico_id}", auth_token)

    async def create_servico(self, auth_token: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/servicos", auth_token, json_body=payload)

    async def update_servico(self, auth_token: str, servico_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PUT", f"/servicos/{servico_id}", auth_token, json_body=payload)

    async def delete_servico(self, auth_token: str, servico_id: int) -> dict[str, Any]:
        return await self._request("DELETE", f"/servicos/{servico_id}", auth_token)

    # --- LOGS DO CHATBOT ---
    async def create_chat_log(
        self,
        auth_token: str,
        *,
        session_id: str,
        prompt_usuario: str,
        intencao_detectada: str,
        acao_executada: str,
        resposta_bot: str,
    ) -> Optional[dict[str, Any]]:
        try:
            return await self._request(
                "POST",
                "/chat-logs",
                auth_token,
                json_body={
                    "session_id": session_id,
                    "prompt_usuario": prompt_usuario,
                    "intencao_detectada": intencao_detectada,
                    "acao_executada": acao_executada,
                    "resposta_bot": resposta_bot,
                },
            )
        except PhpApiError:
            return None
