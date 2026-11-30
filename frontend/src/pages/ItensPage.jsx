import React, { useEffect, useState, useCallback, useMemo } from 'react';
import { Plus, Search, Pencil, Trash2, Package, AlertTriangle } from 'lucide-react';
import { itensApi } from '../services/api';
import { useDataSync } from '../context/DataSyncContext';
import { Modal, ConfirmDeleteModal } from '../components/Modal';
import { formatCurrencyBRL } from '../utils/formatters';

const EMPTY_FORM = {
  nome: '',
  descricao: '',
  categoria: 'Periféricos',
  quantidade: '1',
  preco: '0',
};

export default function ItensPage() {
  const { versions } = useDataSync();

  const [itens, setItens] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [categoriaFilter, setCategoriaFilter] = useState('TODAS');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadItens = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await itensApi.list();
      setItens(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Erro ao carregar itens.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadItens();
  }, [loadItens, versions.itens]);

  const categorias = useMemo(() => {
    const set = new Set(itens.map((i) => i.categoria || 'Geral'));
    return ['TODAS', ...Array.from(set).sort()];
  }, [itens]);

  const filteredItens = useMemo(() => {
    const q = search.trim().toLowerCase();
    return itens.filter((item) => {
      const matchesCat =
        categoriaFilter === 'TODAS' ||
        String(item.categoria || 'Geral').toLowerCase() === categoriaFilter.toLowerCase();
      if (!matchesCat) return false;
      if (!q) return true;
      return (
        String(item.nome || '').toLowerCase().includes(q) ||
        String(item.descricao || '').toLowerCase().includes(q) ||
        String(item.categoria || '').toLowerCase().includes(q) ||
        String(item.id).includes(q)
      );
    });
  }, [itens, search, categoriaFilter]);

  const openCreateModal = () => {
    setEditingItem(null);
    setForm(EMPTY_FORM);
    setFormError('');
    setModalOpen(true);
  };

  const openEditModal = (item) => {
    setEditingItem(item);
    setForm({
      nome: item.nome || '',
      descricao: item.descricao || '',
      categoria: item.categoria || 'Geral',
      quantidade: String(item.quantidade ?? 0),
      preco: String(item.preco ?? 0),
    });
    setFormError('');
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError('');

    if (!form.nome.trim()) {
      setFormError('O nome do item é obrigatório.');
      return;
    }

    const payload = {
      nome: form.nome.trim(),
      descricao: form.descricao.trim(),
      categoria: form.categoria.trim() || 'Geral',
      quantidade: Number.parseInt(form.quantidade, 10) || 0,
      preco: Number.parseFloat(String(form.preco).replace(',', '.')) || 0,
    };

    if (payload.quantidade < 0 || payload.preco < 0) {
      setFormError('Quantidade e preço não podem ser negativos.');
      return;
    }

    setSaving(true);
    try {
      if (editingItem) {
        await itensApi.update(editingItem.id, payload);
      } else {
        await itensApi.create(payload);
      }
      setModalOpen(false);
      await loadItens();
    } catch (err) {
      setFormError(err.message || 'Erro ao salvar item.');
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await itensApi.remove(deleteTarget.id);
      setDeleteTarget(null);
      await loadItens();
    } catch (err) {
      setError(err.message || 'Erro ao excluir item.');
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
            Gestão de Itens &amp; Estoque
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Controle completo de inventário sincronizado em tempo real com o Back-End PHP e Chatbot IA.
          </p>
        </div>

        <button
          type="button"
          id="btn-novo-item"
          data-testid="btn-novo-item"
          onClick={openCreateModal}
          className="btn-primary self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Novo Item</span>
        </button>
      </div>

      {/* Filters Toolbar */}
      <div className="surface-panel p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            id="search-itens"
            data-testid="search-itens"
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por nome, descrição, categoria ou ID..."
            className="input-dark pl-10"
          />
        </div>

        <select
          id="filter-categoria"
          data-testid="filter-categoria"
          value={categoriaFilter}
          onChange={(e) => setCategoriaFilter(e.target.value)}
          className="input-dark sm:w-52"
        >
          {categorias.map((cat) => (
            <option key={cat} value={cat}>
              {cat === 'TODAS' ? 'Todas as categorias' : cat}
            </option>
          ))}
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
          <table id="table-itens" data-testid="table-itens" className="w-full text-left text-sm">
            <thead className="bg-obsidian-950/80 text-xs uppercase tracking-wider text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-3.5 font-medium">ID</th>
                <th className="px-4 py-3.5 font-medium">Item</th>
                <th className="px-4 py-3.5 font-medium">Categoria</th>
                <th className="px-4 py-3.5 font-medium text-right">Qtd.</th>
                <th className="px-4 py-3.5 font-medium text-right">Preço Unit.</th>
                <th className="px-4 py-3.5 font-medium text-right">Subtotal</th>
                <th className="px-4 py-3.5 font-medium text-right">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    Carregando inventário...
                  </td>
                </tr>
              ) : filteredItens.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center">
                    <Package className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                    <p className="text-slate-400 text-sm">Nenhum item encontrado.</p>
                  </td>
                </tr>
              ) : (
                filteredItens.map((item) => {
                  const isLow = Number(item.quantidade) < 5;
                  const subtotal = Number(item.quantidade) * Number(item.preco);
                  return (
                    <tr
                      key={item.id}
                      id={`item-row-${item.id}`}
                      data-testid={`item-row-${item.id}`}
                      className="hover:bg-obsidian-850/60 transition-colors"
                    >
                      <td className="px-4 py-3.5 font-mono text-xs text-slate-400">#{item.id}</td>
                      <td className="px-4 py-3.5">
                        <div className="font-medium text-slate-100">{item.nome}</div>
                        {item.descricao && (
                          <div className="text-xs text-slate-400 mt-0.5 line-clamp-1">
                            {item.descricao}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        <span className="inline-flex px-2.5 py-0.5 rounded-md text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
                          {item.categoria}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono">
                        <span
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold ${
                            isLow
                              ? 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                              : 'text-slate-200'
                          }`}
                        >
                          {isLow && <AlertTriangle className="w-3 h-3" />}
                          {item.quantidade}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono text-slate-200">
                        {formatCurrencyBRL(item.preco)}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono text-emerald-300 font-medium">
                        {formatCurrencyBRL(subtotal)}
                      </td>
                      <td className="px-4 py-3.5 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            id={`btn-edit-item-${item.id}`}
                            data-testid={`btn-edit-item-${item.id}`}
                            onClick={() => openEditModal(item)}
                            title="Editar item"
                            className="p-2 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-cyan-500/10 transition-colors"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            id={`btn-delete-item-${item.id}`}
                            data-testid={`btn-delete-item-${item.id}`}
                            onClick={() => setDeleteTarget(item)}
                            title="Excluir item"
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
        title={editingItem ? `Editar Item #${editingItem.id}` : 'Cadastrar Novo Item'}
        subtitle="Os dados serão gravados diretamente no SQLite via API PHP."
        testId="modal-item"
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError && (
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
              {formError}
            </div>
          )}

          <div>
            <label htmlFor="input-item-nome" className="block text-xs font-medium text-slate-300 mb-1.5">
              Nome do Item *
            </label>
            <input
              id="input-item-nome"
              data-testid="input-item-nome"
              type="text"
              value={form.nome}
              onChange={(e) => setForm((f) => ({ ...f, nome: e.target.value }))}
              placeholder="Ex: Mouse Gamer Óptico 16000 DPI"
              className="input-dark"
              required
            />
          </div>

          <div>
            <label htmlFor="input-item-descricao" className="block text-xs font-medium text-slate-300 mb-1.5">
              Descrição
            </label>
            <textarea
              id="input-item-descricao"
              data-testid="input-item-descricao"
              rows={2}
              value={form.descricao}
              onChange={(e) => setForm((f) => ({ ...f, descricao: e.target.value }))}
              placeholder="Detalhes técnicos, modelo ou observações..."
              className="input-dark resize-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor="input-item-categoria" className="block text-xs font-medium text-slate-300 mb-1.5">
                Categoria
              </label>
              <input
                id="input-item-categoria"
                data-testid="input-item-categoria"
                type="text"
                value={form.categoria}
                onChange={(e) => setForm((f) => ({ ...f, categoria: e.target.value }))}
                placeholder="Periféricos"
                className="input-dark"
              />
            </div>

            <div>
              <label htmlFor="input-item-quantidade" className="block text-xs font-medium text-slate-300 mb-1.5">
                Quantidade
              </label>
              <input
                id="input-item-quantidade"
                data-testid="input-item-quantidade"
                type="number"
                min="0"
                step="1"
                value={form.quantidade}
                onChange={(e) => setForm((f) => ({ ...f, quantidade: e.target.value }))}
                className="input-dark font-mono"
                required
              />
            </div>

            <div>
              <label htmlFor="input-item-preco" className="block text-xs font-medium text-slate-300 mb-1.5">
                Preço (R$)
              </label>
              <input
                id="input-item-preco"
                data-testid="input-item-preco"
                type="number"
                min="0"
                step="0.01"
                value={form.preco}
                onChange={(e) => setForm((f) => ({ ...f, preco: e.target.value }))}
                className="input-dark font-mono"
                required
              />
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
              id="btn-salvar-item"
              data-testid="btn-salvar-item"
              disabled={saving}
              className="btn-primary"
            >
              {saving ? 'Salvando...' : editingItem ? 'Salvar Alterações' : 'Cadastrar Item'}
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
        entityLabel="Item"
        entityName={deleteTarget ? `#${deleteTarget.id} — ${deleteTarget.nome}` : ''}
      />
    </div>
  );
}
