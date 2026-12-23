import { useEffect, useState } from 'react';
import { Calendar, Plus, RefreshCw, Trash2 } from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, Input, Spinner } from '../components/common/UI';
import { useAuth } from '../context/AuthContext';
import { getApiErrorMessage } from '../services/api';
import { updateProfile } from '../services/profileService';

const DEFAULT_TIMEZONE =
  typeof Intl !== 'undefined' ? Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC' : 'UTC';

export default function ProfilePage() {
  const { user, profile, setProfile, profileError, refreshProfile } = useAuth();

  const [form, setForm] = useState({
    full_name: '',
    institution: '',
    semester: '',
    timezone: DEFAULT_TIMEZONE,
    daily_study_minutes: 120,
    exam_dates: [],
  });
  const [newExam, setNewExam] = useState({ subject: '', date: '' });
  const [loading, setLoading] = useState(!profile);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (profile) {
      setForm({
        full_name: profile.full_name || '',
        institution: profile.institution || '',
        semester: profile.semester || '',
        timezone: profile.timezone || DEFAULT_TIMEZONE,
        daily_study_minutes: profile.daily_study_minutes ?? 120,
        exam_dates: Array.isArray(profile.exam_dates) ? profile.exam_dates : [],
      });
      setLoading(false);
    } else if (profileError) {
      setLoading(false);
    }
  }, [profile, profileError]);

  async function handleRetryLoad() {
    setLoading(true);
    setError('');
    await refreshProfile();
    setLoading(false);
  }

  function handleAddExam() {
    setError('');
    if (!newExam.subject.trim() || !newExam.date) {
      setError('Enter both a subject name and exam date before adding.');
      return;
    }
    setForm((prev) => ({
      ...prev,
      exam_dates: [
        ...prev.exam_dates,
        { subject: newExam.subject.trim(), date: newExam.date, document_ids: [] },
      ],
    }));
    setNewExam({ subject: '', date: '' });
  }

  function handleRemoveExam(index) {
    setForm((prev) => ({
      ...prev,
      exam_dates: prev.exam_dates.filter((_, i) => i !== index),
    }));
  }

  async function handleSave(e) {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (!form.full_name.trim()) {
      setError('Full name cannot be empty.');
      return;
    }
    const mins = Number(form.daily_study_minutes);
    if (!Number.isFinite(mins) || mins < 15 || mins > 720) {
      setError('Daily study goal must be between 15 and 720 minutes.');
      return;
    }

    setSaving(true);
    try {
      const updated = await updateProfile({
        full_name: form.full_name.trim(),
        institution: form.institution.trim(),
        semester: form.semester.trim(),
        timezone: form.timezone.trim() || 'UTC',
        daily_study_minutes: mins,
        exam_dates: form.exam_dates,
      });
      setProfile(updated);
      setSuccess('Your profile and study preferences have been saved.');
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell
      title="Profile & Settings"
      subtitle="Manage your student details, study goals, and upcoming examination dates."
    >
      {loading ? (
        <Card className="flex items-center justify-center gap-3 py-14">
          <Spinner />
          <span className="text-sm text-slate-600">Loading your profile...</span>
        </Card>
      ) : (
        <div className="space-y-6">
          {(error || profileError) && (
            <Alert variant="error" title="Could not complete request">
              <div className="space-y-2">
                <p>{error || profileError}</p>
                {profileError && !profile && (
                  <Button variant="secondary" onClick={handleRetryLoad} className="px-3 py-1.5 text-xs">
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry
                  </Button>
                )}
              </div>
            </Alert>
          )}

          {success && <Alert variant="success">{success}</Alert>}

          <form onSubmit={handleSave} className="space-y-6">
            <Card className="space-y-5">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Student Information</h2>
                <p className="text-sm text-slate-500">
                  Used to personalize your dashboard, AI tutor, and study planner.
                </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  id="profile-name"
                  label="Full name"
                  value={form.full_name}
                  onChange={(e) => setForm((p) => ({ ...p, full_name: e.target.value }))}
                  required
                />
                <Input
                  id="profile-email"
                  label="Email address"
                  value={profile?.email || user?.email || ''}
                  disabled
                  helperText="Managed by Firebase Authentication."
                />
                <Input
                  id="profile-institution"
                  label="College / University"
                  placeholder="e.g., National Institute of Technology"
                  value={form.institution}
                  onChange={(e) => setForm((p) => ({ ...p, institution: e.target.value }))}
                />
                <Input
                  id="profile-semester"
                  label="Semester / Year"
                  placeholder="e.g., 6th Semester"
                  value={form.semester}
                  onChange={(e) => setForm((p) => ({ ...p, semester: e.target.value }))}
                />
              </div>
            </Card>

            <Card className="space-y-5">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Study Preferences</h2>
                <p className="text-sm text-slate-500">
                  These defaults power the personalized schedule generator (Module 7).
                </p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  id="profile-timezone"
                  label="Time zone"
                  placeholder="Asia/Kolkata"
                  value={form.timezone}
                  onChange={(e) => setForm((p) => ({ ...p, timezone: e.target.value }))}
                />
                <Input
                  id="profile-study-minutes"
                  label="Daily study goal (minutes)"
                  type="number"
                  min={15}
                  max={720}
                  value={form.daily_study_minutes}
                  onChange={(e) => setForm((p) => ({ ...p, daily_study_minutes: e.target.value }))}
                  helperText="Between 15 and 720 minutes per day."
                />
              </div>

              <div className="space-y-3 border-t border-slate-100 pt-4">
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-brand-600" />
                  <h3 className="text-sm font-semibold text-slate-900">Upcoming Exam Dates</h3>
                </div>

                {form.exam_dates.length === 0 ? (
                  <p className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
                    No exam dates added yet. Add your subjects below so StudyAI can prioritize your
                    revision plan.
                  </p>
                ) : (
                  <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200">
                    {form.exam_dates.map((item, idx) => (
                      <li
                        key={`${item.subject}-${item.date}-${idx}`}
                        className="flex items-center justify-between gap-3 px-4 py-3"
                      >
                        <div>
                          <p className="text-sm font-medium text-slate-900">{item.subject}</p>
                          <p className="text-xs text-slate-500">{item.date}</p>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleRemoveExam(idx)}
                          className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
                          aria-label={`Remove ${item.subject}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <div className="grid gap-3 sm:grid-cols-[1fr_180px_auto] sm:items-end">
                  <Input
                    id="new-exam-subject"
                    label="Subject"
                    placeholder="e.g., Operating Systems"
                    value={newExam.subject}
                    onChange={(e) => setNewExam((p) => ({ ...p, subject: e.target.value }))}
                  />
                  <Input
                    id="new-exam-date"
                    label="Exam date"
                    type="date"
                    value={newExam.date}
                    onChange={(e) => setNewExam((p) => ({ ...p, date: e.target.value }))}
                  />
                  <Button type="button" variant="secondary" onClick={handleAddExam}>
                    <Plus className="h-4 w-4" />
                    Add
                  </Button>
                </div>
              </div>
            </Card>

            <div className="flex justify-end">
              <Button type="submit" loading={saving}>
                Save changes
              </Button>
            </div>
          </form>
        </div>
      )}
    </AppShell>
  );
}
