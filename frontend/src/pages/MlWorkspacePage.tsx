import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BrainCircuit, FileText } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, LoadingState, PageHeader } from '../components/ui';

export const MlWorkspacePage: React.FC = () => {
  const qc = useQueryClient();
  const [liveText, setLiveText] = useState('');
  const [liveResult, setLiveResult] = useState<any | null>(null);

  const models = useQuery({ queryKey: ['ml-models'], queryFn: () => apiRequest('/models') });
  const anomalies = useQuery({ queryKey: ['anomalies'], queryFn: () => apiRequest('/anomalies') });
  const spam = useQuery({ queryKey: ['spam'], queryFn: () => apiRequest('/spam') });
  const predictions = useQuery({ queryKey: ['trend-preds'], queryFn: () => apiRequest('/predictions/emerging-trends') });
  const summaries = useQuery({ queryKey: ['summaries'], queryFn: () => apiRequest('/summaries') });

  const benchmark = useMutation({
    mutationFn: () => apiRequest('/models/train-benchmark', { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ml-models'] }),
  });

  const genSummary = useMutation({
    mutationFn: () => apiRequest('/summaries/generate', { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['summaries'] }),
  });

  const analyzeLive = useMutation({
    mutationFn: () => apiRequest('/nlp/analyze-text', { method: 'POST', body: JSON.stringify({ text: liveText }) }),
    onSuccess: (d) => setLiveResult(d),
  });

  if (models.isLoading || anomalies.isLoading) return <LoadingState label="Loading ML & safety intelligence..." />;

  return (
    <div>
      <PageHeader
        title="NLP, ML & Anomaly Workspace"
        subtitle="Train and benchmark classifiers, inspect anomalies & spam signals, and generate traceable discussion summaries."
        actions={
          <>
            <button onClick={() => genSummary.mutate()} disabled={genSummary.isPending} className="sp-btn-secondary">
              <FileText className="h-3.5 w-3.5" />
              {genSummary.isPending ? 'Summarizing...' : 'Generate Summary'}
            </button>
            <button onClick={() => benchmark.mutate()} disabled={benchmark.isPending} className="sp-btn-primary">
              <BrainCircuit className="h-3.5 w-3.5" />
              {benchmark.isPending ? 'Training...' : 'Run Model Benchmark'}
            </button>
          </>
        }
      />

      <div className="mb-6 sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Live Text NLP Sandbox</h2>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            value={liveText}
            onChange={(e) => setLiveText(e.target.value)}
            placeholder="Paste any public text snippet to inspect sentiment, aspects, emotion, and entities..."
            className="sp-input flex-1"
          />
          <button onClick={() => liveText.trim() && analyzeLive.mutate()} className="sp-btn-primary">
            Analyze
          </button>
        </div>
        {liveResult && (
          <div className="mt-4 grid grid-cols-1 gap-3 rounded-lg bg-slate-50 p-4 text-xs md:grid-cols-3">
            <div>
              <div className="font-semibold text-slate-500">Sentiment</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">
                {liveResult.sentiment.label} ({liveResult.sentiment.score}) · conf {liveResult.sentiment.confidence}
              </div>
              <div className="mt-1 text-slate-500">{liveResult.sentiment.explanation}</div>
            </div>
            <div>
              <div className="font-semibold text-slate-500">Primary Emotion</div>
              <div className="mt-1 text-sm font-semibold capitalize text-indigo-700">
                {liveResult.emotion.primary_emotion} ({liveResult.emotion.confidence})
              </div>
            </div>
            <div>
              <div className="font-semibold text-slate-500">Entities</div>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {liveResult.entities.length === 0 ? 'None' : liveResult.entities.map((e: any) => (
                  <Badge key={`${e.entity_type}-${e.text}`}>{e.text} ({e.entity_type})</Badge>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="mb-6 sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Sentiment Model Evaluation History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Model</th>
                <th className="pb-2 font-medium">Dataset</th>
                <th className="pb-2 text-right font-medium">Accuracy</th>
                <th className="pb-2 text-right font-medium">Precision</th>
                <th className="pb-2 text-right font-medium">Recall</th>
                <th className="pb-2 text-right font-medium">F1 (macro)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(models.data?.evaluations || []).slice(0, 8).map((ev: any) => (
                <tr key={ev.id}>
                  <td className="py-2 font-semibold text-slate-900">{ev.model_name}</td>
                  <td className="py-2 text-slate-500">{ev.dataset_name} ({ev.sample_count})</td>
                  <td className="py-2 text-right tabular-nums">{ev.accuracy}</td>
                  <td className="py-2 text-right tabular-nums">{ev.precision_macro}</td>
                  <td className="py-2 text-right tabular-nums">{ev.recall_macro}</td>
                  <td className="py-2 text-right font-semibold tabular-nums text-indigo-700">{ev.f1_macro}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Detected Anomalies (Z-Score &amp; Isolation Forest)</h2>
          <div className="space-y-2.5 text-xs">
            {(anomalies.data?.anomalies || []).slice(0, 6).map((a: any, i: number) => (
              <div key={i} className="rounded-lg border border-slate-200 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{a.anomaly_type}</span>
                  <Badge variant={a.severity === 'critical' ? 'red' : 'amber'}>{a.method}</Badge>
                </div>
                <p className="mt-1 text-slate-600">{a.label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">
            Emerging Trend Forecasts &amp; Spam ({spam.data?.flagged_count || 0} flagged)
          </h2>
          <div className="space-y-2 text-xs">
            {(predictions.data?.predictions || []).slice(0, 6).map((p: any) => (
              <div key={p.term} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                <div>
                  <span className="font-semibold text-slate-900">{p.term}</span>
                  <span className="ml-2 text-slate-500">{p.predicted_direction}</span>
                </div>
                <Badge variant="indigo">Prob {(p.emergence_probability * 100).toFixed(0)}%</Badge>
              </div>
            ))}
          </div>
        </div>
      </div>

      {(summaries.data || []).length > 0 && (
        <div className="sp-card p-5">
          <h2 className="mb-2 text-sm font-semibold text-slate-900">Latest Discussion Summary</h2>
          <p className="text-xs leading-relaxed text-slate-700">{summaries.data[0].summary_text}</p>
          <div className="mt-2 text-[11px] text-slate-500">
            Traceable source record IDs cited: {summaries.data[0].source_record_ids.length}
          </div>
        </div>
      )}
    </div>
  );
};
