import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../services/apiClient';
import { Badge, LoadingState, PageHeader } from '../components/ui';

export const AdminPage: React.FC = () => {
  const org = useQuery({ queryKey: ['org-current'], queryFn: () => apiRequest('/orgs/current') });
  const users = useQuery({ queryKey: ['users'], queryFn: () => apiRequest('/users') });
  const roles = useQuery({ queryKey: ['roles'], queryFn: () => apiRequest('/roles') });
  const audit = useQuery({ queryKey: ['audit-logs'], queryFn: () => apiRequest('/audit-logs?limit=25') });
  const health = useQuery({ queryKey: ['health'], queryFn: () => apiRequest('/health') });

  if (org.isLoading) return <LoadingState label="Loading administration workspace..." />;

  return (
    <div>
      <PageHeader
        title="Administration"
        subtitle="Organization settings, RBAC roles, members, immutable audit logs, and system health."
      />

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="sp-card p-5 text-xs">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Organization Profile</h2>
          <dl className="grid grid-cols-2 gap-y-2.5">
            <dt className="text-slate-500">Name</dt>
            <dd className="font-medium text-slate-900">{org.data?.name}</dd>
            <dt className="text-slate-500">Slug</dt>
            <dd className="font-mono text-slate-700">{org.data?.slug}</dd>
            <dt className="text-slate-500">Plan Tier</dt>
            <dd><Badge variant="indigo">{org.data?.plan_tier}</Badge></dd>
            <dt className="text-slate-500">Retention Window</dt>
            <dd>{org.data?.retention_days} days</dd>
          </dl>
        </div>

        <div className="sp-card p-5 text-xs">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">System Health</h2>
          <dl className="grid grid-cols-2 gap-y-2.5">
            <dt className="text-slate-500">API Status</dt>
            <dd><Badge variant={health.data?.status === 'ok' ? 'green' : 'red'}>{health.data?.status || '—'}</Badge></dd>
            <dt className="text-slate-500">Database</dt>
            <dd className="font-medium text-slate-800">{health.data?.database || '—'}</dd>
            <dt className="text-slate-500">Version</dt>
            <dd>{health.data?.version || '—'}</dd>
            <dt className="text-slate-500">RBAC Roles Loaded</dt>
            <dd>{roles.data?.length || 0}</dd>
          </dl>
        </div>
      </div>

      <div className="mb-6 sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Workspace Users ({users.data?.length || 0})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Name</th>
                <th className="pb-2 font-medium">Email</th>
                <th className="pb-2 font-medium">Role</th>
                <th className="pb-2 font-medium">MFA</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(users.data || []).map((u: any) => (
                <tr key={u.id}>
                  <td className="py-2 font-medium text-slate-900">{u.full_name}</td>
                  <td className="py-2 text-slate-600">{u.email}</td>
                  <td className="py-2"><Badge>{u.role}</Badge></td>
                  <td className="py-2"><Badge variant={u.mfa_enabled ? 'green' : 'slate'}>{u.mfa_enabled ? 'Enabled' : 'Off'}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="sp-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Audit Log</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="pb-2 font-medium">Timestamp</th>
                <th className="pb-2 font-medium">Action</th>
                <th className="pb-2 font-medium">Resource</th>
                <th className="pb-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(audit.data?.items || []).map((a: any) => (
                <tr key={a.id}>
                  <td className="py-2 font-mono text-[11px] text-slate-500">{String(a.created_at).slice(0, 19).replace('T', ' ')}</td>
                  <td className="py-2 font-medium text-slate-900">{a.action}</td>
                  <td className="py-2 text-slate-600">{a.resource_type}</td>
                  <td className="py-2"><Badge variant="green">{a.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
