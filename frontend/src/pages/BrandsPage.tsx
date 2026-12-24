import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BellRing, Plus, Trash2 } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, LoadingState, PageHeader } from '../components/ui';

export const BrandsPage: React.FC = () => {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [role, setRole] = useState<'brand' | 'competitor'>('brand');
  const [keywords, setKeywords] = useState('');

  const brands = useQuery({ queryKey: ['brands'], queryFn: () => apiRequest('/brands') });
  const sov = useQuery({ queryKey: ['sov'], queryFn: () => apiRequest('/competitors/share-of-voice') });
  const notifications = useQuery({ queryKey: ['notifications'], queryFn: () => apiRequest('/alerts/notifications') });

  const addProfile = useMutation({
    mutationFn: () => {
      const kws = keywords.split(',').map((s) => s.trim()).filter(Boolean);
      const path = role === 'brand' ? '/brands' : '/competitors';
      return apiRequest(path, {
        method: 'POST',
        body: JSON.stringify({ name, keywords: kws.length ? kws : [name] }),
      });
    },
    onSuccess: () => {
      setName('');
      setKeywords('');
      qc.invalidateQueries({ queryKey: ['brands'] });
      qc.invalidateQueries({ queryKey: ['sov'] });
    },
  });

  const deleteBrand = useMutation({
    mutationFn: (id: string) => apiRequest(`/brands/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['brands'] });
      qc.invalidateQueries({ queryKey: ['sov'] });
    },
  });

  const evalAlerts = useMutation({
    mutationFn: () => apiRequest('/alerts/evaluate', { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  });

  if (brands.isLoading || sov.isLoading) return <LoadingState label="Loading brand intelligence..." />;

  const comparison = sov.data?.comparison || [];

  return (
    <div>
      <PageHeader
        title="Brand & Competitor Intelligence"
        subtitle="Track brand reputation, Share of Voice, competitor sentiment, and negative spike alerts."
        actions={
          <button onClick={() => evalAlerts.mutate()} disabled={evalAlerts.isPending} className="sp-btn-secondary">
            <BellRing className="h-3.5 w-3.5" />
            Evaluate Alert Rules
          </button>
        }
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim()) addProfile.mutate();
        }}
        className="sp-card mb-6 grid grid-cols-1 gap-3 p-4 md:grid-cols-4"
      >
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Brand or competitor name" className="sp-input" required />
        <input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="Keywords (comma-separated)" className="sp-input" />
        <select value={role} onChange={(e) => setRole(e.target.value as 'brand' | 'competitor')} className="sp-input">
          <option value="brand">My Brand</option>
          <option value="competitor">Competitor</option>
        </select>
        <button type="submit" disabled={addProfile.isPending} className="sp-btn-primary">
          <Plus className="h-3.5 w-3.5" />
          Add Profile
        </button>
      </form>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Share of Voice (%)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#334155' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Bar dataKey="share_of_voice_pct" name="Share of Voice %" fill="#0f172a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-[11px] text-slate-500">{sov.data?.limitations}</p>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Reputation &amp; Sentiment Comparison</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="pb-2 font-medium">Name</th>
                  <th className="pb-2 font-medium">Role</th>
                  <th className="pb-2 text-right font-medium">Mentions</th>
                  <th className="pb-2 text-right font-medium">SoV %</th>
                  <th className="pb-2 text-right font-medium">Rep. Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {comparison.map((row: any) => (
                  <tr key={`${row.role}-${row.name}`}>
                    <td className="py-2.5 font-semibold text-slate-900">{row.name}</td>
                    <td className="py-2.5"><Badge variant={row.role === 'brand' ? 'indigo' : 'slate'}>{row.role}</Badge></td>
                    <td className="py-2.5 text-right tabular-nums">{row.total_mentions}</td>
                    <td className="py-2.5 text-right tabular-nums">{row.share_of_voice_pct}%</td>
                    <td className="py-2.5 text-right font-semibold tabular-nums">{row.reputation_score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Monitored Brands</h2>
          <div className="space-y-2.5">
            {(brands.data || []).map((b: any) => (
              <div key={b.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
                <div>
                  <div className="font-semibold text-slate-900">{b.name}</div>
                  <div className="text-slate-500">
                    {b.metrics.total_mentions} mentions · {b.metrics.positive_pct}% pos · {b.metrics.negative_pct}% neg
                  </div>
                </div>
                <button onClick={() => deleteBrand.mutate(b.id)} className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600">
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Recent Alerts &amp; Notifications</h2>
          <div className="space-y-2.5">
            {(notifications.data || []).length === 0 ? (
              <p className="text-xs text-slate-500">No alert notifications yet. Click Evaluate Alert Rules above.</p>
            ) : (
              (notifications.data || []).slice(0, 6).map((n: any) => (
                <div key={n.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-900">{n.title}</span>
                    <Badge variant={n.severity === 'critical' ? 'red' : 'amber'}>{n.severity}</Badge>
                  </div>
                  <p className="mt-1 text-slate-600">{n.message}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
