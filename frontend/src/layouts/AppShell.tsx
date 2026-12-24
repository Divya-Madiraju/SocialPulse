import React from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  BrainCircuit,
  Building2,
  Database,
  FileText,
  Hash,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Search,
  Settings,
  SmilePlus,
  TrendingUp,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

const NAV_GROUPS = [
  {
    label: 'Overview',
    items: [
      { to: '/', label: 'Executive Dashboard', icon: LayoutDashboard },
      { to: '/explorer', label: 'Data Explorer', icon: Search },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/sentiment', label: 'Sentiment & Emotion', icon: SmilePlus },
      { to: '/trends', label: 'Trend Intelligence', icon: TrendingUp },
      { to: '/keywords', label: 'Keywords & Entities', icon: Hash },
      { to: '/brands', label: 'Brand & Competitors', icon: Building2 },
      { to: '/campaigns', label: 'Campaigns', icon: Megaphone },
      { to: '/audience', label: 'Audience & KPIs', icon: BarChart3 },
    ],
  },
  {
    label: 'AI & Operations',
    items: [
      { to: '/ml', label: 'NLP & ML Workspace', icon: BrainCircuit },
      { to: '/sources', label: 'Data Sources', icon: Database },
      { to: '/reports', label: 'Reports & Exports', icon: FileText },
      { to: '/admin', label: 'Administration', icon: Settings },
    ],
  },
];

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="fixed inset-y-0 left-0 z-20 flex w-64 flex-col border-r border-slate-200 bg-white">
        <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white">
            <Activity className="h-4 w-4" />
          </div>
          <div>
            <div className="text-sm font-semibold leading-none text-slate-900">SocialPulse</div>
            <div className="mt-0.5 text-[11px] text-slate-500">Intelligence Platform</div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="mb-5">
              <div className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.label}
              </div>
              <div className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={to === '/'}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                        isActive
                          ? 'bg-slate-900 text-white'
                          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-slate-200 p-3">
          <div className="mb-2 rounded-lg bg-slate-50 px-3 py-2">
            <div className="truncate text-xs font-semibold text-slate-800">{user?.full_name}</div>
            <div className="truncate text-[11px] text-slate-500">
              {user?.role.replace('_', ' ')} · {user?.email}
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="flex flex-1 flex-col pl-64">
        <header className="sticky top-0 z-10 flex h-14 items-center justify-between border-b border-slate-200 bg-white/90 px-8 backdrop-blur">
          <div className="text-xs font-medium text-slate-500">
            Enterprise Social Media Analytics &amp; Trend Intelligence
          </div>
          <div className="flex items-center gap-3">
            <NavLink
              to="/brands"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              <Bell className="h-3.5 w-3.5" />
              Alerts
            </NavLink>
          </div>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
