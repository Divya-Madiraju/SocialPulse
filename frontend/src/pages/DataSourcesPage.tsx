import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Upload } from 'lucide-react';
import { apiRequest } from '../services/apiClient';
import { Badge, KpiCard, LoadingState, PageHeader } from '../components/ui';

export const DataSourcesPage: React.FC = () => {
  const qc = useQueryClient();
  const [sourceName, setSourceName] = useState('Uploaded Public Dataset');
  const [isSynthetic, setIsSynthetic] = useState(true);
  const [manualText, setManualText] = useState('');
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);

  const sources = useQuery({ queryKey: ['sources'], queryFn: () => apiRequest('/sources') });
  const jobs = useQuery({ queryKey: ['jobs'], queryFn: () => apiRequest('/jobs') });
  const quality = useQuery({ queryKey: ['quality'], queryFn: () => apiRequest('/quality/overview') });

  const uploadFile = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData();
      form.append('file', file);
      form.append('source_name', sourceName);
      form.append('is_synthetic', String(isSynthetic));
      return apiRequest('/imports/upload', { method: 'POST', body: form });
    },
    onSuccess: (res) => {
      setUploadMsg(`Ingested ${res.accepted} records (${res.duplicates} duplicates, ${res.rejected} rejected).`);
      qc.invalidateQueries({ queryKey: ['sources'] });
      qc.invalidateQueries({ queryKey: ['jobs'] });
      qc.invalidateQueries({ queryKey: ['quality'] });
      qc.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
  });

  const submitManual = useMutation({
    mutationFn: () =>
      apiRequest('/imports/manual', {
        method: 'POST',
        body: JSON.stringify({
          source_name: 'Manual Submissions',
          texts: manualText.split('\n').filter((l) => l.trim()),
          is_synthetic: isSynthetic,
        }),
      }),
    onSuccess: (res) => {
      setManualText('');
      setUploadMsg(`Imported ${res.accepted} manual text entries.`);
      qc.invalidateQueries({ queryKey: ['jobs'] });
      qc.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
  });

  if (sources.isLoading) return <LoadingState label="Loading data sources..." />;

  return (
    <div>
      <PageHeader
        title="Data Sources & Ingestion"
        subtitle="Upload CSV/JSON/TXT datasets, monitor ETL collection jobs, and inspect data quality metrics."
      />

      {quality.data && (
        <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard label="Total Records" value={quality.data.total_records} />
          <KpiCard label="Avg Quality Score" value={quality.data.avg_quality_score} hint="0.0 - 1.0 scale" />
          <KpiCard label="Job Success Rate" value={`${quality.data.job_success_rate_pct}%`} />
          <KpiCard label="Duplicates Prevented" value={quality.data.duplicates_prevented} />
        </div>
      )}

      {uploadMsg && (
        <div className="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          {uploadMsg}
        </div>
      )}

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Upload CSV / JSON / TXT Dataset</h2>
          <div className="space-y-3 text-xs">
            <input value={sourceName} onChange={(e) => setSourceName(e.target.value)} className="sp-input" placeholder="Source label" />
            <label className="flex items-center gap-2 text-slate-700">
              <input type="checkbox" checked={isSynthetic} onChange={(e) => setIsSynthetic(e.target.checked)} />
              Mark dataset as synthetic sample data (not live social activity)
            </label>
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center hover:border-slate-400">
              <Upload className="h-6 w-6 text-slate-400" />
              <span className="mt-2 font-medium text-slate-700">Choose CSV, JSON, or TXT file</span>
              <span className="mt-0.5 text-[11px] text-slate-500">Max 25 MB · Automatic deduplication &amp; preprocessing</span>
              <input
                type="file"
                accept=".csv,.json,.txt"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) uploadFile.mutate(file);
                }}
              />
            </label>
          </div>
        </div>

        <div className="sp-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Manual Text Import</h2>
          <textarea
            rows={6}
            value={manualText}
            onChange={(e) => setManualText(e.target.value)}
            placeholder="Paste one public text entry per line..."
            className="sp-input mb-3"
          />
          <button onClick={() => manualText.trim() && submitManual.mutate()} disabled={submitManual.isPending} className="sp-btn-primary">
            Import Entries
          </button>
        </div>
      </div>

      <div className="sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Recent Ingestion Jobs</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Job Type</th>
                <th className="pb-2 font-medium">Status</th>
                <th className="pb-2 text-right font-medium">Received</th>
                <th className="pb-2 text-right font-medium">Accepted</th>
                <th className="pb-2 text-right font-medium">Duplicates</th>
                <th className="pb-2 text-right font-medium">Rejected</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(jobs.data || []).map((j: any) => (
                <tr key={j.id}>
                  <td className="py-2 font-medium text-slate-800">{j.job_type}</td>
                  <td className="py-2"><Badge variant={j.status === 'completed' ? 'green' : j.status === 'failed' ? 'red' : 'amber'}>{j.status}</Badge></td>
                  <td className="py-2 text-right tabular-nums">{j.records_received}</td>
                  <td className="py-2 text-right tabular-nums">{j.records_accepted}</td>
                  <td className="py-2 text-right tabular-nums">{j.records_duplicates}</td>
                  <td className="py-2 text-right tabular-nums">{j.records_rejected}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
