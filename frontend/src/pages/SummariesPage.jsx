import { useCallback, useEffect, useState } from 'react';
import { BookOpen, Sparkles, Trash2 } from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import { listDocuments } from '../services/documentService';
import { deleteSummary, generateSummary, listSummaries } from '../services/studyService';

const SUMMARY_TYPES = [
  { value: 'overview', label: 'Document Overview' },
  { value: 'chapter', label: 'Chapter-wise Summaries' },
  { value: 'topics', label: 'Important Topics' },
  { value: 'key_points', label: 'Key Points' },
  { value: 'definitions', label: 'Important Definitions' },
  { value: 'revision_notes', label: 'Revision Notes' },
];

function SummaryContent({ summary }) {
  const c = summary?.content || {};
  return (
    <div className="space-y-4 text-sm text-slate-700">
      {c.overview && (
        <div>
          <h4 className="font-semibold text-slate-900">Overview</h4>
          <p className="mt-1 whitespace-pre-line leading-relaxed">{c.overview}</p>
        </div>
      )}

      {Array.isArray(c.key_concepts) && c.key_concepts.length > 0 && (
        <div>
          <h4 className="font-semibold text-slate-900">Key Concepts</h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5">
            {c.key_concepts.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {Array.isArray(c.takeaways) && c.takeaways.length > 0 && (
        <div>
          <h4 className="font-semibold text-slate-900">Takeaways</h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5">
            {c.takeaways.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {Array.isArray(c.chapters) && c.chapters.length > 0 && (
        <div className="space-y-3">
          {c.chapters.map((ch, idx) => (
            <div key={idx} className="rounded-xl bg-slate-50 p-4">
              <h4 className="font-semibold text-slate-900">{ch.chapter}</h4>
              <p className="mt-1 text-slate-700">{ch.summary}</p>
              {Array.isArray(ch.key_points) && ch.key_points.length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-600">
                  {ch.key_points.map((kp, kIdx) => (
                    <li key={kIdx}>{kp}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      )}

      {Array.isArray(c.topics) && c.topics.length > 0 && (
        <div className="space-y-2.5">
          {c.topics.map((t, idx) => (
            <div key={idx} className="rounded-xl border border-slate-200 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900">{t.topic}</span>
                {t.importance && (
                  <span className="rounded-full bg-brand-50 px-2 py-0.5 text-[11px] font-semibold uppercase text-brand-700">
                    {t.importance}
                  </span>
                )}
              </div>
              <p className="mt-1 text-slate-600">{t.summary}</p>
            </div>
          ))}
        </div>
      )}

      {Array.isArray(c.key_points) && c.key_points.length > 0 && (
        <ul className="list-disc space-y-1.5 pl-5">
          {c.key_points.map((kp, idx) => (
            <li key={idx}>{kp}</li>
          ))}
        </ul>
      )}

      {Array.isArray(c.definitions) && c.definitions.length > 0 && (
        <dl className="space-y-2.5">
          {c.definitions.map((d, idx) => (
            <div key={idx} className="rounded-xl bg-slate-50 p-3.5">
              <dt className="font-semibold text-slate-900">{d.term}</dt>
              <dd className="mt-1 text-slate-600">{d.definition}</dd>
            </div>
          ))}
        </dl>
      )}

      {Array.isArray(c.sections) && c.sections.length > 0 && (
        <div className="space-y-3">
          {c.sections.map((sec, idx) => (
            <div key={idx} className="rounded-xl bg-slate-50 p-4">
              <h4 className="font-semibold text-slate-900">{sec.heading}</h4>
              <ul className="mt-1.5 list-disc space-y-1 pl-5">
                {(sec.bullets || []).map((b, bIdx) => (
                  <li key={bIdx}>{b}</li>
                ))}
              </ul>
            </div>
          ))}
          {c.quick_recap && (
            <p className="rounded-xl border border-brand-100 bg-brand-50/50 p-3.5 text-slate-800">
              <strong>Quick recap:</strong> {c.quick_recap}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

export default function SummariesPage() {
  const [docs, setDocs] = useState([]);
  const [summaries, setSummaries] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState('');
  const [summaryType, setSummaryType] = useState('overview');
  const [activeSummary, setActiveSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [docList, summaryList] = await Promise.all([listDocuments(), listSummaries()]);
      const readyDocs = docList.filter((d) => d.status === 'ready');
      setDocs(readyDocs);
      setSummaries(summaryList);
      if (readyDocs.length > 0) {
        setSelectedDocId((prev) => prev || readyDocs[0].id);
      }
      if (summaryList.length > 0) {
        setActiveSummary((prev) => prev || summaryList[0]);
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

  async function handleGenerate(e) {
    e.preventDefault();
    if (!selectedDocId) return;
    setError('');
    setGenerating(true);
    try {
      const created = await generateSummary(selectedDocId, summaryType);
      setSummaries((prev) => [created, ...prev]);
      setActiveSummary(created);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function handleDelete(id) {
    setError('');
    try {
      await deleteSummary(id);
      setSummaries((prev) => {
        const next = prev.filter((s) => s.id !== id);
        if (activeSummary?.id === id) {
          setActiveSummary(next[0] || null);
        }
        return next;
      });
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  return (
    <AppShell
      title="Summaries & Study Notes"
      subtitle="Generate overviews, chapter summaries, topics, key points, definitions, and revision notes."
    >
      <div className="space-y-6">
        <Card>
          <form
            onSubmit={handleGenerate}
            className="grid gap-4 sm:grid-cols-[1fr_220px_auto] sm:items-end"
          >
            <div className="space-y-1.5">
              <label htmlFor="summary-doc" className="block text-sm font-medium text-slate-700">
                Study Document
              </label>
              <select
                id="summary-doc"
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                disabled={docs.length === 0 || generating}
                className="block w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              >
                {docs.length === 0 ? (
                  <option value="">No ready PDFs uploaded yet</option>
                ) : (
                  docs.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.title}
                    </option>
                  ))
                )}
              </select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="summary-type" className="block text-sm font-medium text-slate-700">
                Resource Type
              </label>
              <select
                id="summary-type"
                value={summaryType}
                onChange={(e) => setSummaryType(e.target.value)}
                disabled={generating}
                className="block w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              >
                {SUMMARY_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <Button type="submit" loading={generating} disabled={!selectedDocId}>
              <Sparkles className="h-4 w-4" />
              Generate
            </Button>
          </form>
        </Card>

        {error && <Alert variant="error">{error}</Alert>}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-14">
            <Spinner />
            <span className="text-sm text-slate-600">Loading summaries...</span>
          </Card>
        ) : summaries.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="No summaries generated yet"
            description="Select a ready PDF above and click Generate to create structured study notes."
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
            <Card className="h-fit space-y-2 p-4">
              <h2 className="px-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Saved Notes ({summaries.length})
              </h2>
              <ul className="space-y-1">
                {summaries.map((item) => (
                  <li key={item.id} className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => setActiveSummary(item)}
                      className={`min-w-0 flex-1 rounded-xl px-3 py-2 text-left text-sm transition ${
                        activeSummary?.id === item.id
                          ? 'bg-brand-50 font-semibold text-brand-700'
                          : 'text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      <p className="truncate">{item.title}</p>
                      <p className="truncate text-[11px] text-slate-400">
                        {item.summary_type.replace('_', ' ')}
                      </p>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      aria-label={`Delete ${item.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            </Card>

            {activeSummary && (
              <Card className="space-y-4">
                <div className="border-b border-slate-100 pb-4">
                  <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
                    {activeSummary.summary_type.replace('_', ' ')}
                  </span>
                  <h2 className="mt-2 text-xl font-bold text-slate-900">{activeSummary.title}</h2>
                  {activeSummary.document_title && (
                    <p className="mt-0.5 text-xs text-slate-500">
                      Source: {activeSummary.document_title}
                    </p>
                  )}
                </div>
                <SummaryContent summary={activeSummary} />
              </Card>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
