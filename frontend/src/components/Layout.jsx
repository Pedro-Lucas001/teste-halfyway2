import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Package,
  Wrench,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  Menu,
  X,
  Cpu,
  UserCheck,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import ChatbotWidget from './ChatbotWidget';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, testId: 'nav-dashboard' },
  { to: '/itens', label: 'Itens & Estoque', icon: Package, testId: 'nav-itens' },
  { to: '/servicos', label: 'Serviços', icon: Wrench, testId: 'nav-servicos' },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const renderNavLinks = (isCollapsed = false, onNavigate = undefined) => (
    <nav className="flex-1 px-3 py-4 space-y-1.5" aria-label="Navegação principal">
      {NAV_ITEMS.map(({ to, label, icon: Icon, testId }) => (
        <NavLink
          key={to}
          to={to}
          id={onNavigate ? `${testId}-mobile` : testId}
          data-testid={onNavigate ? `${testId}-mobile` : testId}
          onClick={onNavigate}
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors duration-150 ${
              isActive
                ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/25'
                : 'text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 border border-transparent'
            } ${isCollapsed ? 'justify-center px-2' : ''}`
          }
          title={isCollapsed ? label : undefined}
        >
          <Icon className="w-4 h-4 shrink-0" />
          {!isCollapsed && <span className="truncate">{label}</span>}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-obsidian-950 text-slate-100 flex">
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden md:flex flex-col bg-obsidian-900 border-r border-slate-800/90 transition-all duration-200 shrink-0 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 border-b border-slate-800/90 flex items-center justify-between gap-2">
          <div className={`flex items-center gap-2.5 min-w-0 ${collapsed ? 'justify-center w-full' : ''}`}>
            <div className="w-8 h-8 rounded-lg bg-emerald-500 text-slate-950 flex items-center justify-center shrink-0 font-bold">
              <Cpu className="w-4 h-4" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="text-sm font-bold tracking-tight text-slate-50 truncate">NexusOps</p>
                <p className="text-[11px] font-mono text-slate-500 truncate">PHP + Python IA</p>
              </div>
            )}
          </div>
          {!collapsed && (
            <button
              type="button"
              id="sidebar-toggle"
              data-testid="sidebar-toggle"
              onClick={() => setCollapsed(true)}
              aria-label="Recolher menu lateral"
              className="p-1.5 rounded-md text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 transition-colors"
            >
              <PanelLeftClose className="w-4 h-4" />
            </button>
          )}
        </div>

        {collapsed && (
          <div className="px-3 pt-3 flex justify-center">
            <button
              type="button"
              id="sidebar-toggle"
              data-testid="sidebar-toggle"
              onClick={() => setCollapsed(false)}
              aria-label="Expandir menu lateral"
              className="p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-obsidian-800 transition-colors"
            >
              <PanelLeftOpen className="w-4 h-4" />
            </button>
          </div>
        )}

        {renderNavLinks(collapsed)}

        <div className="p-3 border-t border-slate-800/90 space-y-2">
          {!collapsed && (
            <div className="px-3 py-2 rounded-lg bg-obsidian-950/70 border border-slate-800/80 flex items-center gap-2.5">
              <UserCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <div className="min-w-0">
                <p className="text-xs font-medium text-slate-200 truncate">
                  {user?.nome || 'Administrador'}
                </p>
                <p className="text-[11px] text-slate-500 truncate">{user?.email || ''}</p>
              </div>
            </div>
          )}

          <button
            type="button"
            id="btn-logout"
            data-testid="btn-logout"
            onClick={handleLogout}
            className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium text-slate-400 hover:text-rose-300 hover:bg-rose-500/10 transition-colors ${
              collapsed ? 'justify-center px-2' : ''
            }`}
            title="Sair do sistema"
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Sair</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-72 max-w-[85vw] bg-obsidian-900 border-r border-slate-800 flex flex-col">
            <div className="h-16 px-4 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-emerald-500 text-slate-950 flex items-center justify-center">
                  <Cpu className="w-4 h-4" />
                </div>
                <span className="font-bold text-slate-50">NexusOps</span>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Fechar menu"
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderNavLinks(false, () => setMobileOpen(false))}
            <div className="p-3 border-t border-slate-800">
              <button
                type="button"
                onClick={handleLogout}
                className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium text-rose-300 hover:bg-rose-500/10"
              >
                <LogOut className="w-4 h-4" />
                <span>Sair</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile Header */}
        <header className="md:hidden h-14 px-4 bg-obsidian-900 border-b border-slate-800 flex items-center justify-between sticky top-0 z-30">
          <button
            type="button"
            id="mobile-menu-toggle"
            data-testid="mobile-menu-toggle"
            onClick={() => setMobileOpen(true)}
            aria-label="Abrir menu"
            className="p-2 rounded-lg text-slate-300 hover:bg-obsidian-800"
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="text-sm font-bold tracking-tight text-slate-100">NexusOps</span>
          <span className="text-[11px] font-mono text-emerald-400">ONLINE</span>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>

      {/* Floating Chatbot IA Widget */}
      <ChatbotWidget />
    </div>
  );
}
