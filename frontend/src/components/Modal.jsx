import React, { useEffect } from 'react';
import { X, AlertTriangle } from 'lucide-react';

export function Modal({ isOpen, onClose, title, subtitle, testId, children }) {
  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      id={testId}
      data-testid={testId}
    >
      <div className="surface-elevated w-full max-w-lg overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="flex items-start justify-between gap-4 px-6 py-4 border-b border-slate-800">
          <div>
            <h2 className="text-lg font-semibold text-slate-100">{title}</h2>
            {subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}
          </div>
          <button
            type="button"
            id="btn-close-modal"
            data-testid="btn-close-modal"
            onClick={onClose}
            aria-label="Fechar modal"
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="px-6 py-5">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDeleteModal({
  isOpen,
  onClose,
  onConfirm,
  loading,
  entityLabel,
  entityName,
}) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Excluir ${entityLabel}`}
      subtitle="Esta ação não pode ser desfeita."
      testId="modal-confirm-delete"
    >
      <div className="flex items-start gap-3.5 p-4 rounded-lg bg-rose-500/10 border border-rose-500/25">
        <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
        <div className="text-sm text-slate-200 leading-relaxed">
          Deseja confirmar a exclusão definitiva de{' '}
          <strong className="text-white font-semibold">{entityName}</strong>?
        </div>
      </div>

      <div className="mt-6 flex items-center justify-end gap-3">
        <button
          type="button"
          id="btn-cancel-delete"
          data-testid="btn-cancel-delete"
          onClick={onClose}
          disabled={loading}
          className="btn-secondary"
        >
          Cancelar
        </button>
        <button
          type="button"
          id="btn-confirm-delete"
          data-testid="btn-confirm-delete"
          onClick={onConfirm}
          disabled={loading}
          className="btn-danger"
        >
          {loading ? 'Excluindo...' : 'Confirmar Exclusão'}
        </button>
      </div>
    </Modal>
  );
}
