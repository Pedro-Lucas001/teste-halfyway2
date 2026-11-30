import React, { useState, useRef, useEffect } from 'react';
import {
  Bot,
  X,
  Send,
  Trash2,
  Sparkles,
  Loader2,
  Download,
  Terminal,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useDataSync } from '../context/DataSyncContext';
import { chatBotApi } from '../services/chatApi';

const QUICK_CHIPS = [
  {
    id: 'chat-chip-listar-itens',
    label: 'Listar itens',
    prompt: 'Listar itens',
  },
  {
    id: 'chat-chip-novo-servico',
    label: 'Cadastrar novo serviço',
    prompt: 'Crie o serviço Manutenção Preventiva por 80 reais a hora com duração de 2h',
  },
  {
    id: 'chat-chip-rpa-estoque',
    label: 'Relatório RPA de estoque',
    prompt: 'Executar auditoria de estoque e gerar relatório',
  },
];

function renderInlineMarkdown(text) {
  const parts = [];
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match;
  let key = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={key++} className="font-semibold text-white">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith('`') && token.endsWith('`')) {
      parts.push(
        <code
          key={key++}
          className="px-1.5 py-0.5 rounded bg-obsidian-950 border border-slate-700/80 text-emerald-300 font-mono text-[11px]"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={key++} className="italic text-slate-300">
          {token.slice(1, -1)}
        </em>
      );
    }
    lastIndex = regex.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

function FormattedMarkdown({ content }) {
  const lines = String(content || '').split('\n');
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed text-slate-200">
      {lines.map((line, index) => {
        const trimmed = line.trim();
        if (!trimmed) {
          return <div key={index} className="h-1" />;
        }
        if (trimmed.startsWith('### ')) {
          return (
            <h4
              key={index}
              className="text-sm font-semibold text-emerald-300 tracking-tight pt-0.5"
            >
              {renderInlineMarkdown(trimmed.slice(4))}
            </h4>
          );
        }
        if (trimmed.startsWith('- ')) {
          return (
            <div key={index} className="flex items-start gap-2 pl-1">
              <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-emerald-400 shrink-0" />
              <span>{renderInlineMarkdown(trimmed.slice(2))}</span>
            </div>
          );
        }
        return <p key={index}>{renderInlineMarkdown(trimmed)}</p>;
      })}
    </div>
  );
}

