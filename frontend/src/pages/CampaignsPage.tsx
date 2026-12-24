import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2 } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, EmptyState, LoadingState, PageHeader } from '../components/ui';

export const CampaignsPage: React.FC = () => {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [hashtags, setHashtags] = useState('');
  const [budget, setBudget] = useState('');

  const { data, isLoading } = useQuery({ queryKey: ['campaigns'], queryFn: () => apiRequest('/campaigns') });

  const create = useMutation({
    mutationFn: () => {
      const tags = hashtags.split(',').map((t) => t.trim().replace(/^#/, '')).filter(Boolean);
      return apiRequest('/campaigns', {
        method: 'POST',
        body: JSON.stringify({
          name,
          keywords: tags.length ? tags : [name],
          hashtags: tags,
          budget_usd: budget ? Number(budget) : undefined,
        }),
      });
    },
    onSuccess: () => {
      setName('');
      setHashtags('');
      setBudget('');
      qc.invalidateQueries({ queryKey: ['campaigns'] });
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => apiRequest(`/campaigns/${id}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['campaigns'] }),
  });

  if (isLoading) return <LoadingState label="Loading campaigns..." />;

  return (
    <div>
      <PageHeader
        title="Campaign Analytics"
        subtitle="Monitor campaign mentions, sentiment shift, Share of Voice, engagement, and cost per mention."
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim()) create.mutate();
        }}
        className="sp-card mb-6 grid grid-cols-1 gap-3 p-4 md:grid-cols-4"
      >
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Campaign name" className="sp-input" required />
        <input value={hashtags} onChange={(e) => setHashtags(e.target.value)} placeholder="Hashtags/keywords (comma-sep)" className="sp-input" />
        <input type="number" min="0" value={budget} onChange={(e) => setBudget(e.target.value)} placeholder="Budget USD (optional)" className="sp-input" />
        <button type="submit" disabled={create.isPending} className="sp-btn-primary">
          <Plus className="h-3.5 w-3.5" />
          Create Campaign
        </button>
      </form>

      {(data || []).length === 0 ? (
        <EmptyState title="No campaigns registered" description="Add a campaign above (e.g. WinterPulse26) to start tracking mention velocity and sentiment." />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {data.map((c: any) => (
            <div key={c.id} className="sp-card p-5">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{c.name}</h3>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {c.hashtags.map((h: string) => <Badge key={h} variant="indigo">#{h}</Badge>)}
                  </div>
                </div>
                <button onClick={() => remove.mutate(c.id)} className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <div className="mt-4 grid grid-cols-3 gap-3 text-center text-xs">
                <div className="rounded-lg bg-slate-50 p-2.5">
                  <div className="text-slate-500">Mentions</div>
                  <div className="mt-1 text-base font-semibold text-slate-900">{c.metrics.total_mentions}</div>
                </div>
                <div className="rounded-lg bg-emerald-50 p-2.5">
                  <div className="text-emerald-700">Positive</div>
                  <div className="mt-1 text-base font-semibold text-emerald-800">{c.metrics.positive_pct}%</div>
                </div>
                <div className="rounded-lg bg-rose-50 p-2.5">
                  <div className="text-rose-700">Negative</div>
                  <div className="mt-1 text-base font-semibold text-rose-800">{c.metrics.negative_pct}%</div>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-slate-500">
                <span>SoV: <strong>{c.metrics.share_of_voice_pct}%</strong></span>
                <span>Growth: <strong>{c.metrics.growth_rate_pct}%</strong></span>
                <span>Cost/mention: <strong>{c.metrics.cost_per_mention_usd != null ? `$${c.metrics.cost_per_mention_usd}` : '—'}</strong></span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
