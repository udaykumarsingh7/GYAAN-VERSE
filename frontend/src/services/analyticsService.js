import api from './api';

export async function fetchAnalytics() {
  const { data } = await api.get('/analytics');
  return data.analytics;
}

export async function logStudySession({ module = 'general', durationMinutes }) {
  const { data } = await api.post('/analytics/study-session', {
    module,
    duration_minutes: Number(durationMinutes),
  });
  return data.session;
}
