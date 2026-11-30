import React, { useEffect, useState, useCallback, useMemo } from 'react';
import { Plus, Search, Pencil, Trash2, Wrench, Power } from 'lucide-react';
import { servicosApi } from '../services/api';
import { useDataSync } from '../context/DataSyncContext';
import { Modal, ConfirmDeleteModal } from '../components/Modal';
import { formatCurrencyBRL } from '../utils/formatters';

const EMPTY_FORM = {
  titulo: '',
  descricao: '',
  valor_hora: '100',
  duracao_estimada: '2h',
  status: 'ATIVO',
};

export default function ServicosPage() {
  const { versions } = useDataSync();

  const [servicos, setServicos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('TODOS');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingServico, setEditingServico] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadServicos = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await servicosApi.list();
      setServicos(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Erro ao carregar serviços.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadServicos();
  }, [loadServicos, versions.servicos]);

  const filteredServicos = useMemo(() => {
    const q = search.trim().toLowerCase();
    return servicos.filter((servico) => {
      if (statusFilter !== 'TODOS' && servico.status !== statusFilter) {
        return false;
      }
      if (!q) return true;
      return (
        String(servico.titulo || '').toLowerCase().includes(q) ||
        String(servico.descricao || '').toLowerCase().includes(q) ||
        String(servico.id).includes(q)
      );
    });
  }, [servicos, search, statusFilter]);

  const openCreateModal = () => {
    setEditingServico(null);
    setForm(EMPTY_FORM);
    setFormError('');
    setModalOpen(true);
  };

  const openEditModal = (servico) => {
    setEditingServico(servico);
    setForm({
      titulo: servico.titulo || '',
      descricao: servico.descricao || '',
      valor_hora: String(servico.valor_hora ?? 0),
      duracao_estimada: servico.duracao_estimada || '1h',
      status: servico.status || 'ATIVO',
    });
    setFormError('');
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError('');

    if (!form.titulo.trim()) {
      setFormError('O título do serviço é obrigatório.');
      return;
    }

    const payload = {
      titulo: form.titulo.trim(),
      descricao: form.descricao.trim(),
      valor_hora: Number.parseFloat(String(form.valor_hora).replace(',', '.')) || 0,
      duracao_estimada: form.duracao_estimada.trim() || '1h',
      status: form.status === 'INATIVO' ? 'INATIVO' : 'ATIVO',
    };

    if (payload.valor_hora < 0) {
      setFormError('O valor por hora não pode ser negativo.');
      return;
    }

    setSaving(true);
    try {
      if (editingServico) {
        await servicosApi.update(editingServico.id, payload);
      } else {
        await servicosApi.create(payload);
      }
      setModalOpen(false);
      await loadServicos();
    } catch (err) {
      setFormError(err.message || 'Erro ao salvar serviço.');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleStatus = async (servico) => {
    const nextStatus = servico.status === 'ATIVO' ? 'INATIVO' : 'ATIVO';
    try {
      await servicosApi.update(servico.id, { status: nextStatus });
      await loadServicos();
    } catch (err) {
      setError(err.message || 'Erro ao alterar status do serviço.');
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await servicosApi.remove(deleteTarget.id);
      setDeleteTarget(null);
      await loadServicos();
    } catch (err) {
      setError(err.message || 'Erro ao excluir serviço.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-50">
            Catálogo de Serviços
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Gerencie serviços técnicos, valores por hora, estimativas e disponibilidade operacional.
          </p>
        </div>

        <button
          type="button"
          id="btn-novo-servico"
          data-testid="btn-novo-servico"
          onClick={openCreateModal}
          className="btn-primary self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Novo Serviço</span>
        </button>
      </div>

      {/* Filters Toolbar */}
      <div className="surface-panel p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            id="search-servicos"
            data-testid="search-servicos"
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por título, descrição ou ID..."
            className="input-dark pl-10"
          />
        </div>

        <select
          id="filter-status"
          data-testid="filter-status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="input-dark sm:w-48"
        >
          <option value="TODOS">Todos os status</option>
          <option value="ATIVO">Somente ATIVO</option>
          <option value="INATIVO">Somente INATIVO</option>
        </select>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="surface-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table id="table-servicos" data-testid="table-servicos" className="w-full text-left text-sm">
            <thead className="bg-obsidian-950/80 text-xs uppercase tracking-wider text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-3.5 font-medium">ID</th>
                <th className="px-4 py-3.5 font-medium">Serviço</th>
                <th className="px-4 py-3.5 font-medium text-right">Valor / Hora</th>
                <th className="px-4 py-3.5 font-medium">Duração</th>
                <th className="px-4 py-3.5 font-medium">Status</th>
                <th className="px-4 py-3.5 font-medium text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-slate-400">
                    Carregando serviços...
                  </td>
                </tr>
              ) : filteredServicos.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center">
                    <Wrench className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                    <p className="text-slate-400 text-sm">Nenhum serviço encontrado.</p>
                  </td>
                </tr>
              ) : (
                filteredServicos.map((servico) => {
                  const isAtivo = servico.status === 'ATIVO';
                  return (
                    <tr
                      key={servico.id}
                      id={`servico-row-${servico.id}`}
                      data-testid={`servico-row-${servico.id}`}
                      className="hover:bg-obsidian-850/60 transition-colors"
                    >
                      <td className="px-4 py-3.5 font-mono text-xs text-slate-400">#{servico.id}</td>
                      <td className="px-4 py-3.5">
                        <div className="font-medium text-slate-100">{servico.titulo}</div>
                        {servico.descricao && (
                          <div className="text-xs text-slate-400 mt-0.5 line-clamp-1">
                            {servico.descricao}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono text-cyan-300 font-medium">
                        {formatCurrencyBRL(servico.valor_hora)}/h
                      </td>
                      <td className="px-4 py-3.5 font-mono text-xs text-slate-300">
                        {servico.duracao_estimada}
                      </td>
                      <td className="px-4 py-3.5">
                        <span
                          data-testid={`servico-status-${servico.id}`}
                          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                            isAtivo
                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                              : 'bg-slate-800 text-slate-400 border-slate-700'
                          }`}
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              isAtivo ? 'bg-emerald-400' : 'bg-slate-500'
                            }`}
                          />
                          {servico.status}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            id={`btn-toggle-status-${servico.id}`}
                            data-testid={`btn-toggle-status-${servico.id}`}
                            onClick={() => handleToggleStatus(servico)}
                            title={isAtivo ? 'Inativar serviço' : 'Ativar serviço'}
                            className="p-2 rounded-lg text-slate-400 hover:text-amber-300 hover:bg-amber-500/10 transition-colors"
                          >
                            <Power className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            id={`btn-edit-servico-${servico.id}`}
                            data-testid={`btn-edit-servico-${servico.id}`}
                            onClick={() => openEditModal(servico)}
                            title="Editar serviço"
                            className="p-2 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-cyan-500/10 transition-colors"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            id={`btn-delete-servico-${servico.id}`}
                            data-testid={`btn-delete-servico-${servico.id}`}
                            onClick={() => setDeleteTarget(servico)}
                            title="Excluir serviço"
                            className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create / Edit Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingServico ? `Editar Serviço #${editingServico.id}` : 'Cadastrar Novo Serviço'}
        subtitle="Persistido automaticamente via API REST PHP."
        testId="modal-servico"
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError && (
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
              {formError}
            </div>
          )}

          <div>
            <label htmlFor="input-servico-titulo" className="block text-xs font-medium text-slate-300 mb-1.5">
              Título do Serviço *
            </label>
            <input
              id="input-servico-titulo"
              data-testid="input-servico-titulo"
              type="text"
              value={form.titulo}
              onChange={(e) => setForm((f) => ({ ...f, titulo: e.target.value }))}
              placeholder="Ex: Manutenção Preventiva de Servidores"
              className="input-dark"
              required
            />
          </div>

          <div>
            <label htmlFor="input-servico-descricao" className="block text-xs font-medium text-slate-300 mb-1.5">
              Descrição
            </label>
            <textarea
              id="input-servico-descricao"
              data-testid="input-servico-descricao"
              rows={2}
              value={form.descricao}
              onChange={(e) => setForm((f) => ({ ...f, descricao: e.target.value }))}
              placeholder="Escopo técnico e entregáveis..."
              className="input-dark resize-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor="input-servico-valor-hora" className="block text-xs font-medium text-slate-300 mb-1.5">
                Valor/Hora (R$)
              </label>
              <input
                id="input-servico-valor-hora"
                data-testid="input-servico-valor-hora"
                type="number"
                min="0"
                step="0.01"
                value={form.valor_hora}
                onChange={(e) => setForm((f) => ({ ...f, valor_hora: e.target.value }))}
                className="input-dark font-mono"
                required
              />
            </div>

            <div>
              <label htmlFor="input-servico-duracao" className="block text-xs font-medium text-slate-300 mb-1.5">
                Duração Estimada
              </label>
              <input
                id="input-servico-duracao"
                data-testid="input-servico-duracao"
                type="text"
                value={form.duracao_estimada}
                onChange={(e) => setForm((f) => ({ ...f, duracao_estimada: e.target.value }))}
                placeholder="2h"
                className="input-dark font-mono"
              />
            </div>

            <div>
              <label htmlFor="select-servico-status" className="block text-xs font-medium text-slate-300 mb-1.5">
                Status
              </label>
              <select
                id="select-servico-status"
                data-testid="select-servico-status"
                value={form.status}
                onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
                className="input-dark"
              >
                <option value="ATIVO">ATIVO</option>
                <option value="INATIVO">INATIVO</option>
              </select>
            </div>
          </div>

          <div className="pt-3 flex items-center justify-end gap-3">
            <button
              type="button"
              id="btn-cancelar-modal"
              data-testid="btn-cancelar-modal"
              onClick={() => setModalOpen(false)}
              className="btn-secondary"
            >
              Cancelar
            </button>
            <button
              type="submit"
              id="btn-salvar-servico"
              data-testid="btn-salvar-servico"
              disabled={saving}
              className="btn-primary"
            >
              {saving ? 'Salvando...' : editingServico ? 'Salvar Alterações' : 'Cadastrar Serviço'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      <ConfirmDeleteModal
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
        loading={deleting}
        entityLabel="Serviço"
        entityName={deleteTarget ? `#${deleteTarget.id} — ${deleteTarget.titulo}` : ''}
      />
    </div>
  );
}
