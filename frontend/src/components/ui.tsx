import React from 'react';
import { AlertCircle, AlertTriangle, Inbox } from 'lucide-react';

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const KpiCard: React.FC<{
  label: string;
  value: string | number;
  hint?: string;
  tone?: 'default' | 'positive' | 'negative' | 'warning';
}> = ({ label, value, hint, tone = 'default' }) => {
  const valueClass =
    tone === 'positive'
      ? 'text-emerald-700'
      : tone === 'negative'
      ? 'text-rose-700'
      : tone === 'warning'
      ? 'text-amber-700'
      : 'text-slate-900';

  return (
    <div className="sp-card p-5">
      <div className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</div>
      <div className={`mt-2 text-2xl font-semibold tabular-nums ${valueClass}`}>{value}</div>
      {hint && <div className="mt-1 text-xs text-slate-500">{hint}</div>}
    </div>
  );
};

export const Badge: React.FC<{
  children: React.ReactNode;
  variant?: 'slate' | 'green' | 'red' | 'amber' | 'indigo';
}> = ({ children, variant = 'slate' }) => {
  const styles: Record<string, string> = {
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
    green: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    red: 'bg-rose-50 text-rose-700 border-rose-200',
    amber: 'bg-amber-50 text-amber-800 border-amber-200',
    indigo: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  };
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${styles[variant]}`}>
      {children}
    </span>
  );
};

export const SyntheticDataBanner: React.FC<{ count?: number }> = ({ count }) => (
  <div className="mb-5 flex items-center gap-2.5 rounded-lg border border-amber-200 bg-amber-50/80 px-4 py-2.5 text-xs text-amber-900">
    <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
    <span>
      <strong>Sample Data Notice:</strong> This workspace contains{' '}
      {count ? <strong>{count}</strong> : 'one or more'} <strong>synthetic</strong> record(s) labeled
      for evaluation and demo purposes. They do not represent live social media activity.
    </span>
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading analytics...' }) => (
  <div className="sp-card flex items-center justify-center gap-3 p-12 text-sm text-slate-500">
    <div className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-slate-900" />
    {label}
  </div>
);

export const ErrorState: React.FC<{ message: string }> = ({ message }) => (
  <div className="flex items-center gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
    <AlertCircle className="h-4 w-4 shrink-0" />
    <span>{message}</span>
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="sp-card flex flex-col items-center justify-center px-6 py-12 text-center">
    <Inbox className="h-8 w-8 text-slate-300" />
    <h3 className="mt-3 text-sm font-semibold text-slate-800">{title}</h3>
    <p className="mt-1 max-w-md text-xs text-slate-500">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const SentimentBadge: React.FC<{ label?: string | null }> = ({ label }) => {
  if (!label) return <Badge variant="slate">Unanalyzed</Badge>;
  const l = label.toLowerCase();
  if (l === 'positive') return <Badge variant="green">Positive</Badge>;
  if (l === 'negative') return <Badge variant="red">Negative</Badge>;
  return <Badge variant="slate">Neutral</Badge>;
};