function getOrCreateSessionId() {
  const key = 'nexusops_chat_session_id';
  let id = sessionStorage.getItem(key);
  if (!id) {
    id = `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem(key, id);
  }
  return id;
}

const WELCOME_MESSAGE = {
  id: 'welcome-bot',
  role: 'assistant',
  content:
    '### Assistente IA & RPA conectado\n\nPosso **criar, listar, atualizar e excluir** Itens e Serviços diretamente no Back-End PHP, além de executar **auditorias RPA de estoque**.\n\nUse um comando rápido abaixo ou escreva em linguagem natural.',
  meta: null,
};

export default function ChatbotWidget() {
  const { token } = useAuth();
  const { triggerSync } = useDataSync();

  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState(getOrCreateSessionId);
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen, messages, sending]);

  const sendMessage = async (rawText) => {
    const text = (rawText ?? input).trim();
    if (!text || sending) return;

    const userMsg = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);

    try {
      const result = await chatBotApi.sendMessage({
        sessionId,
        message: text,
        authToken: token,
      });

      const botMsg = {
        id: `bot-${Date.now()}`,
        role: 'assistant',
        content: result.response,
        meta: {
          intent: result.intent,
          action: result.action_executed,
          engine: result.engine,
          dataMutated: result.data_mutated,
          rpaFiles: result.data?.arquivos_gerados || null,
        },
      };

      setMessages((prev) => [...prev, botMsg]);

      if (result.data_mutated) {
        triggerSync(result.entity_affected || 'all');
      } else {
        triggerSync('logs');
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `**Erro de comunicação com o Chatbot Python (porta 8001):** ${err.message}`,
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage();
  };

  const handleClearSession = async () => {
    await chatBotApi.clearSession(sessionId).catch(() => {});
    const newId = `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    sessionStorage.setItem('nexusops_chat_session_id', newId);
    setSessionId(newId);
    setMessages([WELCOME_MESSAGE]);
  };

  return (
    <div className="fixed bottom-5 right-5 z-40 flex flex-col items-end">
      {isOpen && (
        <section
          id="chat-panel"
          data-testid="chat-panel"
          aria-label="Assistente Inteligente IA"
          className="mb-3 w-[calc(100vw-2.5rem)] sm:w-[420px] h-[560px] max-h-[calc(100vh-7rem)] surface-elevated flex flex-col overflow-hidden"
        >
          {/* Header */}
          <div className="px-4 py-3.5 bg-obsidian-900 border-b border-slate-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-9 h-9 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400 shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <h3 className="text-sm font-semibold text-slate-100 truncate">
                  Assistente IA &amp; RPA
                </h3>
                <p className="text-[11px] text-slate-400 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                  Python FastAPI → PHP REST
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                type="button"
                id="chat-clear"
                data-testid="chat-clear"
                onClick={handleClearSession}
                title="Reiniciar conversa"
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
              <button
                type="button"
                id="chat-close"
                data-testid="chat-close"
                onClick={() => setIsOpen(false)}
                title="Fechar assistente"
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Quick command chips */}
          <div className="px-3.5 py-2.5 bg-obsidian-950/60 border-b border-slate-800/80 flex items-center gap-2 overflow-x-auto">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
            {QUICK_CHIPS.map((chip) => (
              <button
                key={chip.id}
                type="button"
                id={chip.id}
                data-testid={chip.id}
                disabled={sending}
                onClick={() => sendMessage(chip.prompt)}
                className="shrink-0 text-xs font-medium px-2.5 py-1 rounded-md bg-obsidian-800 border border-slate-700/80 text-slate-200 hover:border-emerald-500/60 hover:text-emerald-300 transition-colors disabled:opacity-50"
              >
                {chip.label}
              </button>
            ))}
          </div>

          {/* Messages */}
          <div
            id="chat-messages"
            data-testid="chat-messages"
            className="flex-1 overflow-y-auto px-4 py-4 space-y-3.5 bg-obsidian-950/40"
          >
            {messages.map((msg) => (
              <div
                key={msg.id}
                data-testid={msg.role === 'user' ? 'chat-message-user' : 'chat-message-bot'}
                className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div
                  className={`max-w-[88%] rounded-xl px-3.5 py-2.5 ${
                    msg.role === 'user'
                      ? 'bg-emerald-500 text-slate-950 font-medium text-[13px] rounded-br-sm'
                      : msg.isError
                      ? 'bg-rose-950/60 border border-rose-500/40 text-rose-100 rounded-bl-sm'
                      : 'bg-obsidian-900 border border-slate-800 text-slate-100 rounded-bl-sm'
                  }`}
                >
                  {msg.role === 'user' ? (
                    <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                  ) : (
                    <FormattedMarkdown content={msg.content} />
                  )}

                  {msg.meta?.rpaFiles && (
                    <div className="mt-3 pt-2.5 border-t border-slate-800 flex flex-wrap gap-2">
                      <a
                        href={chatBotApi.getReportDownloadUrl(msg.meta.rpaFiles.csv_filename)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 hover:bg-cyan-500/25 transition-colors"
                      >
                        <Download className="w-3 h-3" />
                        Baixar CSV
                      </a>
                      <a
                        href={chatBotApi.getReportDownloadUrl(msg.meta.rpaFiles.json_filename)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded bg-slate-800 text-slate-200 border border-slate-700 hover:bg-slate-700 transition-colors"
                      >
                        <Download className="w-3 h-3" />
                        Baixar JSON
                      </a>
                    </div>
                  )}
                </div>

                {msg.meta?.action && (
                  <div className="mt-1 px-1 flex items-center gap-1.5 text-[10px] font-mono text-slate-500">
                    <Terminal className="w-3 h-3" />
                    <span>{msg.meta.intent}</span>
                    <span>•</span>
                    <span>{msg.meta.action}</span>
                  </div>
                )}
              </div>
            ))}

            {sending && (
              <div
                id="chat-loading"
                data-testid="chat-loading"
                className="flex items-center gap-2 text-xs text-slate-400 bg-obsidian-900 border border-slate-800 rounded-xl px-3.5 py-2.5 w-fit"
              >
                <Loader2 className="w-3.5 h-3.5 animate-spin text-emerald-400" />
                <span>Processando intenção e comunicando com API PHP...</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={handleSubmit}
            className="p-3 bg-obsidian-900 border-t border-slate-800 flex items-center gap-2"
          >
            <input
              ref={inputRef}
              id="chat-input"
              data-testid="chat-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
              placeholder="Ex: Cadastre 10 unidades de Cabo HDMI por 35 reais..."
              className="input-dark py-2 text-xs"
            />
            <button
              type="submit"
              id="chat-send"
              data-testid="chat-send"
              disabled={sending || !input.trim()}
              aria-label="Enviar mensagem"
              className="btn-primary px-3 py-2 shrink-0"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </section>
      )}

      {/* Floating Toggle Button */}
      <button
        type="button"
        id="chat-toggle"
        data-testid="chat-toggle"
        onClick={() => setIsOpen((prev) => !prev)}
        aria-label={isOpen ? 'Fechar Assistente IA' : 'Abrir Assistente IA'}
        className="h-14 px-4 rounded-full bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold shadow-[0_10px_30px_rgba(16,185,129,0.35)] flex items-center gap-2.5 transition-all duration-150 active:scale-95"
      >
        {isOpen ? <X className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
        <span className="text-sm hidden sm:inline">{isOpen ? 'Fechar IA' : 'Assistente IA'}</span>
      </button>
    </div>
  );
}
