from __future__ import annotations

from typing import Any


def format_brl(value: float | int) -> str:
    formatted = f"{float(value):,.2f}"
    return "R$ " + formatted.replace(",", "X").replace(".", ",").replace("X", ".")


class NlgGenerator:
    """
    Módulo 6: Gerador de Linguagem Natural (NLG).
    Converte payloads JSON retornados pela API PHP e pelo serviço RPA em respostas
    claras, humanizadas e formatadas em Markdown.
    """

    def format_item_created(self, item: dict[str, Any]) -> str:
        return (
            f"### Item cadastrado com sucesso\n\n"
            f"- **ID:** `#{item.get('id')}`\n"
            f"- **Nome:** {item.get('nome')}\n"
            f"- **Categoria:** {item.get('categoria')}\n"
            f"- **Quantidade:** {item.get('quantidade')} un.\n"
            f"- **Preço unitário:** {format_brl(item.get('preco', 0))}\n"
            f"- **Valor em estoque:** {format_brl(int(item.get('quantidade', 0)) * float(item.get('preco', 0)))}\n\n"
            f"O registro já foi persistido no banco SQLite e refletido na interface."
        )

    def format_item_updated(self, item: dict[str, Any]) -> str:
        return (
            f"### Item atualizado com sucesso\n\n"
            f"- **ID:** `#{item.get('id')}`\n"
            f"- **Nome:** {item.get('nome')}\n"
            f"- **Categoria:** {item.get('categoria')}\n"
            f"- **Quantidade:** {item.get('quantidade')} un.\n"
            f"- **Preço unitário:** {format_brl(item.get('preco', 0))}"
        )

    def format_item_deleted(self, item: dict[str, Any]) -> str:
        return (
            f"### Item excluído com sucesso\n\n"
            f"O item **#{item.get('id')} — {item.get('nome')}** foi removido definitivamente do inventário."
        )

    def format_itens_list(self, itens: list[dict[str, Any]], search_term: str | None = None) -> str:
        if not itens:
            if search_term:
                return f"Nenhum item encontrado para a busca **\"{search_term}\"**."
            return "Não há itens cadastrados no momento."

        header = (
            f"### Resultados da busca por \"{search_term}\" ({len(itens)} encontrado(s))"
            if search_term
            else f"### Inventário de Itens ({len(itens)} cadastrado(s))"
        )
        lines = [header, ""]
        valor_acumulado = 0.0
        for item in itens[:20]:
            qtd = int(item.get("quantidade", 0))
            preco = float(item.get("preco", 0.0))
            valor_acumulado += qtd * preco
            alerta = " *(estoque crítico)*" if qtd < 5 else ""
            lines.append(
                f"- **#{item.get('id')} {item.get('nome')}** — `{item.get('categoria')}` | "
                f"**{qtd} un.**{alerta} | {format_brl(preco)}"
            )
        if len(itens) > 20:
            lines.append(f"\n*... e mais {len(itens) - 20} item(ns).*")
        lines.append(f"\n**Valor total exibido:** {format_brl(valor_acumulado)}")
        return "\n".join(lines)

    def format_servico_created(self, servico: dict[str, Any]) -> str:
        return (
            f"### Serviço cadastrado com sucesso\n\n"
            f"- **ID:** `#{servico.get('id')}`\n"
            f"- **Título:** {servico.get('titulo')}\n"
            f"- **Valor/Hora:** {format_brl(servico.get('valor_hora', 0))}\n"
            f"- **Duração Estimada:** {servico.get('duracao_estimada')}\n"
            f"- **Status:** `{servico.get('status')}`\n\n"
            f"O catálogo de serviços foi atualizado automaticamente."
        )

    def format_servico_updated(self, servico: dict[str, Any]) -> str:
        return (
            f"### Serviço atualizado com sucesso\n\n"
            f"- **ID:** `#{servico.get('id')}`\n"
            f"- **Título:** {servico.get('titulo')}\n"
            f"- **Valor/Hora:** {format_brl(servico.get('valor_hora', 0))}\n"
            f"- **Duração Estimada:** {servico.get('duracao_estimada')}\n"
            f"- **Status:** `{servico.get('status')}`"
        )

    def format_servico_deleted(self, servico: dict[str, Any]) -> str:
        return (
            f"### Serviço excluído com sucesso\n\n"
            f"O serviço **#{servico.get('id')} — {servico.get('titulo')}** foi removido do sistema."
        )

    def format_servicos_list(self, servicos: list[dict[str, Any]], filter_label: str | None = None) -> str:
        if not servicos:
            if filter_label:
                return f"Nenhum serviço encontrado com o filtro **{filter_label}**."
            return "Não há serviços cadastrados no momento."

        header = (
            f"### Serviços ({filter_label} — {len(servicos)} registro(s))"
            if filter_label
            else f"### Catálogo de Serviços ({len(servicos)} cadastrado(s))"
        )
        lines = [header, ""]
        for servico in servicos[:20]:
            lines.append(
                f"- **#{servico.get('id')} {servico.get('titulo')}** — `{servico.get('status')}` | "
                f"{format_brl(servico.get('valor_hora', 0))}/h | Duração: `{servico.get('duracao_estimada')}`"
            )
        if len(servicos) > 20:
            lines.append(f"\n*... e mais {len(servicos) - 20} serviço(s).*")
        return "\n".join(lines)

    def format_delete_confirmation(self, entity_type: str, entity: dict[str, Any]) -> str:
        if entity_type == "item":
            label = f"item **#{entity.get('id')} — {entity.get('nome')}** ({entity.get('quantidade')} un. | {format_brl(entity.get('preco', 0))})"
        else:
            label = f"serviço **#{entity.get('id')} — {entity.get('titulo')}** ({format_brl(entity.get('valor_hora', 0))}/h | `{entity.get('status')}`)"

        return (
            f"### Confirmação necessária\n\n"
            f"Você tem certeza que deseja excluir o {label}?\n\n"
            f"Responda **sim** para confirmar a exclusão ou **não** para cancelar."
        )

    def format_action_cancelled(self) -> str:
        return "Operação cancelada. Nenhum registro foi alterado ou excluído."

    def format_rpa_audit_report(self, report: dict[str, Any]) -> str:
        estoque = report.get("resumo_estoque", {})
        servicos = report.get("resumo_servicos", {})
        criticos = report.get("itens_criticos", [])
        arquivos = report.get("arquivos_gerados", {})

        lines = [
            "### Relatório de Auditoria RPA Concluído",
            "",
            "**Resumo do Inventário:**",
            f"- **Itens cadastrados:** {estoque.get('total_itens_cadastrados', 0)}",
            f"- **Total de unidades em estoque:** {estoque.get('total_unidades', 0)}",
            f"- **Valor total do inventário:** {format_brl(estoque.get('valor_total_inventario', 0))}",
            f"- **Itens em estoque crítico (< {report.get('limiar_estoque_critico', 5)} un.):** {estoque.get('quantidade_itens_criticos', 0)}",
            "",
            "**Resumo de Serviços:**",
            f"- **Total de serviços:** {servicos.get('total_servicos', 0)} "
            f"(`{servicos.get('ativos', 0)}` ativos / `{servicos.get('inativos', 0)}` inativos)",
            f"- **Média valor/hora (ativos):** {format_brl(servicos.get('media_valor_hora_ativos', 0))}",
        ]

        if criticos:
            lines.append("")
            lines.append("**Alertas de Estoque Crítico:**")
            for item in criticos:
                lines.append(
                    f"- **#{item.get('id')} {item.get('nome')}** (`{item.get('categoria')}`) — "
                    f"**{item.get('quantidade')} un.** [{item.get('nivel_alerta')}]"
                )
        else:
            lines.append("")
            lines.append("Nenhum item em nível crítico de estoque no momento.")

        lines.append("")
        lines.append("**Arquivos Gerados pelo Robô RPA:**")
        lines.append(f"- CSV: `{arquivos.get('csv_filename', 'relatorio_auditoria.csv')}`")
        lines.append(f"- JSON: `{arquivos.get('json_filename', 'relatorio_auditoria.json')}`")

        return "\n".join(lines)

    def format_help(self) -> str:
        return (
            "### Assistente Operacional de I.A.\n\n"
            "Posso executar ações reais no sistema (Back-End PHP + SQLite) e rodar rotinas de RPA. Exemplos de comandos:\n\n"
            "- **Cadastrar Item:** *\"Cadastre 15 unidades de Mouse Gamer por 120 reais na categoria Periféricos\"*\n"
            "- **Listar / Buscar Itens:** *\"Listar itens\"* ou *\"Buscar item Teclado\"*\n"
            "- **Atualizar Item:** *\"Atualizar item Mouse Gamer quantidade 25 preço 110\"*\n"
            "- **Excluir Item:** *\"Excluir item Mouse Gamer\"* *(com confirmação de segurança)*\n"
            "- **Cadastrar Serviço:** *\"Crie o serviço Manutenção Preventiva por 80 reais a hora com duração de 2h\"*\n"
            "- **Listar / Ativar / Inativar Serviços:** *\"Listar serviços\"* ou *\"Inativar serviço Manutenção Preventiva\"*\n"
            "- **Auditoria RPA:** *\"Executar auditoria de estoque e gerar relatório\"*"
        )

    def format_error(self, message: str) -> str:
        return f"**Não foi possível concluir a operação:** {message}"
