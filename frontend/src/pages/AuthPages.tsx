import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, Lock, Mail, User as UserIcon, Building2 } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { ErrorState } from '../components/ui';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [mfaCode, setMfaCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password, mfaCode || undefined);
      navigate('/');
    } catch (err: any) {
      setError(err.message || 'Unable to sign in.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-900 text-white">
            <Activity className="h-5 w-5" />
          </div>
          <h1 className="mt-4 text-2xl font-semibold tracking-tight text-slate-900">Sign in to SocialPulse</h1>
          <p className="mt-1 text-sm text-slate-500">Enterprise social analytics &amp; trend intelligence</p>
        </div>

        <form onSubmit={handleSubmit} className="sp-card space-y-4 p-7">
          {error && <ErrorState message={error} />}
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Work Email</label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="sp-input pl-9"
                placeholder="analyst@company.com"
              />
            </div>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Password</label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="sp-input pl-9"
                placeholder="••••••••"
              />
            </div>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              MFA Code <span className="text-slate-400">(optional, if enabled)</span>
            </label>
            <input
              type="text"
              maxLength={6}
              value={mfaCode}
              onChange={(e) => setMfaCode(e.target.value)}
              className="sp-input tracking-widest"
              placeholder="123456"
            />
          </div>
          <button type="submit" disabled={submitting} className="sp-btn-primary w-full py-2.5">
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
          <p className="text-center text-xs text-slate-500">
            New organization?{' '}
            <Link to="/register" className="font-medium text-indigo-600 hover:underline">
              Create workspace
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [organizationName, setOrganizationName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        full_name: fullName,
        organization_name: organizationName || undefined,
        email,
        password,
      });
      navigate('/');
    } catch (err: any) {
      setError(err.message || 'Unable to create account.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-900 text-white">
            <Activity className="h-5 w-5" />
          </div>
          <h1 className="mt-4 text-2xl font-semibold tracking-tight text-slate-900">Create Workspace</h1>
          <p className="mt-1 text-sm text-slate-500">Launch your isolated SocialPulse organization</p>
        </div>
        <form onSubmit={handleSubmit} className="sp-card space-y-4 p-7">
          {error && <ErrorState message={error} />}
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Full Name</label>
            <div className="relative">
              <UserIcon className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="sp-input pl-9"
                placeholder="Alex Morgan"
              />
            </div>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Organization Name</label>
            <div className="relative">
              <Building2 className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                value={organizationName}
                onChange={(e) => setOrganizationName(e.target.value)}
                className="sp-input pl-9"
                placeholder="Northstar Research"
              />
            </div>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Work Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="sp-input"
              placeholder="alex@company.com"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="sp-input"
              placeholder="••••••••"
            />
          </div>
          <button type="submit" disabled={submitting} className="sp-btn-primary w-full py-2.5">
            {submitting ? 'Creating workspace...' : 'Create Workspace'}
          </button>
          <p className="text-center text-xs text-slate-500">
            Already have an account?{' '}
            <Link to="/login" className="font-medium text-indigo-600 hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
};
