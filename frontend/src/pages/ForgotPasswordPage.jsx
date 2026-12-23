import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, GraduationCap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Alert, Button, Card, Input } from '../components/common/UI';

export default function ForgotPasswordPage() {
  const { resetPassword, isSupabaseConfigured } = useAuth();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [sent, setSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setSent(false);

    if (!email.trim()) {
      setError('Please enter your account email address.');
      return;
    }

    setSubmitting(true);
    try {
      await resetPassword(email);
      setSent(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 via-brand-50/40 to-slate-100 px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-600 text-white shadow-md">
            <GraduationCap className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Reset your password</h1>
          <p className="mt-1 text-sm text-slate-600">
            Enter your email and we will send you a password reset link.
          </p>
        </div>

        <Card className="space-y-5">
          {!isSupabaseConfigured && (
            <Alert variant="info" title="Supabase setup required">
              Configure <code>frontend/.env</code> with your Supabase URL and Anon Key first.
            </Alert>
          )}
          {error && <Alert variant="error">{error}</Alert>}
          {sent && (
            <Alert variant="success" title="Reset link requested">
              If an account exists for <strong>{email}</strong>, a password reset link has been
              sent to your inbox.
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <Input
              id="reset-email"
              label="Email address"
              type="email"
              autoComplete="email"
              placeholder="student@college.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
            <Button type="submit" loading={submitting} className="w-full">
              Send reset link
            </Button>
          </form>

          <Link
            to="/login"
            className="flex items-center justify-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to sign in
          </Link>
        </Card>
      </div>
    </div>
  );
}
