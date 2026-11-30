import React, { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  Package,
  DollarSign,
  AlertTriangle,
  Wrench,
  ArrowUpRight,
  Bot,
  RefreshCw,
} from 'lucide-react';
import MetricCard from '../components/MetricCard';
import { itensApi, servicosApi, chatLogsApi } from '../services/api';
import { useDataSync } from '../context/DataSyncContext';
import { formatCurrencyBRL, formatDateTime } from '../utils/formatters';

export default function DashboardPage() {
  const { versions } = useDataSync();

  const [itens, setItens] = useState([]);
  const [servicos, setServicos] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [itensData, servicosData, logsData] = await Promise.all([
        itensApi.list(),
        servicosApi.list(),
        chatLogsApi.list(8),
      ]);
      setItens(Array.isArray(itensData) ? itensData : []);
      setServicos(Array.isArray(servicosData) ? servicosData : []);
      setLogs(Array.isArray(logsData) ? logsData : []);
    } catch (err) {
      setError(err.message || 'Falha ao carregar métricas do dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard, versions.itens, versions.servicos, versions.logs]);

  const totalUnidades = itens.reduce((acc, item) => acc + Number(item.quantidade || 0), 0);
  const valorInventario = itens.reduce(
    (acc, item) => acc + Number(item.quantidade || 0) * Number(item.preco || 0),
    0
  );
  const itensCriticos = itens.filter((item) => Number(item.quantidade || 0) < 5);
  const servicosAtivos = servicos.filter((s) => s.status === 'ATIVO');

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-50">
            Painel Operacional
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Visão consolidada do inventário, catálogo de serviços e auditoria do Assistente IA.
          </p>
        </div>

        <button
          type="button"
          id="btn-refresh-dashboard"
          data-testid="btn-refresh-dashboard"
          onClick={loadDashboard}
          disabled={loading}
          className="btn-secondary self-start sm:self-auto"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          <span>Atualizar</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          testId="metric-total-itens"
          title="Itens Cadastrados"
          value={itens.length}
          subtitle={`${totalUnidades} unidades em estoque`}
          icon={Package}
          accent="emerald"
        />
        <MetricCard
          testId="metric-valor-estoque"
          title="Valor do Inventário"
          value={formatCurrencyBRL(valorInventario)}
          subtitle="Soma de quantidade × preço"
          icon={DollarSign}
          accent="cyan"
        />
        <MetricCard
          testId="metric-estoque-critico"
          title="Estoque Crítico"
          value={itensCriticos.length}
          subtitle="Itens com menos de 5 un."
          icon={AlertTriangle}
          accent={itensCriticos.length > 0 ? 'amber' : 'emerald'}
        />
        <MetricCard
          testId="metric-servicos-ativos"
          title="Serviços Ativos"
          value={`${servicosAtivos.length}/${servicos.length}`}
          subtitle="Catálogo operacional"
          icon={Wrench}
          accent="slate"
        />
      </div>

      {/* Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Critical Stock Panel */}
        <section className="lg:col-span-5 surface-panel overflow-hidden flex flex-col">
          <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Alertas de Estoque Crítico
              </h2>
              <p className="text-xs text-slate-400">
                Monitorados automaticamente pela rotina RPA
              </p>
            </div>
            <Link
              to="/itens"
              className="text-xs font-medium text-emerald-400 hover:text-emerald-300 inline-flex items-center gap-1"
            >
              Ver itens <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="p-5 flex-1">
            {itensCriticos.length === 0 ? (
              <div className="py-8 text-center text-sm text-slate-400">
                Todos os itens estão acima do nível crítico (5 unidades).
              </div>
            ) : (
              <ul className="space-y-3">
                {itensCriticos.map((item) => (
                  <li
                    key={item.id}
                    className="p-3.5 rounded-lg bg-obsidian-950/70 border border-amber-500/20 flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-slate-100 truncate">{item.nome}</p>
                      <p className="text-xs text-slate-400">
                        {item.categoria} • {formatCurrencyBRL(item.preco)}
                      </p>
                    </div>
                    <span className="shrink-0 px-2.5 py-1 rounded-md text-xs font-mono font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      {item.quantidade} un.
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        {/* Recent Chatbot Audit Logs */}
        <section
          id="dashboard-chat-logs"
          data-testid="dashboard-chat-logs"
          className="lg:col-span-7 surface-panel overflow-hidden flex flex-col"
        >
          <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <Bot className="w-4 h-4 text-cyan-400" />
              <div>
                <h2 className="text-sm font-semibold text-slate-100">
                  Histórico de Operações do Chatbot IA
                </h2>
                <p className="text-xs text-slate-400">
                  Logs gravados no SQLite via POST /api/chat-logs
                </p>
              </div>
            </div>
            <span className="text-[11px] font-mono text-slate-500">{logs.length} recentes</span>
          </div>

          <div className="overflow-x-auto flex-1">
            {logs.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-400">
                Nenhuma interação registrada ainda. Abra o <strong>Assistente IA</strong> no canto inferior direito para testar.
              </div>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="bg-obsidian-950/80 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-medium">Prompt</th>
                    <th className="px-4 py-3 font-medium">Intenção / Ação</th>
                    <th className="px-4 py-3 font-medium">Data</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {logs.map((log) => (
                    <tr key={log.id} className="hover:bg-obsidian-850/60 transition-colors">
                      <td className="px-4 py-3 text-slate-200 max-w-[240px] truncate">
                        {log.prompt_usuario}
                      </td>
                      <td className="px-4 py-3">
                        <div className="font-mono text-emerald-300">{log.intencao_detectada || '—'}</div>
                        <div className="font-mono text-[11px] text-slate-500 truncate max-w-[200px]">
                          {log.acao_executada || '—'}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                        {formatDateTime(log.timestamp)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
