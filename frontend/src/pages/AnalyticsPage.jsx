import { useCallback, useEffect, useState } from 'react';
import {
  Award,
  BarChart3,
  CheckCircle2,
  Clock,
  Plus,
  RefreshCw,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import { fetchAnalytics, logStudySession } from '../services/analyticsService';

function MetricTile({ label, value, helper, icon, accent }) {
  const Icon = icon;
  return (
    <Card className="flex items-start justify-between gap-3">
      <div>
        <p className="text-sm font-medium text-slate-500">{label}</p>
        <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
        {helper && <p className="mt-1 text-xs text-slate-500">{helper}</p>}
      </div>
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${accent}`}>
        <Icon className="h-5 w-5" />
      </div>
    </Card>
  );
}

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [logMinutes, setLogMinutes] = useState(30);
  const [logModule, setLogModule] = useState('revision');
  const [logging, setLogging] = useState(false);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchAnalytics();
      setAnalytics(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  async function handleLogSession(e) {
    e.preventDefault();
    setLogging(true);
    setError('');
    try {
      await logStudySession({ module: logModule, durationMinutes: logMinutes });
      await loadAnalytics();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLogging(false);
    }
  }

  const hasChartData =
    (analytics?.score_trend?.length || 0) > 0 || (analytics?.topic_stats?.length || 0) > 0;

  return (
    <AppShell
      title="Learning Analytics"
      subtitle="Track your study time, quiz score trends, topic accuracy, and weak subjects."
    >
      <div className="space-y-6">
        {error && (
          <Alert variant="error" title="Could not load analytics">
            <div className="space-y-2">
              <p>{error}</p>
              <Button variant="secondary" onClick={loadAnalytics} className="px-3 py-1.5 text-xs">
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </Button>
            </div>
          </Alert>
        )}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-16">
            <Spinner />
            <span className="text-sm text-slate-600">Computing learning analytics...</span>
          </Card>
        ) : (
          <>
            {/* Summary KPIs */}
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MetricTile
                label="Tracked Study Time"
                value={`${analytics?.total_study_minutes ?? 0} min`}
                helper="Sessions, quizzes & tasks"
                icon={Clock}
                accent="bg-brand-50 text-brand-600"
              />
              <MetricTile
                label="Average Score"
                value={
                  analytics?.average_score !== null && analytics?.average_score !== undefined
                    ? `${analytics.average_score}%`
                    : '—'
                }
                helper={`${analytics?.total_quizzes ?? 0} completed quizzes`}
                icon={Award}
                accent="bg-emerald-50 text-emerald-600"
              />
              <MetricTile
                label="Score Improvement"
                value={
                  analytics?.improvement_delta !== null && analytics?.improvement_delta !== undefined
                    ? `${analytics.improvement_delta >= 0 ? '+' : ''}${analytics.improvement_delta}%`
                    : '—'
                }
                helper="Recent vs earlier attempts"
                icon={TrendingUp}
                accent="bg-indigo-50 text-indigo-600"
              />
              <MetricTile
                label="Task Completion"
                value={`${analytics?.task_completion_rate ?? 0}%`}
                helper="Study planner adherence"
                icon={CheckCircle2}
                accent="bg-amber-50 text-amber-600"
              />
            </div>

            {/* Log Study Session */}
            <Card>
              <form
                onSubmit={handleLogSession}
                className="flex flex-wrap items-end gap-3"
              >
                <div className="space-y-1">
                  <label htmlFor="log-module" className="block text-xs font-semibold text-slate-600">
                    Study Activity
                  </label>
                  <select
                    id="log-module"
                    value={logModule}
                    onChange={(e) => setLogModule(e.target.value)}
                    className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900"
                  >
                    <option value="revision">General Revision</option>
                    <option value="summaries">Reading Summaries</option>
                    <option value="flashcards">Flashcard Practice</option>
                    <option value="assistant">AI Tutor Session</option>
                  </select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="log-mins" className="block text-xs font-semibold text-slate-600">
                    Minutes Studied
                  </label>
                  <input
                    id="log-mins"
                    type="number"
                    min={1}
                    max={720}
                    value={logMinutes}
                    onChange={(e) => setLogMinutes(e.target.value)}
                    className="w-28 rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
                  />
                </div>
                <Button type="submit" variant="secondary" loading={logging}>
                  <Plus className="h-4 w-4" />
                  Log Study Time
                </Button>
              </form>
            </Card>

            {!hasChartData ? (
              <EmptyState
                icon={BarChart3}
                title="Not enough quiz data for charts yet"
                description="Complete at least one quiz to visualize score trends, topic accuracy, and weak/strong subjects."
              />
            ) : (
              <>
                {/* Charts Grid */}
                <div className="grid gap-6 lg:grid-cols-2">
                  <Card className="space-y-4">
                    <h2 className="text-base font-semibold text-slate-900">Quiz Score Trend</h2>
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={analytics.score_trend}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                          <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                          <Tooltip />
                          <Line
                            type="monotone"
                            dataKey="score"
                            stroke="#4f46e5"
                            strokeWidth={2.5}
                            dot={{ r: 4 }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>

                  <Card className="space-y-4">
                    <h2 className="text-base font-semibold text-slate-900">
                      Topic-Wise Accuracy (%)
                    </h2>
                    <div className="h-64 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={analytics.topic_stats}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                          <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                          <Tooltip />
                          <Bar dataKey="accuracy" fill="#6366f1" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                </div>

                {/* Topic Classification & Weekly Progress */}
                <div className="grid gap-6 lg:grid-cols-2">
                  <Card className="space-y-3">
                    <h2 className="text-base font-semibold text-slate-900">
                      Topic Performance Breakdown
                    </h2>
                    <ul className="divide-y divide-slate-100">
                      {analytics.topic_stats.map((t) => (
                        <li key={t.topic} className="flex items-center justify-between gap-3 py-2.5">
                          <div>
                            <p className="text-sm font-medium text-slate-900">{t.topic}</p>
                            <p className="text-xs text-slate-500">
                              {t.correct}/{t.total} answered correctly ({t.accuracy}%)
                            </p>
                          </div>
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              t.classification === 'weak'
                                ? 'bg-rose-50 text-rose-700'
                                : t.classification === 'strong'
                                  ? 'bg-emerald-50 text-emerald-700'
                                  : t.classification === 'not_enough_data'
                                    ? 'bg-slate-100 text-slate-600'
                                    : 'bg-amber-50 text-amber-700'
                            }`}
                          >
                            {t.classification === 'not_enough_data'
                              ? 'Not enough data'
                              : t.classification}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </Card>

                  <Card className="space-y-4">
                    <h2 className="text-base font-semibold text-slate-900">Weekly Progress</h2>
                    {analytics.weekly_progress?.length > 0 ? (
                      <div className="h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={analytics.weekly_progress}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                            <XAxis dataKey="week" tick={{ fontSize: 12 }} />
                            <YAxis tick={{ fontSize: 12 }} />
                            <Tooltip />
                            <Bar
                              dataKey="avg_score"
                              name="Avg Score %"
                              fill="#10b981"
                              radius={[6, 6, 0, 0]}
                            />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    ) : (
                      <p className="text-sm text-slate-500">
                        Weekly data will appear as you complete quizzes and study tasks.
                      </p>
                    )}
                  </Card>
                </div>
              </>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
