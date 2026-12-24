import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../services/apiClient';
import { Badge, LoadingState, PageHeader } from '../components/ui';

export const KeywordsEntitiesPage: React.FC = () => {
  const [entityType, setEntityType] = useState('');
  const keywords = useQuery({ queryKey: ['keywords'], queryFn: () => apiRequest('/keywords?top_k=25') });
  const hashtags = useQuery({ queryKey: ['hashtags'], queryFn: () => apiRequest('/hashtags?top_k=25') });
  const entities = useQuery({
    queryKey: ['entities', entityType],
    queryFn: () => apiRequest(`/entities${entityType ? `?entity_type=${entityType}` : ''}`),
  });

  if (keywords.isLoading || hashtags.isLoading || entities.isLoading) {
    return <LoadingState label="Loading keyword, hashtag, and entity intelligence..." />;
  }

  return (
    <div>
      <PageHeader
        title="Keywords, Hashtags & Entities"
        subtitle="TF-IDF keyword relevance, hashtag velocity & co-occurrence, and context-aware Named Entity Recognition."
      />

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Top Keywords (TF-IDF)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="pb-2 font-medium">Keyword</th>
                  <th className="pb-2 text-right font-medium">Relevance</th>
                  <th className="pb-2 text-right font-medium">Freq</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(keywords.data?.keywords || []).slice(0, 15).map((k: any) => (
                  <tr key={k.term}>
                    <td className="py-2 font-medium text-slate-900">{k.term}</td>
                    <td className="py-2 text-right tabular-nums text-indigo-700">{k.relevance_score}</td>
                    <td className="py-2 text-right tabular-nums text-slate-600">{k.frequency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">
            Hashtag Leaderboard ({hashtags.data?.total_unique_hashtags || 0} unique)
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="pb-2 font-medium">Hashtag</th>
                  <th className="pb-2 font-medium">Status</th>
                  <th className="pb-2 text-right font-medium">Count</th>
                  <th className="pb-2 text-right font-medium">Growth</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(hashtags.data?.top_hashtags || []).slice(0, 15).map((h: any) => (
                  <tr key={h.tag}>
                    <td className="py-2 font-medium text-slate-900">#{h.tag}</td>
                    <td className="py-2"><Badge variant={h.status === 'emerging' ? 'indigo' : 'slate'}>{h.status}</Badge></td>
                    <td className="py-2 text-right tabular-nums">{h.count}</td>
                    <td className="py-2 text-right tabular-nums">{h.growth_rate_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="sp-card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-slate-900">Extracted Named Entities</h2>
          <select value={entityType} onChange={(e) => setEntityType(e.target.value)} className="sp-input w-48">
            <option value="">All Entity Types</option>
            <option value="BRAND">Brand</option>
            <option value="ORG">Organization</option>
            <option value="PRODUCT">Product</option>
            <option value="LOC">Location</option>
            <option value="EVENT">Event</option>
            <option value="INSTITUTION">Institution</option>
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Entity</th>
                <th className="pb-2 font-medium">Type</th>
                <th className="pb-2 text-right font-medium">Mentions</th>
                <th className="pb-2 text-right font-medium text-emerald-700">Pos</th>
                <th className="pb-2 text-right font-medium text-rose-700">Neg</th>
                <th className="pb-2 text-right font-medium">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(entities.data?.entities || []).map((e: any) => (
                <tr key={`${e.entity_type}-${e.text}`}>
                  <td className="py-2 font-medium text-slate-900">{e.text}</td>
                  <td className="py-2"><Badge>{e.entity_type}</Badge></td>
                  <td className="py-2 text-right tabular-nums">{e.count}</td>
                  <td className="py-2 text-right tabular-nums">{e.positive}</td>
                  <td className="py-2 text-right tabular-nums">{e.negative}</td>
                  <td className="py-2 text-right tabular-nums">{e.avg_confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
