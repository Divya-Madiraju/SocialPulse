import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Sparkles } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, ErrorState, LoadingState, PageHeader } from '../components/ui';

export const TrendsPage: React.FC = () => {
  const qc = useQueryClient();
  const [tab, setTab] = useState<'trends' | 'emerging' | 'popular' | 'spiking'>('trends');
  const [method, setMethod] = useState<'nmf' | 'lda'>('nmf');

  const trends = useQuery({ queryKey: ['trends'], queryFn: () => apiRequest('/trends') });
  const topics = useQuery({ queryKey: ['topics'], queryFn: () => apiRequest('/topics') });
  const viral = useQuery({ queryKey: ['viral'], queryFn: () => apiRequest('/viral') });

  const discover = useMutation({
    mutationFn: () =>
      apiRequest('/topics/discover', {
        method: 'POST',
        body: JSON.stringify({ method, n_topics: 4 }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['topics'] }),
  });

  if (trends.isLoading) return <LoadingState label="Detecting emerging trends and topics..." />;
  if (trends.error) return <ErrorState message={(trends.error as Error).message} />;

  const list = trends.data?.[tab] || [];

  return (
    <div>
      <PageHeader
        title="Trend Intelligence"
        subtitle="Separates rapidly growing and spiking discussions from consistently popular topics."
        actions={
          <div className="flex items-center gap-2">
            <select value={method} onChange={(e) => setMethod(e.target.value as 'nmf' | 'lda')} className="sp-input w-28">
              <option value="nmf">NMF</option>
              <option value="lda">LDA</option>
            </select>
            <button onClick={() => discover.mutate()} disabled={discover.isPending} className="sp-btn-primary">
              <Sparkles className="h-3.5 w-3.5" />
              {discover.isPending ? 'Modeling...' : 'Discover Topics'}
            </button>
          </div>
        }
      />

      <div className="sp-card mb-6 p-5">
        <div className="mb-4 flex flex-wrap gap-2">
          {(['trends', 'emerging', 'popular', 'spiking'] as const).map((key) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
                tab === key ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {key}
            </button>
          ))}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Term</th>
                <th className="pb-2 font-medium">Type</th>
                <th className="pb-2 font-medium">Status</th>
                <th className="pb-2 text-right font-medium">Mentions</th>
                <th className="pb-2 text-right font-medium">Growth %</th>
                <th className="pb-2 text-right font-medium">Popularity</th>
                <th className="pb-2 text-right font-medium">Trend Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {list.map((item: any) => (
                <tr key={item.term} className="hover:bg-slate-50">
                  <td className="py-2.5 font-semibold text-slate-900">{item.term}</td>
                  <td className="py-2.5 text-slate-500">{item.term_type}</td>
                  <td className="py-2.5">
                    <Badge variant={item.status === 'spiking' || item.status === 'emerging' ? 'indigo' : 'slate'}>
                      {item.status}
                    </Badge>
                  </td>
                  <td className="py-2.5 text-right tabular-nums">{item.mention_count}</td>
                  <td className="py-2.5 text-right tabular-nums">{item.growth_rate_pct}%</td>
                  <td className="py-2.5 text-right tabular-nums">{item.popularity_score}</td>
                  <td className="py-2.5 text-right font-semibold tabular-nums text-indigo-700">{item.trend_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Discovered Topics ({topics.data?.topics?.length || 0})</h2>
          <div className="space-y-3">
            {(topics.data?.topics || []).map((t: any) => (
              <div key={t.id} className="rounded-lg border border-slate-200 p-3">
                <div className="flex items-center justify-between">
                  <div className="text-sm font-semibold text-slate-900">{t.label}</div>
                  <Badge variant="indigo">{t.record_count} docs</Badge>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {t.keywords.map((kw: string) => (
                    <Badge key={kw}>{kw}</Badge>
                  ))}
                </div>
                <div className="mt-2 text-[11px] text-slate-500">
                  Method: {t.method.toUpperCase()} · Coherence: {t.coherence_score} · Avg sentiment: {t.avg_sentiment_score}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">High-Velocity / Viral Signals</h2>
          <div className="space-y-3">
            {(viral.data?.viral_events || []).map((v: any, idx: number) => (
              <div key={idx} className="rounded-lg border border-slate-200 p-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs font-semibold text-slate-900">{v.label}</div>
                  <Badge variant="amber">Score {v.viral_score}</Badge>
                </div>
                <div className="mt-1 text-[11px] text-slate-500">
                  {v.source_type} · {v.growth_multiplier}× baseline · {v.engagement_total} interactions
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
