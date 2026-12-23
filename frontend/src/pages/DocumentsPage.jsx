import { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  RefreshCw,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import {
  deleteDocument,
  getDocumentViewUrl,
  listDocuments,
  retryDocument,
  uploadDocument,
} from '../services/documentService';

const MAX_MB = 10;

function formatBytes(bytes) {
  if (!bytes) return '0 KB';
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function StatusBadge({ status }) {
  const map = {
    ready: {
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      icon: CheckCircle2,
      label: 'Ready',
    },
    processing: {
      cls: 'bg-brand-50 text-brand-700 border-brand-200',
      icon: Clock,
      label: 'Processing',
    },
    uploaded: {
      cls: 'bg-slate-100 text-slate-700 border-slate-200',
      icon: Clock,
      label: 'Uploaded',
    },
    failed: {
      cls: 'bg-rose-50 text-rose-700 border-rose-200',
      icon: AlertCircle,
      label: 'Failed',
    },
  };
  const cfg = map[status] || map.uploaded;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      <Icon className="h-3.5 w-3.5" />
      {cfg.label}
    </span>
  );
}

export default function DocumentsPage() {
  const fileInputRef = useRef(null);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadDocs = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  async function handleFileSelected(file) {
    if (!file) return;
    setError('');
    setSuccess('');

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files (.pdf) are supported.');
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`File size must be ${MAX_MB} MB or smaller.`);
      return;
    }

    setUploading(true);
    try {
      const doc = await uploadDocument(file);
      setDocuments((prev) => [doc, ...prev]);
      if (doc.status === 'ready') {
        setSuccess(`"${doc.title}" uploaded and indexed (${doc.page_count} pages).`);
      } else {
        setError(doc.error_message || 'PDF uploaded, but text extraction failed.');
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }

  async function handleView(doc) {
    setBusyId(doc.id);
    setError('');
    try {
      const url = await getDocumentViewUrl(doc.id);
      window.open(url, '_blank', 'noopener,noreferrer');
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  async function handleRetry(doc) {
    setBusyId(doc.id);
    setError('');
    setSuccess('');
    try {
      const updated = await retryDocument(doc.id);
      setDocuments((prev) => prev.map((d) => (d.id === doc.id ? updated : d)));
      if (updated.status === 'ready') {
        setSuccess(`"${updated.title}" processed successfully.`);
      } else {
        setError(updated.error_message || 'Retry failed.');
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(doc) {
    if (!window.confirm(`Delete "${doc.title}"? This removes the PDF and its extracted text.`)) {
      return;
    }
    setBusyId(doc.id);
    setError('');
    setSuccess('');
    try {
      await deleteDocument(doc.id);
      setDocuments((prev) => prev.filter((d) => d.id !== doc.id));
      setSuccess(`"${doc.title}" deleted.`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <AppShell
      title="My Documents"
      subtitle="Upload PDF textbooks and notes to power summaries, flashcards, AI tutor, and quizzes."
    >
      <div className="space-y-6">
        {/* Upload Dropzone */}
        <Card
          className={`border-2 border-dashed transition ${
            dragActive ? 'border-brand-500 bg-brand-50/40' : 'border-slate-300 bg-white'
          }`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            const file = e.dataTransfer.files?.[0];
            handleFileSelected(file);
          }}
        >
          <div className="flex flex-col items-center justify-center py-6 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
              {uploading ? <Spinner /> : <UploadCloud className="h-6 w-6" />}
            </div>
            <p className="text-sm font-semibold text-slate-900">
              {uploading ? 'Uploading and extracting text...' : 'Drag and drop your PDF here'}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              PDF only · Maximum {MAX_MB} MB · Up to 200 pages
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept="application/pdf,.pdf"
              className="hidden"
              onChange={(e) => handleFileSelected(e.target.files?.[0])}
            />
            <Button
              type="button"
              variant="secondary"
              disabled={uploading}
              onClick={() => fileInputRef.current?.click()}
              className="mt-4"
            >
              Choose PDF file
            </Button>
          </div>
        </Card>

        {error && <Alert variant="error">{error}</Alert>}
        {success && <Alert variant="success">{success}</Alert>}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-14">
            <Spinner />
            <span className="text-sm text-slate-600">Loading your documents...</span>
          </Card>
        ) : documents.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No documents uploaded yet"
            description="Upload your first PDF textbook or lecture notes above to start generating summaries, flashcards, and quizzes."
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {documents.map((doc) => (
              <Card key={doc.id} className="flex flex-col justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-600">
                      <FileText className="h-5 w-5" />
                    </div>
                    <StatusBadge status={doc.status} />
                  </div>
                  <h3 className="line-clamp-2 text-sm font-semibold text-slate-900">{doc.title}</h3>
                  <p className="text-xs text-slate-500">
                    {formatBytes(doc.size_bytes)}
                    {doc.page_count > 0 ? ` · ${doc.page_count} pages` : ''}
                  </p>
                  {doc.status === 'failed' && doc.error_message && (
                    <p className="rounded-lg bg-rose-50 px-2.5 py-1.5 text-xs text-rose-700">
                      {doc.error_message}
                    </p>
                  )}
                </div>

                <div className="flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <Button
                    variant="secondary"
                    disabled={busyId === doc.id}
                    onClick={() => handleView(doc)}
                    className="px-3 py-1.5 text-xs"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    View
                  </Button>

                  <div className="flex items-center gap-1.5">
                    {doc.status === 'failed' && (
                      <Button
                        variant="secondary"
                        disabled={busyId === doc.id}
                        onClick={() => handleRetry(doc)}
                        className="px-2.5 py-1.5 text-xs"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        Retry
                      </Button>
                    )}
                    <button
                      type="button"
                      disabled={busyId === doc.id}
                      onClick={() => handleDelete(doc)}
                      className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50"
                      aria-label={`Delete ${doc.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
