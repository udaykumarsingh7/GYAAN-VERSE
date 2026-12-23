import api from './api';

export async function listPlannerTasks() {
  const { data } = await api.get('/planner/tasks');
  return data;
}

export async function createPlannerTask(payload) {
  const { data } = await api.post('/planner/tasks', payload);
  return data.task;
}

export async function updatePlannerTask(taskId, payload) {
  const { data } = await api.patch(`/planner/tasks/${taskId}`, payload);
  return data.task;
}

export async function deletePlannerTask(taskId) {
  const { data } = await api.delete(`/planner/tasks/${taskId}`);
  return data;
}

export async function generateSchedule(days = 7, dailyMinutes = null) {
  const body = { days: Number(days) };
  if (dailyMinutes) body.daily_minutes = Number(dailyMinutes);
  const { data } = await api.post('/planner/generate', body);
  return data.tasks || [];
}

export async function fetchRecommendations() {
  const { data } = await api.get('/planner/recommendations');
  return data;
}
