import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, X } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, ErrorState, LoadingState, PageHeader, SentimentBadge } from '../components/ui';

export const DataExplorerPage: React.FC = () => {
  const [q, setQ] = useState('');
  const [sentiment, setSentiment] = useState('');
  const [sourceType, setSourceType] = useState('');
  const [hashtag, setHashtag] = useState('');
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<any | null>(null);
  const limit = 15;

  const params = new URLSearchParams();
  if (q) params.set('q', q);
  if (sentiment) params.set('sentiment', sentiment);
  if (sourceType) params.set('source_type', sourceType);
  if (hashtag) params.set('hashtag', hashtag);
  params.set('limit', String(limit));
  params.set('offset', String(offset));

  const { data, isLoading, error } = useQuery({
    queryKey: ['content', q, sentiment, sourceType, hashtag, offset],
    queryFn: () => apiRequest(`/content?${params.toString()}`),
  });

  return (
    <div>
      <PageHeader
        title="Data Explorer"
        subtitle="Inspect original source records alongside normalized NLP text, hashtags, and sentiment confidence."
      />

      <div className="sp-card mb-5 grid grid-cols-1 gap-3 p-4 md:grid-cols-4">
        <div className="relative md:col-span-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={q}
            onChange={(e) => {
              setOffset(0);
              setQ(e.target.value);
            }}
            placeholder="Search text or title..."
            className="sp-input pl-9"
          />
        </div>
        <select
          value={sentiment}
          onChange={(e) => {
            setOffset(0);
            setSentiment(e.target.value);
          }}
          className="sp-input"
        >
          <option value="">All Sentiments</option>
          <option value="positive">Positive</option>
          <option value="neutral">Neutral</option>
          <option value="negative">Negative</option>
        </select>
        <select
          value={sourceType}
          onChange={(e) => {
            setOffset(0);
            setSourceType(e.target.value);
          }}
          className="sp-input"
        >
          <option value="">All Sources</option>
          <option value="reviews">Reviews</option>
          <option value="forum">Forum</option>
          <option value="news">News</option>
          <option value="reddit">Reddit</option>
          <option value="youtube">YouTube</option>
          <option value="rss">RSS</option>
          <option value="manual">Manual</option>
        </select>
        <input
          value={hashtag}
          onChange={(e) => {
            setOffset(0);
            setHashtag(e.target.value);
          }}
          placeholder="Filter hashtag (e.g. WinterPulse26)"
          className="sp-input"
        />
      </div>

      {isLoading && <LoadingState />}
      {error && <ErrorState message={(error as Error).message} />}

      {data && (
        <div className="sp-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Source</th>
                  <th className="px-4 py-3 font-medium">Content</th>
                  <th className="px-4 py-3 font-medium">Sentiment</th>
                  <th className="px-4 py-3 font-medium">Emotion</th>
                  <th className="px-4 py-3 font-medium">Published</th>
                  <th className="px-4 py-3 text-right font-medium">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((item: any) => (
                  <tr key={item.id} className="hover:bg-slate-50">
                    <td className="whitespace-nowrap px-4 py-3">
                      <div className="font-medium text-slate-800">{item.source_type}</div>
                      {item.is_synthetic && <Badge variant="amber">Synthetic</Badge>}
                    </td>
                    <td className="max-w-md px-4 py-3">
                      {item.title && <div className="font-medium text-slate-900">{item.title}</div>}
                      <div className="line-clamp-2 text-slate-600">{item.original_text}</div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <SentimentBadge label={item.sentiment} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-600">{item.emotion || '—'}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-500">
                      {String(item.published_at).slice(0, 10)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      <button
                        onClick={() => setSelected(item)}
                        className="font-medium text-indigo-600 hover:underline"
                      >
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-500">
            <span>
              Showing {data.total === 0 ? 0 : offset + 1}–{Math.min(offset + limit, data.total)} of {data.total}
            </span>
            <div className="flex gap-2">
              <button
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - limit))}
                className="sp-btn-secondary py-1 text-xs"
              >
                Previous
              </button>
              <button
                disabled={offset + limit >= data.total}
                onClick={() => setOffset(offset + limit)}
                className="sp-btn-secondary py-1 text-xs"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {selected && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/30">
          <div className="flex h-full w-full max-w-lg flex-col bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
              <h3 className="text-sm font-semibold text-slate-900">Record Inspection</h3>
              <button onClick={() => setSelected(null)} className="rounded p-1 hover:bg-slate-100">
                <X className="h-4 w-4 text-slate-500" />
              </button>
            </div>
            <div className="flex-1 space-y-4 overflow-y-auto p-6 text-xs">
              <div>
                <div className="font-semibold text-slate-500">Original Text</div>
                <p className="mt-1 rounded-lg bg-slate-50 p-3 text-slate-800">{selected.original_text}</p>
              </div>
              <div>
                <div className="font-semibold text-slate-500">Processed / Cleaned Text</div>
                <p className="mt-1 rounded-lg border border-slate-200 p-3 text-slate-700">{selected.cleaned_text || '—'}</p>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg border border-slate-200 p-3">
                  <div className="text-slate-500">Sentiment</div>
                  <div className="mt-1"><SentimentBadge label={selected.sentiment} /></div>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <div className="text-slate-500">Confidence / Language</div>
                  <div className="mt-1 font-medium text-slate-800">
                    {selected.sentiment_confidence ?? '—'} · {selected.language || '—'}
                  </div>
                </div>
              </div>
              <div>
                <div className="font-semibold text-slate-500">Hashtags</div>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {(selected.hashtags || []).length === 0 ? (
                    <span className="text-slate-400">None</span>
                  ) : (
                    selected.hashtags.map((t: string) => <Badge key={t} variant="indigo">#{t}</Badge>)
                  )}
                </div>
              </div>
              <div>
                <div className="font-semibold text-slate-500">Public Engagement Metrics (null = not provided)</div>
                <pre className="mt-1 rounded-lg bg-slate-50 p-3 text-[11px] text-slate-700">
                  {JSON.stringify(selected.engagement, null, 2)}
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
