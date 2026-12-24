import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../services/apiClient';
import {
  Badge,
  EmptyState,
  ErrorState,
  KpiCard,
  LoadingState,
  PageHeader,
  SyntheticDataBanner,
} from '../components/ui';

const SENTIMENT_COLORS = {
  positive: '#059669',
  neutral: '#64748b',
  negative: '#e11d48',
};

export const DashboardPage: React.FC = () => {
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard-overview'],
    queryFn: () => apiRequest('/dashboard/overview'),
  });

  const runNlp = useMutation({
    mutationFn: () => apiRequest('/nlp/run-batch', { method: 'POST', body: JSON.stringify({}) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dashboard-overview'] }),
  });

  if (isLoading) return <LoadingState label="Loading executive overview..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const kpis = data.kpis;
  const pieData = [
    { name: 'Positive', value: kpis.positive_count, color: SENTIMENT_COLORS.positive },
    { name: 'Neutral', value: kpis.neutral_count, color: SENTIMENT_COLORS.neutral },
    { name: 'Negative', value: kpis.negative_count, color: SENTIMENT_COLORS.negative },
  ].filter((d) => d.value > 0);

  return (
    <div>
      <PageHeader
        title="Executive Dashboard"
        subtitle="Real-time metrics computed strictly from collected and processed workspace records."
        actions={
          <>
            <button onClick={() => runNlp.mutate()} disabled={runNlp.isPending} className="sp-btn-secondary">
              <Play className="h-3.5 w-3.5" />
              {runNlp.isPending ? 'Analyzing...' : 'Run NLP Batch'}
            </button>
            <button
              onClick={() => qc.invalidateQueries({ queryKey: ['dashboard-overview'] })}
              className="sp-btn-primary"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </>
        }
      />

      {data.contains_synthetic_data && <SyntheticDataBanner count={kpis.synthetic_record_count} />}

      {kpis.total_records === 0 ? (
        <EmptyState
          title="No records ingested yet"
          description="Upload a CSV/JSON public dataset or add manual entries in Data Sources to populate dashboards, sentiment analysis, and trend intelligence."
          action={
            <Link to="/sources" className="sp-btn-primary">
              Go to Data Sources
            </Link>
          }
        />
      ) : (
        <>
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard label="Collected Records" value={kpis.total_records} hint={`${kpis.total_sources} source(s) · ${kpis.total_hashtags} hashtags`} />
            <KpiCard
              label="Avg Sentiment Score"
              value={kpis.avg_sentiment_score.toFixed(3)}
              hint={`${kpis.positive_count} pos · ${kpis.negative_count} neg · ${kpis.neutral_count} neu`}
              tone={kpis.avg_sentiment_score > 0.1 ? 'positive' : kpis.avg_sentiment_score < -0.1 ? 'negative' : 'default'}
            />
            <KpiCard label="Detected Topics" value={kpis.total_topics} hint={`${kpis.active_jobs} active job(s)`} />
            <KpiCard
              label="Unread Alerts"
              value={kpis.unread_alerts}
              hint={`Cache: ${data.cache_backend}`}
              tone={kpis.unread_alerts > 0 ? 'warning' : 'default'}
            />
          </div>

          <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="sp-card p-5 lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Sentiment Timeline</h2>
                <span className="text-xs text-slate-500">Daily record volume</span>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.sentiment_timeline}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} />
                    <YAxis tick={{ fontSize: 11, fill: '#64748b' }} allowDecimals={false} />
                    <Tooltip />
                    <Area type="monotone" dataKey="positive" stackId="1" stroke="#059669" fill="#059669" fillOpacity={0.22} />
                    <Area type="monotone" dataKey="neutral" stackId="1" stroke="#64748b" fill="#64748b" fillOpacity={0.18} />
                    <Area type="monotone" dataKey="negative" stackId="1" stroke="#e11d48" fill="#e11d48" fillOpacity={0.22} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="sp-card p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">Sentiment Distribution</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={3}>
                      {pieData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 flex justify-center gap-4 text-xs">
                {pieData.map((d) => (
                  <div key={d.name} className="flex items-center gap-1.5 text-slate-600">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: d.color }} />
                    {d.name}: <strong>{d.value}</strong>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="sp-card p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">Top Trending &amp; Emerging Terms</h2>
                <Link to="/trends" className="text-xs font-medium text-indigo-600 hover:underline">
                  View all →
                </Link>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="pb-2 font-medium">Term</th>
                      <th className="pb-2 font-medium">Status</th>
                      <th className="pb-2 text-right font-medium">Mentions</th>
                      <th className="pb-2 text-right font-medium">Growth</th>
                      <th className="pb-2 text-right font-medium">Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.trending_topics.map((t: any) => (
                      <tr key={t.term} className="hover:bg-slate-50">
                        <td className="py-2.5 font-medium text-slate-900">{t.term}</td>
                        <td className="py-2.5">
                          <Badge
                            variant={
                              t.status === 'spiking' || t.status === 'emerging'
                                ? 'indigo'
                                : t.status === 'declining'
                                ? 'red'
                                : 'slate'
                            }
                          >
                            {t.status}
                          </Badge>
                        </td>
                        <td className="py-2.5 text-right tabular-nums text-slate-600">{t.mention_count}</td>
                        <td className="py-2.5 text-right tabular-nums text-slate-600">
                          {t.growth_rate_pct > 0 ? `+${t.growth_rate_pct}%` : `${t.growth_rate_pct}%`}
                        </td>
                        <td className="py-2.5 text-right font-semibold tabular-nums text-slate-900">{t.trend_score}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="sp-card p-5">
              <h2 className="mb-4 text-sm font-semibold text-slate-900">Source Distribution</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.source_distribution} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} allowDecimals={false} />
                    <YAxis dataKey="source_type" type="category" width={90} tick={{ fontSize: 11, fill: '#334155' }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0f172a" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
