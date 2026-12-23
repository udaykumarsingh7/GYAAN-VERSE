import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { GraduationCap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Alert, Button, Card, Input } from '../components/common/UI';

export default function LoginPage() {
  const { login, resendConfirmation, isSupabaseConfigured } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setInfo('');
    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.');
      return;
    }

    setSubmitting(true);
    try {
      await login({ email, password });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    if (!email.trim()) return;
    setResending(true);
    setInfo('');
    try {
      await resendConfirmation(email);
      setInfo(`Confirmation email sent to ${email.trim()}. Check your inbox (and spam folder).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setResending(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 via-brand-50/40 to-slate-100 px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-600 text-white shadow-md">
            <GraduationCap className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Sign in to StudyAI</h1>
          <p className="mt-1 text-sm text-slate-600">
            Turn your PDFs into summaries, flashcards, quizzes, and a study plan.
          </p>
        </div>

        <Card className="space-y-5">
          {!isSupabaseConfigured && (
            <Alert variant="info" title="Supabase setup required">
              Copy <code>frontend/.env.example</code> to <code>frontend/.env</code> and add your
              Supabase URL and Anon Key to enable login and registration.
            </Alert>
          )}

          {error && (
            <Alert variant="error">
              <div className="space-y-2">
                <p>{error}</p>
                {error.toLowerCase().includes('not confirmed') && email.trim() && (
                  <Button
                    type="button"
                    variant="secondary"
                    loading={resending}
                    onClick={handleResend}
                    className="px-3 py-1.5 text-xs"
                  >
                    Resend confirmation email
                  </Button>
                )}
              </div>
            </Alert>
          )}
          {info && <Alert variant="success">{info}</Alert>}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <Input
              id="login-email"
              label="Email address"
              type="email"
              autoComplete="email"
              placeholder="student@college.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <div className="space-y-1.5">
              <Input
                id="login-password"
                label="Password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <div className="flex justify-end">
                <Link
                  to="/forgot-password"
                  className="text-xs font-medium text-brand-600 hover:text-brand-700"
                >
                  Forgot password?
                </Link>
              </div>
            </div>

            <Button type="submit" loading={submitting} className="w-full">
              Sign in
            </Button>
          </form>

          <p className="text-center text-sm text-slate-600">
            New to StudyAI?{' '}
            <Link to="/register" className="font-semibold text-brand-600 hover:text-brand-700">
              Create a student account
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
