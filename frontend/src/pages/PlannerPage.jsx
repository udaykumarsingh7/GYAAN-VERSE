import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CalendarDays,
  CheckCircle2,
  Circle,
  Lightbulb,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Input, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import {
  createPlannerTask,
  deletePlannerTask,
  fetchRecommendations,
  generateSchedule,
  listPlannerTasks,
  updatePlannerTask,
} from '../services/plannerService';

const TODAY_ISO = new Date().toISOString().slice(0, 10);

export default function PlannerPage() {
  const [tasks, setTasks] = useState([]);
  const [summary, setSummary] = useState({ total: 0, completed: 0, pending: 0, completion_rate: 0 });
  const [recommendations, setRecommendations] = useState([]);
  const [days, setDays] = useState(7);
  const [newTask, setNewTask] = useState({
    title: '',
    task_date: TODAY_ISO,
    start_time: '18:00',
    duration_minutes: 45,
    topic: '',
    priority: 'medium',
  });
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [taskData, recData] = await Promise.all([listPlannerTasks(), fetchRecommendations()]);
      setTasks(taskData.tasks || []);
      setSummary(taskData.summary || { total: 0, completed: 0, pending: 0, completion_rate: 0 });
      setRecommendations(recData.recommendations || []);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function handleGenerateSchedule() {
    setError('');
    setGenerating(true);
    try {
      await generateSchedule(days);
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function handleCreateTask(e) {
    e.preventDefault();
    if (!newTask.title.trim()) {
      setError('Please enter a task title.');
      return;
    }
    setError('');
    setCreating(true);
    try {
      await createPlannerTask({
        ...newTask,
        title: newTask.title.trim(),
        duration_minutes: Number(newTask.duration_minutes),
      });
      setNewTask((p) => ({ ...p, title: '', topic: '' }));
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setCreating(false);
    }
  }

  async function handleToggleComplete(task) {
    const nextStatus = task.status === 'completed' ? 'pending' : 'completed';
    try {
      await updatePlannerTask(task.id, { status: nextStatus });
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function handleDelete(id) {
    try {
      await deletePlannerTask(id);
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  // Group tasks by date
  const grouped = tasks.reduce((acc, task) => {
    const key = task.task_date || 'Unscheduled';
    if (!acc[key]) acc[key] = [];
    acc[key].push(task);
    return acc;
  }, {});

  return (
    <AppShell
      title="Study Planner"
      subtitle="Personalized daily and weekly study schedules driven by your exam dates and weak topics."
    >
      <div className="space-y-6">
        {/* Progress & Auto-Schedule Bar */}
        <Card className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <p className="text-sm font-semibold text-slate-900">
              Completion Rate: {summary.completion_rate}% ({summary.completed}/{summary.total} tasks)
            </p>
            <p className="text-xs text-slate-500">
              Set exam dates & daily study goal in{' '}
              <Link to="/profile" className="font-semibold text-brand-600 hover:underline">
                Profile & Settings
              </Link>
              .
            </p>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              aria-label="Schedule duration"
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900"
            >
              <option value={1}>Daily (1 day)</option>
              <option value={7}>Weekly (7 days)</option>
              <option value={14}>2 Weeks (14 days)</option>
            </select>
            <Button onClick={handleGenerateSchedule} loading={generating}>
              <Sparkles className="h-4 w-4" />
              Generate Schedule
            </Button>
          </div>
        </Card>

        {error && <Alert variant="error">{error}</Alert>}

        {/* Recommendations */}
        {recommendations.length > 0 && (
          <Card className="space-y-3">
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4 w-4 text-amber-600" />
              <h2 className="text-base font-semibold text-slate-900">
                Personalized Revision Recommendations
              </h2>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {recommendations.map((rec) => (
                <div
                  key={rec.topic}
                  className="rounded-xl border border-amber-200/80 bg-amber-50/50 p-3.5 space-y-2"
                >
                  <p className="text-sm font-semibold text-slate-900">{rec.topic}</p>
                  <p className="text-xs text-slate-600">{rec.message}</p>
                  <div className="flex flex-wrap gap-2">
                    {(rec.actions || []).map((act) => (
                      <Link
                        key={act.label}
                        to={act.route}
                        className="rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100"
                      >
                        {act.label}
                      </Link>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Add Manual Task */}
        <Card>
          <form
            onSubmit={handleCreateTask}
            className="grid gap-3 sm:grid-cols-2 lg:grid-cols-[1fr_150px_120px_110px_auto] lg:items-end"
          >
            <Input
              id="task-title"
              label="Add study task"
              placeholder="e.g., Revise Deadlock Prevention"
              value={newTask.title}
              onChange={(e) => setNewTask((p) => ({ ...p, title: e.target.value }))}
            />
            <Input
              id="task-date"
              label="Date"
              type="date"
              value={newTask.task_date}
              onChange={(e) => setNewTask((p) => ({ ...p, task_date: e.target.value }))}
            />
            <Input
              id="task-time"
              label="Start time"
              type="time"
              value={newTask.start_time}
              onChange={(e) => setNewTask((p) => ({ ...p, start_time: e.target.value }))}
            />
            <Input
              id="task-duration"
              label="Minutes"
              type="number"
              min={5}
              max={480}
              value={newTask.duration_minutes}
              onChange={(e) => setNewTask((p) => ({ ...p, duration_minutes: e.target.value }))}
            />
            <Button type="submit" loading={creating}>
              <Plus className="h-4 w-4" />
              Add Task
            </Button>
          </form>
        </Card>

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-14">
            <Spinner />
            <span className="text-sm text-slate-600">Loading study schedule...</span>
          </Card>
        ) : tasks.length === 0 ? (
          <EmptyState
            icon={CalendarDays}
            title="No study tasks scheduled yet"
            description="Click Generate Schedule above to build a personalized plan, or add a custom study task."
          />
        ) : (
          <div className="space-y-4">
            {Object.entries(grouped).map(([dateKey, dayTasks]) => (
              <Card key={dateKey} className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">{dateKey}</h3>
                <ul className="divide-y divide-slate-100">
                  {dayTasks.map((task) => {
                    const done = task.status === 'completed';
                    return (
                      <li key={task.id} className="flex items-center justify-between gap-3 py-2.5">
                        <button
                          type="button"
                          onClick={() => handleToggleComplete(task)}
                          className="flex min-w-0 flex-1 items-center gap-3 text-left"
                        >
                          {done ? (
                            <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
                          ) : (
                            <Circle className="h-5 w-5 shrink-0 text-slate-300" />
                          )}
                          <div className="min-w-0">
                            <p
                              className={`truncate text-sm font-medium ${
                                done ? 'line-through text-slate-400' : 'text-slate-900'
                              }`}
                            >
                              {task.title}
                            </p>
                            <p className="text-xs text-slate-500">
                              {task.start_time ? `${task.start_time} · ` : ''}
                              {task.duration_minutes} min ·{' '}
                              <span className="capitalize">{task.priority}</span> priority
                            </p>
                          </div>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(task.id)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          aria-label={`Delete ${task.title}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
