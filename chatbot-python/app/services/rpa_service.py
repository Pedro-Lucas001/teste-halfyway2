from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings
from app.services.php_api_client import PhpApiClient


class RpaAuditService:
    """
    Módulo 5: Serviços Cognitivos & Integração RPA.
    Consulta todos os itens e serviços via API PHP, identifica itens com estoque crítico
    (quantidade < 5), calcula métricas financeiras do inventário e gera relatórios
    estruturados em CSV (relatorio_auditoria.csv) e JSON (relatorio_auditoria.json).
    """

    def __init__(self, php_client: PhpApiClient, reports_dir: Path | None = None) -> None:
        self.php_client = php_client
        self.reports_dir = reports_dir or settings.REPORTS_DIR
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.critical_threshold = settings.CRITICAL_STOCK_THRESHOLD

    async def executar_auditoria_estoque(self, auth_token: str) -> dict[str, Any]:
        itens = await self.php_client.list_itens(auth_token)
        servicos = await self.php_client.list_servicos(auth_token)

        now_iso = datetime.now(timezone.utc).isoformat()
        itens_criticos: list[dict[str, Any]] = []
        total_unidades = 0
        valor_total_inventario = 0.0
        categorias: dict[str, dict[str, Any]] = {}

        for item in itens:
            qtd = int(item.get("quantidade", 0))
            preco = float(item.get("preco", 0.0))
            subtotal = round(qtd * preco, 2)
            categoria = str(item.get("categoria") or "Geral")

            total_unidades += qtd
            valor_total_inventario += subtotal

            if categoria not in categorias:
                categorias[categoria] = {"quantidade_itens": 0, "unidades": 0, "valor_total": 0.0}
            categorias[categoria]["quantidade_itens"] += 1
            categorias[categoria]["unidades"] += qtd
            categorias[categoria]["valor_total"] = round(categorias[categoria]["valor_total"] + subtotal, 2)

            if qtd < self.critical_threshold:
                itens_criticos.append(
                    {
                        "id": item.get("id"),
                        "nome": item.get("nome"),
                        "categoria": categoria,
                        "quantidade": qtd,
                        "preco": preco,
                        "valor_total": subtotal,
                        "nivel_alerta": "ZERADO" if qtd == 0 else "CRÍTICO",
                    }
                )

        valor_total_inventario = round(valor_total_inventario, 2)

        servicos_ativos = [s for s in servicos if str(s.get("status", "")).upper() == "ATIVO"]
        servicos_inativos = [s for s in servicos if str(s.get("status", "")).upper() != "ATIVO"]
        media_valor_hora = (
            round(sum(float(s.get("valor_hora", 0.0)) for s in servicos_ativos) / len(servicos_ativos), 2)
            if servicos_ativos
            else 0.0
        )

        csv_path = self.reports_dir / "relatorio_auditoria.csv"
        json_path = self.reports_dir / "relatorio_auditoria.json"

        self._write_csv_report(csv_path, itens, servicos)

        summary_payload: dict[str, Any] = {
            "gerado_em": now_iso,
            "limiar_estoque_critico": self.critical_threshold,
            "resumo_estoque": {
                "total_itens_cadastrados": len(itens),
                "total_unidades": total_unidades,
                "valor_total_inventario": valor_total_inventario,
                "quantidade_itens_criticos": len(itens_criticos),
                "categorias": categorias,
            },
            "resumo_servicos": {
                "total_servicos": len(servicos),
                "ativos": len(servicos_ativos),
                "inativos": len(servicos_inativos),
                "media_valor_hora_ativos": media_valor_hora,
            },
            "itens_criticos": itens_criticos,
            "arquivos_gerados": {
                "csv": str(csv_path),
                "json": str(json_path),
                "csv_filename": csv_path.name,
                "json_filename": json_path.name,
            },
        }

        self._write_json_report(json_path, {**summary_payload, "itens": itens, "servicos": servicos})
        return summary_payload

    def _write_csv_report(
        self,
        csv_path: Path,
        itens: list[dict[str, Any]],
        servicos: list[dict[str, Any]],
    ) -> None:
        fieldnames = [
            "tipo",
            "id",
            "nome_ou_titulo",
            "categoria_ou_status",
            "quantidade_ou_duracao",
            "valor_unitario_ou_hora",
            "valor_total_estoque",
            "alerta_estoque",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for item in itens:
                qtd = int(item.get("quantidade", 0))
                preco = float(item.get("preco", 0.0))
                alerta = "ZERADO" if qtd == 0 else ("CRITICO" if qtd < self.critical_threshold else "NORMAL")
                writer.writerow(
                    {
                        "tipo": "ITEM",
                        "id": item.get("id"),
                        "nome_ou_titulo": item.get("nome"),
                        "categoria_ou_status": item.get("categoria"),
                        "quantidade_ou_duracao": qtd,
                        "valor_unitario_ou_hora": f"{preco:.2f}",
                        "valor_total_estoque": f"{(qtd * preco):.2f}",
                        "alerta_estoque": alerta,
                    }
                )
            for servico in servicos:
                valor_hora = float(servico.get("valor_hora", 0.0))
                writer.writerow(
                    {
                        "tipo": "SERVICO",
                        "id": servico.get("id"),
                        "nome_ou_titulo": servico.get("titulo"),
                        "categoria_ou_status": servico.get("status"),
                        "quantidade_ou_duracao": servico.get("duracao_estimada"),
                        "valor_unitario_ou_hora": f"{valor_hora:.2f}",
                        "valor_total_estoque": "",
                        "alerta_estoque": "N/A",
                    }
                )

    @staticmethod
    def _write_json_report(json_path: Path, data: dict[str, Any]) -> None:
        with json_path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
