import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Plus } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { KpiCard, LoadingState, PageHeader } from '../components/ui';

export const AudienceKpisPage: React.FC = () => {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [metricType, setMetricType] = useState('positive_pct');
  const [keyword, setKeyword] = useState('');

  const audience = useQuery({ queryKey: ['audience'], queryFn: () => apiRequest('/audience/interests') });
  const kpis = useQuery({ queryKey: ['custom-kpis'], queryFn: () => apiRequest('/kpis') });
  const engagement = useQuery({ queryKey: ['engagement'], queryFn: () => apiRequest('/engagement/overview') });

  const createKpi = useMutation({
    mutationFn: () =>
      apiRequest('/kpis', {
        method: 'POST',
        body: JSON.stringify({
          name,
          metric_type: metricType,
          filter_keyword: keyword || undefined,
          unit: metricType.endsWith('_pct') ? '%' : '',
        }),
      }),
    onSuccess: () => {
      setName('');
      setKeyword('');
      qc.invalidateQueries({ queryKey: ['custom-kpis'] });
    },
  });

  if (audience.isLoading || engagement.isLoading) return <LoadingState label="Loading audience & engagement analytics..." />;

  const totals = engagement.data?.totals || {};

  return (
    <div>
      <PageHeader
        title="Audience Interests, Engagement & Custom KPIs"
        subtitle="Aggregate corpus-level interest themes (no individual profiling) and configurable business KPIs."
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Total Likes" value={totals.likes ?? 'N/A'} hint="Null = not provided by source" />
        <KpiCard label="Total Comments" value={totals.comments ?? 'N/A'} />
        <KpiCard label="Total Shares" value={totals.shares ?? 'N/A'} />
        <KpiCard label="Engagement Rate" value={engagement.data?.overall_engagement_rate_pct != null ? `${engagement.data.overall_engagement_rate_pct}%` : 'N/A'} />
      </div>

      <div className="mb-6 sp-card p-5">
        <h2 className="mb-4 text-sm font-semibold text-slate-900">Aggregate Audience Interest Categories</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={audience.data?.interests || []} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis dataKey="category" type="category" width={165} tick={{ fontSize: 11, fill: '#334155' }} />
              <Tooltip />
              <Bar dataKey="share_pct" name="Share %" fill="#4f46e5" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="mt-2 text-[11px] text-slate-500">{audience.data?.privacy_note}</p>
      </div>

      <div className="sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Custom KPI Builder</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim()) createKpi.mutate();
          }}
          className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-4"
        >
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="KPI Name" className="sp-input" required />
          <select value={metricType} onChange={(e) => setMetricType(e.target.value)} className="sp-input">
            <option value="positive_pct">Positive %</option>
            <option value="negative_pct">Negative %</option>
            <option value="count">Mention Count</option>
            <option value="avg_score">Avg Sentiment Score</option>
            <option value="engagement_sum">Engagement Sum</option>
          </select>
          <input value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="Filter keyword (optional)" className="sp-input" />
          <button type="submit" disabled={createKpi.isPending} className="sp-btn-primary">
            <Plus className="h-3.5 w-3.5" /> Add KPI
          </button>
        </form>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {(kpis.data || []).map((k: any) => (
            <div key={k.id} className="rounded-lg border border-slate-200 p-4">
              <div className="text-xs font-medium text-slate-500">{k.name}</div>
              <div className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
                {k.current_value}{k.unit}
              </div>
              <div className="mt-1 text-[11px] text-slate-400">
                {k.metric_type}{k.filter_keyword ? ` · "${k.filter_keyword}"` : ''}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
