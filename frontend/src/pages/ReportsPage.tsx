import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FilePlus2 } from 'lucide-react';
import { apiRequest, downloadFile } from '../services/apiClient';
import { Badge, LoadingState, PageHeader } from '../components/ui';

export const ReportsPage: React.FC = () => {
  const qc = useQueryClient();
  const [title, setTitle] = useState('Executive Intelligence Digest');
  const [reportType, setReportType] = useState('executive');
  const [reportFormat, setReportFormat] = useState('pdf');

  const reports = useQuery({ queryKey: ['reports'], queryFn: () => apiRequest('/reports') });

  const create = useMutation({
    mutationFn: () =>
      apiRequest('/reports', {
        method: 'POST',
        body: JSON.stringify({ title, report_type: reportType, report_format: reportFormat }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['reports'] }),
  });

  if (reports.isLoading) return <LoadingState label="Loading reports..." />;

  return (
    <div>
      <PageHeader
        title="Reports & Exports"
        subtitle="Generate reproducible analytics snapshots and export directly to PDF, Excel (XLSX), CSV, or JSON."
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (title.trim()) create.mutate();
        }}
        className="sp-card mb-6 grid grid-cols-1 gap-3 p-4 md:grid-cols-4"
      >
        <input value={title} onChange={(e) => setTitle(e.target.value)} className="sp-input" placeholder="Report title" required />
        <select value={reportType} onChange={(e) => setReportType(e.target.value)} className="sp-input">
          <option value="executive">Executive</option>
          <option value="sentiment">Sentiment</option>
          <option value="trends">Trending Topics</option>
          <option value="brand">Brand Monitoring</option>
          <option value="competitor">Competitor Analysis</option>
          <option value="campaign">Campaign Performance</option>
        </select>
        <select value={reportFormat} onChange={(e) => setReportFormat(e.target.value)} className="sp-input">
          <option value="pdf">PDF</option>
          <option value="xlsx">Excel (XLSX)</option>
          <option value="csv">CSV</option>
          <option value="json">JSON</option>
        </select>
        <button type="submit" disabled={create.isPending} className="sp-btn-primary">
          <FilePlus2 className="h-3.5 w-3.5" />
          Generate Report
        </button>
      </form>

      <div className="sp-card overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
            <tr>
              <th className="px-4 py-3 font-medium">Title</th>
              <th className="px-4 py-3 font-medium">Type</th>
              <th className="px-4 py-3 font-medium">Records</th>
              <th className="px-4 py-3 font-medium">Generated</th>
              <th className="px-4 py-3 text-right font-medium">Download</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(reports.data || []).map((r: any) => (
              <tr key={r.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-medium text-slate-900">{r.title}</td>
                <td className="px-4 py-3"><Badge>{r.report_type}</Badge></td>
                <td className="px-4 py-3 tabular-nums">{r.record_count}</td>
                <td className="px-4 py-3 text-slate-500">{String(r.created_at).slice(0, 16).replace('T', ' ')}</td>
                <td className="space-x-2 px-4 py-3 text-right">
                  {(['pdf', 'xlsx', 'csv', 'json'] as const).map((fmt) => (
                    <button
                      key={fmt}
                      onClick={() => downloadFile(`/reports/${r.id}/download?fmt=${fmt}`, `${r.title.replace(/\W+/g, '_')}.${fmt}`)}
                      className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-[11px] font-medium uppercase text-slate-700 hover:bg-slate-100"
                    >
                      <Download className="h-3 w-3" /> {fmt}
                    </button>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
