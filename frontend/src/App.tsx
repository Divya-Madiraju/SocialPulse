import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './hooks/useAuth';
import { AppShell } from './layouts/AppShell';
import { LoadingState } from './components/ui';
import { LoginPage, RegisterPage } from './pages/AuthPages';
import { DashboardPage } from './pages/DashboardPage';
import { DataExplorerPage } from './pages/DataExplorerPage';
import { SentimentPage } from './pages/SentimentPage';
import { TrendsPage } from './pages/TrendsPage';
import { KeywordsEntitiesPage } from './pages/KeywordsEntitiesPage';
import { BrandsPage } from './pages/BrandsPage';
import { CampaignsPage } from './pages/CampaignsPage';
import { AudienceKpisPage } from './pages/AudienceKpisPage';
import { MlWorkspacePage } from './pages/MlWorkspacePage';
import { DataSourcesPage } from './pages/DataSourcesPage';
import { ReportsPage } from './pages/ReportsPage';
import { AdminPage } from './pages/AdminPage';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10"><LoadingState label="Restoring session..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="explorer" element={<DataExplorerPage />} />
        <Route path="sentiment" element={<SentimentPage />} />
        <Route path="trends" element={<TrendsPage />} />
        <Route path="keywords" element={<KeywordsEntitiesPage />} />
        <Route path="brands" element={<BrandsPage />} />
        <Route path="campaigns" element={<CampaignsPage />} />
        <Route path="audience" element={<AudienceKpisPage />} />
        <Route path="ml" element={<MlWorkspacePage />} />
        <Route path="sources" element={<DataSourcesPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="admin" element={<AdminPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
