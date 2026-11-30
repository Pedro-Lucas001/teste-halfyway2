import React, { useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { Cpu, Mail, Lock, Eye, EyeOff, AlertCircle, ArrowRight, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { isAuthenticated, login, loading } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!email.trim() || !password) {
      setError('Preencha o e-mail e a senha para entrar.');
      return;
    }

    try {
      await login(email.trim(), password);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Falha na autenticação. Verifique suas credenciais.');
    }
  };

  return (
    <div className="min-h-screen bg-obsidian-950 flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md">
        {/* Brand Header */}
        <div className="mb-8 text-center">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-emerald-500 text-slate-950 shadow-[0_8px_24px_rgba(16,185,129,0.3)] mb-4">
            <Cpu className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-50">
            NexusOps Integrador
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            Gestão de Inventário, Serviços e Orquestração IA/RPA
          </p>
        </div>

        {/* Auth Panel */}
        <div className="surface-panel p-7">
          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            {error && (
              <div
                id="login-error"
                data-testid="login-error"
                role="alert"
                className="flex items-start gap-3 p-3.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-200 text-sm"
              >
                <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <div>
              <label
                htmlFor="input-email"
                className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-2"
              >
                E-mail corporativo
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  id="input-email"
                  data-testid="input-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@sistema.com"
                  className="input-dark pl-10"
                  required
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="input-password"
                className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-2"
              >
                Senha de acesso
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  id="input-password"
                  data-testid="input-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="input-dark pl-10 pr-11"
                  required
                />
                <button
                  type="button"
                  id="toggle-password"
                  data-testid="toggle-password"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Ocultar senha' : 'Exibir senha'}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 rounded-md text-slate-400 hover:text-slate-200 transition-colors"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              id="btn-login"
              data-testid="btn-login"
              disabled={loading}
              className="btn-primary w-full py-3"
            >
              <span>{loading ? 'Autenticando...' : 'Entrar no Sistema'}</span>
              {!loading && <ArrowRight className="w-4 h-4" />}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              JWT HS256 • PHP 8.2+
            </span>
            <span className="font-mono text-[11px] text-slate-500">admin@sistema.com</span>
          </div>
        </div>
      </div>
    </div>
  );
}
