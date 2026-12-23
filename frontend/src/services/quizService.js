import api from './api';

export async function listQuizzes() {
  const { data } = await api.get('/quizzes');
  return data.quizzes || [];
}

export async function generateQuiz({ documentId, difficulty, questionCount, questionTypes }) {
  const { data } = await api.post(
    '/quizzes/generate',
    {
      document_id: documentId,
      difficulty,
      question_count: Number(questionCount),
      question_types: questionTypes,
    },
    { timeout: 60000 }
  );
  return data.quiz;
}

export async function deleteQuiz(quizId) {
  const { data } = await api.delete(`/quizzes/${quizId}`);
  return data;
}

export async function startQuizAttempt(quizId) {
  const { data } = await api.post(`/quizzes/${quizId}/attempts`);
  return data.attempt;
}

export async function submitQuizAttempt(attemptId, answers, durationSeconds) {
  const { data } = await api.post(`/attempts/${attemptId}/submit`, {
    answers,
    duration_seconds: durationSeconds,
  });
  return data.attempt;
}

export async function listQuizAttempts() {
  const { data } = await api.get('/attempts');
  return data.attempts || [];
}
