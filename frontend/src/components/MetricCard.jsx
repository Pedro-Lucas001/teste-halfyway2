import React from 'react';

const ACCENT_MAP = {
  emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  amber: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
  rose: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
  slate: 'text-slate-300 bg-slate-800/80 border-slate-700',
};

export default function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = 'emerald',
  testId,
}) {
  const accentStyle = ACCENT_MAP[accent] || ACCENT_MAP.emerald;

  return (
    <div
      id={testId}
      data-testid={testId}
      className="surface-panel p-5 flex items-start justify-between gap-4 transition-colors duration-150 hover:border-slate-700"
    >
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
        <p className="mt-2 text-2xl font-bold tracking-tight text-slate-50 font-mono truncate">
          {value}
        </p>
        {subtitle && <p className="mt-1.5 text-xs text-slate-400">{subtitle}</p>}
      </div>
      {Icon && (
        <div className={`shrink-0 p-2.5 rounded-lg border ${accentStyle}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
}
