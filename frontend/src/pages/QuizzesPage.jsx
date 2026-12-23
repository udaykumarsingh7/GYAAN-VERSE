import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  HelpCircle,
  History,
  Play,
  Sparkles,
  Trash2,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import { listDocuments } from '../services/documentService';
import {
  deleteQuiz,
  generateQuiz,
  listQuizAttempts,
  listQuizzes,
  startQuizAttempt,
  submitQuizAttempt,
} from '../services/quizService';

const QUESTION_TYPE_OPTIONS = [
  { value: 'mcq', label: 'Multiple Choice' },
  { value: 'fill_blank', label: 'Fill in the Blanks' },
  { value: 'short_answer', label: 'Short Answer' },
];

export default function QuizzesPage() {
  const [docs, setDocs] = useState([]);
  const [quizzes, setQuizzes] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [tab, setTab] = useState('builder'); // builder | take | result | history

  // Builder state
  const [selectedDocId, setSelectedDocId] = useState('');
  const [difficulty, setDifficulty] = useState('medium');
  const [questionCount, setQuestionCount] = useState(5);
  const [questionTypes, setQuestionTypes] = useState(['mcq', 'fill_blank']);

  // Active quiz-taking state
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [activeAttempt, setActiveAttempt] = useState(null);
  const [answers, setAnswers] = useState({});
  const [startedAtMs, setStartedAtMs] = useState(0);
  const [reviewAttempt, setReviewAttempt] = useState(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [docList, quizList, attemptList] = await Promise.all([
        listDocuments(),
        listQuizzes(),
        listQuizAttempts(),
      ]);
      const readyDocs = docList.filter((d) => d.status === 'ready');
      setDocs(readyDocs);
      setQuizzes(quizList);
      setAttempts(attemptList.filter((a) => a.status === 'submitted'));
      if (readyDocs.length > 0) {
        setSelectedDocId((prev) => prev || readyDocs[0].id);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  function toggleQuestionType(type) {
    setQuestionTypes((prev) => {
      if (prev.includes(type)) {
        return prev.length === 1 ? prev : prev.filter((t) => t !== type);
      }
      return [...prev, type];
    });
  }

  async function handleGenerate(e) {
    e.preventDefault();
    if (!selectedDocId) return;
    setError('');
    setGenerating(true);
    try {
      const quiz = await generateQuiz({
        documentId: selectedDocId,
        difficulty,
        questionCount,
        questionTypes,
      });
      setQuizzes((prev) => [quiz, ...prev]);
      await handleStartQuiz(quiz);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function handleStartQuiz(quiz) {
    setError('');
    try {
      const attempt = await startQuizAttempt(quiz.id);
      setActiveQuiz(quiz);
      setActiveAttempt(attempt);
      setAnswers({});
      setStartedAtMs(Date.now());
      setTab('take');
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function handleSubmitQuiz(e) {
    e.preventDefault();
    if (!activeAttempt || submitting) return;
    setError('');
    setSubmitting(true);
    try {
      const elapsedSec = Math.max(1, Math.round((Date.now() - startedAtMs) / 1000));
      const result = await submitQuizAttempt(activeAttempt.id, answers, elapsedSec);
      setReviewAttempt(result);
      setAttempts((prev) => [result, ...prev]);
      setTab('result');
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDeleteQuiz(id) {
    setError('');
    try {
      await deleteQuiz(id);
      setQuizzes((prev) => prev.filter((q) => q.id !== id));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  return (
    <AppShell
      title="Quiz & Assessments"
      subtitle="Generate adaptive quizzes, get instant explanations, and identify weak topics."
    >
      <div className="space-y-6">
        {/* Top Navigation Tabs */}
        <div className="flex flex-wrap gap-2">
          <Button
            variant={tab === 'builder' ? 'primary' : 'secondary'}
            onClick={() => setTab('builder')}
          >
            <Sparkles className="h-4 w-4" />
            Create & Saved Quizzes ({quizzes.length})
          </Button>
          {activeQuiz && activeAttempt && (
            <Button
              variant={tab === 'take' ? 'primary' : 'secondary'}
              onClick={() => setTab('take')}
            >
              <Play className="h-4 w-4" />
              Active Quiz
            </Button>
          )}
          <Button
            variant={tab === 'history' ? 'primary' : 'secondary'}
            onClick={() => setTab('history')}
          >
            <History className="h-4 w-4" />
            Quiz History ({attempts.length})
          </Button>
        </div>

        {error && <Alert variant="error">{error}</Alert>}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-14">
            <Spinner />
            <span className="text-sm text-slate-600">Loading quizzes...</span>
          </Card>
        ) : tab === 'builder' ? (
          <div className="space-y-6">
            <Card>
              <form onSubmit={handleGenerate} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="space-y-1.5">
                    <label htmlFor="quiz-doc" className="block text-sm font-medium text-slate-700">
                      Study Document
                    </label>
                    <select
                      id="quiz-doc"
                      value={selectedDocId}
                      onChange={(e) => setSelectedDocId(e.target.value)}
                      disabled={docs.length === 0 || generating}
                      className="block w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                    >
                      {docs.length === 0 ? (
                        <option value="">No ready PDFs available</option>
                      ) : (
                        docs.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.title}
                          </option>
                        ))
                      )}
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="quiz-diff" className="block text-sm font-medium text-slate-700">
                      Difficulty
                    </label>
                    <select
                      id="quiz-diff"
                      value={difficulty}
                      onChange={(e) => setDifficulty(e.target.value)}
                      disabled={generating}
                      className="block w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                    >
                      <option value="easy">Easy</option>
                      <option value="medium">Medium</option>
                      <option value="hard">Hard</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="quiz-count" className="block text-sm font-medium text-slate-700">
                      Questions (5–20)
                    </label>
                    <input
                      id="quiz-count"
                      type="number"
                      min={5}
                      max={20}
                      value={questionCount}
                      onChange={(e) => setQuestionCount(e.target.value)}
                      className="block w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-medium text-slate-700">Question Types:</span>
                    {QUESTION_TYPE_OPTIONS.map((opt) => {
                      const active = questionTypes.includes(opt.value);
                      return (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => toggleQuestionType(opt.value)}
                          className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                            active
                              ? 'border-brand-600 bg-brand-50 text-brand-700'
                              : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                          }`}
                        >
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>

                  <Button type="submit" loading={generating} disabled={!selectedDocId}>
                    <Sparkles className="h-4 w-4" />
                    Generate & Start Quiz
                  </Button>
                </div>
              </form>
            </Card>

            {quizzes.length === 0 ? (
              <EmptyState
                icon={HelpCircle}
                title="No quizzes generated yet"
                description="Choose a ready document, difficulty, and question types above to generate your first quiz."
              />
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {quizzes.map((quiz) => (
                  <Card key={quiz.id} className="flex flex-col justify-between gap-4">
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-brand-700">
                          {quiz.difficulty}
                        </span>
                        <span className="text-xs text-slate-400">
                          {quiz.question_count} questions
                        </span>
                      </div>
                      <h3 className="mt-2 line-clamp-2 text-sm font-semibold text-slate-900">
                        {quiz.title}
                      </h3>
                      <p className="mt-1 text-xs text-slate-500">{quiz.document_title}</p>
                    </div>
                    <div className="flex items-center justify-between border-t border-slate-100 pt-3">
                      <Button
                        variant="secondary"
                        onClick={() => handleStartQuiz(quiz)}
                        className="px-3 py-1.5 text-xs"
                      >
                        <Play className="h-3.5 w-3.5" />
                        Take Quiz
                      </Button>
                      <button
                        type="button"
                        onClick={() => handleDeleteQuiz(quiz.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        aria-label={`Delete ${quiz.title}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        ) : tab === 'take' && activeQuiz ? (
          <form onSubmit={handleSubmitQuiz} className="space-y-4">
            <Card className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-lg font-bold text-slate-900">{activeQuiz.title}</h2>
                <p className="text-xs text-slate-500">
                  {activeQuiz.question_count} questions · Difficulty: {activeQuiz.difficulty}
                </p>
              </div>
              <Button type="submit" loading={submitting}>
                <ClipboardCheck className="h-4 w-4" />
                Submit Quiz
              </Button>
            </Card>

            {(activeQuiz.questions || []).map((q, idx) => (
              <Card key={q.id} className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-brand-600">
                    Question {idx + 1} · {q.type.replace('_', ' ')}
                  </span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600">
                    {q.topic}
                  </span>
                </div>
                <p className="text-sm font-medium text-slate-900">{q.question}</p>

                {q.type === 'mcq' ? (
                  <div className="space-y-2">
                    {(q.options || []).map((opt, optIdx) => (
                      <label
                        key={optIdx}
                        className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition ${
                          answers[q.id] === optIdx
                            ? 'border-brand-500 bg-brand-50 text-brand-900'
                            : 'border-slate-200 hover:bg-slate-50'
                        }`}
                      >
                        <input
                          type="radio"
                          name={q.id}
                          checked={answers[q.id] === optIdx}
                          onChange={() => setAnswers((p) => ({ ...p, [q.id]: optIdx }))}
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                ) : (
                  <input
                    type="text"
                    value={answers[q.id] || ''}
                    onChange={(e) => setAnswers((p) => ({ ...p, [q.id]: e.target.value }))}
                    placeholder={
                      q.type === 'fill_blank'
                        ? 'Type the missing word or phrase...'
                        : 'Write a concise short answer...'
                    }
                    className="block w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                )}
              </Card>
            ))}

            <div className="flex justify-end">
              <Button type="submit" loading={submitting}>
                Submit Answers
              </Button>
            </div>
          </form>
        ) : tab === 'result' && reviewAttempt ? (
          <div className="space-y-5">
            <Card className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
                  Assessment Result
                </p>
                <h2 className="mt-1 text-xl font-bold text-slate-900">
                  {reviewAttempt.quiz_title}
                </h2>
                <p className="mt-1 text-sm text-slate-600">
                  Score: <strong>{reviewAttempt.score}</strong> / {reviewAttempt.max_score} (
                  <strong>{reviewAttempt.percentage}%</strong>)
                </p>
              </div>

              {reviewAttempt.weak_topics?.length > 0 && (
                <div className="flex flex-wrap items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  <span className="text-xs font-semibold text-amber-800">Weak Topics:</span>
                  {reviewAttempt.weak_topics.map((t) => (
                    <span
                      key={t}
                      className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              )}
            </Card>

            {(reviewAttempt.responses || []).map((r, idx) => (
              <Card key={r.question_id || idx} className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold">
                    {r.is_correct ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-600" />
                    )}
                    Question {idx + 1} · {r.topic}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                      r.is_correct
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-rose-50 text-rose-700'
                    }`}
                  >
                    {r.is_correct ? 'Correct' : 'Incorrect'}
                  </span>
                </div>
                <p className="text-sm font-medium text-slate-900">{r.question}</p>
                <p className="text-xs text-slate-600">
                  Your answer: <strong>{r.user_answer || 'Unanswered'}</strong>
                </p>
                {!r.is_correct && (
                  <p className="text-xs text-emerald-700">
                    Correct answer: <strong>{r.correct_answer}</strong>
                  </p>
                )}
                {r.explanation && (
                  <p className="rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    <strong>Explanation:</strong> {r.explanation}
                  </p>
                )}
              </Card>
            ))}
          </div>
        ) : attempts.length === 0 ? (
          <EmptyState
            icon={History}
            title="No quiz attempts yet"
            description="Complete a quiz to view your score history, explanations, and weak-topic breakdown."
          />
        ) : (
          <div className="space-y-3">
            {attempts.map((att) => (
              <Card
                key={att.id}
                className="flex flex-wrap items-center justify-between gap-3"
              >
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">{att.quiz_title}</h3>
                  <p className="text-xs text-slate-500">
                    {att.submitted_at ? new Date(att.submitted_at).toLocaleString() : ''} ·{' '}
                    {att.score}/{att.max_score} ({att.percentage}%)
                  </p>
                </div>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setReviewAttempt(att);
                    setTab('result');
                  }}
                  className="px-3 py-1.5 text-xs"
                >
                  Review Answers
                </Button>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
