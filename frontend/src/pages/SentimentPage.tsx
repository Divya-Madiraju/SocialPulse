import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiRequest } from '../services/apiClient';
import { ErrorState, KpiCard, LoadingState, PageHeader } from '../components/ui';

export const SentimentPage: React.FC = () => {
  const sent = useQuery({ queryKey: ['sentiment-overview'], queryFn: () => apiRequest('/sentiment/overview') });
  const emo = useQuery({ queryKey: ['emotion-overview'], queryFn: () => apiRequest('/emotions/overview') });

  if (sent.isLoading || emo.isLoading) return <LoadingState label="Loading sentiment & emotion analytics..." />;
  if (sent.error) return <ErrorState message={(sent.error as Error).message} />;

  const s = sent.data;
  const e = emo.data;

  return (
    <div>
      <PageHeader
        title="Sentiment & Emotion Workspace"
        subtitle="Document, sentence, source, and aspect-level sentiment alongside 10-emotion scoring."
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Analyzed Records" value={s.total_analyzed} />
        <KpiCard label="Avg Polarity" value={s.avg_sentiment_score.toFixed(3)} hint="Scale: -1.0 to +1.0" />
        <KpiCard label="Avg Confidence" value={`${(s.avg_confidence * 100).toFixed(1)}%`} />
        <KpiCard label="Dominant Emotion" value={e?.distribution?.[0]?.emotion || '—'} />
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Average Sentiment Over Time</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={s.timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis domain={[-1, 1]} tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip />
                <Line type="monotone" dataKey="avg_score" stroke="#4f46e5" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">10-Emotion Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={e?.distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="emotion" tick={{ fontSize: 10, fill: '#64748b' }} angle={-20} textAnchor="end" height={50} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Sentiment by Aspect</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="pb-2 font-medium">Aspect</th>
                  <th className="pb-2 text-right font-medium text-emerald-700">Pos</th>
                  <th className="pb-2 text-right font-medium text-slate-500">Neu</th>
                  <th className="pb-2 text-right font-medium text-rose-700">Neg</th>
                  <th className="pb-2 text-right font-medium">Avg Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {s.by_aspect.map((row: any) => (
                  <tr key={row.aspect}>
                    <td className="py-2 font-medium text-slate-800">{row.aspect}</td>
                    <td className="py-2 text-right tabular-nums">{row.positive}</td>
                    <td className="py-2 text-right tabular-nums">{row.neutral}</td>
                    <td className="py-2 text-right tabular-nums">{row.negative}</td>
                    <td className="py-2 text-right font-semibold tabular-nums">{row.avg_score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Sentiment by Source</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={s.by_source}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="source_type" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="positive" stackId="a" fill="#059669" />
                <Bar dataKey="neutral" stackId="a" fill="#94a3b8" />
                <Bar dataKey="negative" stackId="a" fill="#e11d48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      <p className="mt-4 text-xs text-slate-500">{s.disclaimer}</p>
    </div>
  );
};
