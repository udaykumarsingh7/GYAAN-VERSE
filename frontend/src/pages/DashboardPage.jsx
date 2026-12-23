import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Award,
  CalendarClock,
  CheckCircle2,
  FileText,
  HelpCircle,
  RefreshCw,
  TrendingUp,
} from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, Spinner } from '../components/common/UI';
import { useAuth } from '../context/AuthContext';
import { getApiErrorMessage } from '../services/api';
import { fetchDashboard } from '../services/dashboardService';
import heroIllustration from '../assets/hero-illustration.png';

function StatCard({ label, value, helper, icon, accent }) {
  const Icon = icon;
  return (
    <Card className="card-tactile-hover flex items-start justify-between gap-4">
      <div>
        <p className="text-sm font-medium text-[#646E68]">{label}</p>
        <p className="mt-2 font-serif text-3xl font-bold tracking-tight text-[#1E2421]">{value}</p>
        {helper && <p className="mt-1 text-xs text-[#646E68]">{helper}</p>}
      </div>
      <div
        className={`icon-badge-3d flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${accent}`}
      >
        <Icon className="h-5 w-5" />
      </div>
    </Card>
  );
}

export default function DashboardPage() {
  const { user, profile } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchDashboard();
      setDashboard(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const firstName =
    (profile?.full_name || user?.user_metadata?.full_name || user?.email || 'Student')
      .split(' ')[0]
      .split('@')[0];

  return (
    <AppShell
      title={`Welcome back, ${firstName}`}
      subtitle="Here is an overview of your study materials, quizzes, and upcoming tasks."
    >
      {loading ? (
        <Card className="flex items-center justify-center gap-3 py-16">
          <Spinner />
          <span className="text-sm text-[#646E68]">Loading your dashboard...</span>
        </Card>
      ) : error ? (
        <Alert variant="error" title="Could not load dashboard">
          <div className="space-y-2">
            <p>{error}</p>
            <Button variant="secondary" onClick={loadDashboard} className="px-3 py-1.5 text-xs">
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </Button>
          </div>
        </Alert>
      ) : (
        <div className="space-y-6">
          {/* Editorial Hero Banner */}
          <Card className="overflow-hidden bg-gradient-to-br from-[#FCFBF7] via-[#FBF8F1] to-[#F3ECE0] p-6 sm:p-8">
            <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
              <div className="max-w-xl space-y-3">
                <h2 className="font-serif text-2xl font-bold leading-tight tracking-tight text-[#1E2421] sm:text-3xl lg:text-4xl">
                  One world. Millions of minds. Infinite ways to learn.
                </h2>
                <p className="text-sm leading-relaxed text-[#5C6560] sm:text-base">
                  Your personalized space to organize study materials, track progress, and master
                  new concepts.
                </p>
              </div>
              <img
                src={heroIllustration}
                alt="Editorial illustration of globe, books, and study notebook"
                className="h-40 w-auto shrink-0 select-none object-contain mix-blend-multiply sm:h-44"
              />
            </div>
          </Card>

          {/* 4 KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Uploaded Documents"
              value={dashboard?.total_documents ?? 0}
              helper="PDFs in your library"
              icon={FileText}
              accent="border-[#2E5749]/25 bg-gradient-to-br from-[#E7EFEA] to-[#D5E3DB] text-[#18332A]"
            />
            <StatCard
              label="Completed Quizzes"
              value={dashboard?.completed_quizzes ?? 0}
              helper="Submitted assessments"
              icon={HelpCircle}
              accent="border-[#4A6B5D]/25 bg-gradient-to-br from-[#EBF2ED] to-[#D7E5DC] text-[#2B5446]"
            />
            <StatCard
              label="Average Quiz Score"
              value={
                dashboard?.average_score !== null && dashboard?.average_score !== undefined
                  ? `${dashboard.average_score}%`
                  : '—'
              }
              helper={
                dashboard?.completed_quizzes ? 'Across submitted quizzes' : 'Take a quiz to see score'
              }
              icon={Award}
              accent="border-[#D99B38]/30 bg-gradient-to-br from-[#FDF3DF] to-[#F7E2B8] text-[#9C6A1C]"
            />
            <StatCard
              label="Learning Progress"
              value={`${dashboard?.learning_progress ?? 0}%`}
              helper="Study tasks completed"
              icon={TrendingUp}
              accent="border-[#C95D3B]/25 bg-gradient-to-br from-[#FBECE6] to-[#F5D6C9] text-[#B04B2C]"
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Weak Topics */}
            <Card className="card-tactile-hover space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-[#C95D3B]" />
                  <h2 className="font-serif text-base font-semibold text-[#1E2421]">Weak Topics</h2>
                </div>
                <Link
                  to="/analytics"
                  className="text-xs font-semibold text-brand-600 hover:text-brand-700"
                >
                  View analytics
                </Link>
              </div>
              {dashboard?.weak_topics?.length > 0 ? (
                <div className="recessed-box flex flex-wrap gap-2 rounded-xl p-4">
                  {dashboard.weak_topics.map((topic) => (
                    <span
                      key={topic}
                      className="rounded-full border border-[#E5B8A8] bg-[#FCFBF7] px-3 py-1 text-xs font-medium text-[#9B3E22] shadow-sm"
                    >
                      {topic}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="recessed-box rounded-xl px-4 py-5 text-sm text-[#5C6560]">
                  No weak topics flagged yet. Complete quizzes to identify areas that need extra
                  revision.
                </p>
              )}
            </Card>

            {/* Upcoming Study Tasks */}
            <Card className="card-tactile-hover space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CalendarClock className="h-4 w-4 text-[#C95D3B]" />
                  <h2 className="font-serif text-base font-semibold text-[#1E2421]">
                    Upcoming Study Tasks
                  </h2>
                </div>
                <Link
                  to="/planner"
                  className="text-xs font-semibold text-brand-600 hover:text-brand-700"
                >
                  Open planner
                </Link>
              </div>
              {dashboard?.upcoming_tasks?.length > 0 ? (
                <ul className="recessed-box divide-y divide-[#E3DAC9] rounded-xl px-4">
                  {dashboard.upcoming_tasks.map((task) => (
                    <li key={task.id} className="flex items-center justify-between gap-3 py-2.5">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-[#1E2421]">{task.title}</p>
                        <p className="text-xs text-[#646E68]">
                          {task.task_date} · {task.duration_minutes} min
                        </p>
                      </div>
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-[#8D9992]" />
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="recessed-box rounded-xl px-4 py-5 text-sm text-[#5C6560]">
                  No upcoming study tasks scheduled. Add exam dates in Profile or open Study Planner
                  to create tasks.
                </p>
              )}
            </Card>
          </div>

          {/* Recent Activity */}
          <Card className="card-tactile-hover space-y-4">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-[#C95D3B]" />
              <h2 className="font-serif text-base font-semibold text-[#1E2421]">Recent Activity</h2>
            </div>
            {dashboard?.recent_activities?.length > 0 ? (
              <ul className="divide-y divide-[#EBE3D5]">
                {dashboard.recent_activities.map((item) => (
                  <li key={item.id} className="flex items-center justify-between gap-3 py-2.5">
                    <span className="text-sm text-[#2C332F]">{item.title}</span>
                    <span className="text-xs text-[#646E68]">
                      {item.created_at ? new Date(item.created_at).toLocaleDateString() : ''}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="recessed-box rounded-xl px-4 py-5 text-sm text-[#5C6560]">
                Your recent uploads, summaries, flashcards, and quiz attempts will appear here.
              </p>
            )}
          </Card>
        </div>
      )}
    </AppShell>
  );
}
