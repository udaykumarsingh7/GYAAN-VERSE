import { useCallback, useEffect, useState } from 'react';
import { BookOpen, MessageSquareText, Plus, Send, Trash2 } from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import { listDocuments } from '../services/documentService';
import {
  createConversation,
  deleteConversation,
  listConversations,
  listMessages,
  sendQuestion,
} from '../services/assistantService';

export default function AssistantPage() {
  const [docs, setDocs] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [scopeDocId, setScopeDocId] = useState('');
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingMsgs, setLoadingMsgs] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  const loadMessagesFor = useCallback(async (convId) => {
    setLoadingMsgs(true);
    try {
      const msgs = await listMessages(convId);
      setMessages(msgs);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoadingMsgs(false);
    }
  }, []);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [docList, convList] = await Promise.all([listDocuments(), listConversations()]);
      setDocs(docList.filter((d) => d.status === 'ready'));
      setConversations(convList);
      if (convList.length > 0) {
        setActiveConv(convList[0]);
        await loadMessagesFor(convList[0].id);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [loadMessagesFor]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  async function handleSelectConv(conv) {
    setActiveConv(conv);
    setError('');
    await loadMessagesFor(conv.id);
  }

  async function handleNewChat() {
    setError('');
    try {
      const conv = await createConversation(scopeDocId || null);
      setConversations((prev) => [conv, ...prev]);
      setActiveConv(conv);
      setMessages([]);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function handleDeleteConv(id) {
    setError('');
    try {
      await deleteConversation(id);
      setConversations((prev) => {
        const next = prev.filter((c) => c.id !== id);
        if (activeConv?.id === id) {
          const fallback = next[0] || null;
          setActiveConv(fallback);
          if (fallback) {
            loadMessagesFor(fallback.id);
          } else {
            setMessages([]);
          }
        }
        return next;
      });
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function handleSend(e) {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || sending) return;

    setError('');
    setSending(true);
    try {
      let targetConv = activeConv;
      if (!targetConv) {
        targetConv = await createConversation(scopeDocId || null);
        setConversations((prev) => [targetConv, ...prev]);
        setActiveConv(targetConv);
      }
      setQuestion('');
      const { user_message, assistant_message } = await sendQuestion(targetConv.id, trimmed);
      setMessages((prev) => [...prev, user_message, assistant_message]);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSending(false);
    }
  }

  return (
    <AppShell
      title="AI Study Assistant"
      subtitle="Ask questions grounded in your uploaded PDFs with source page citations."
    >
      <div className="space-y-4">
        {error && <Alert variant="error">{error}</Alert>}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-16">
            <Spinner />
            <span className="text-sm text-slate-600">Loading study assistant...</span>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
            {/* Conversations Sidebar */}
            <Card className="flex h-fit flex-col gap-4 p-4">
              <div className="space-y-2">
                <label htmlFor="chat-doc-scope" className="block text-xs font-semibold text-slate-600">
                  Document Scope
                </label>
                <select
                  id="chat-doc-scope"
                  value={scopeDocId}
                  onChange={(e) => setScopeDocId(e.target.value)}
                  className="block w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                >
                  <option value="">All Ready Documents</option>
                  {docs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.title}
                    </option>
                  ))}
                </select>
                <Button onClick={handleNewChat} className="w-full">
                  <Plus className="h-4 w-4" />
                  New Study Chat
                </Button>
              </div>

              <div className="space-y-1 border-t border-slate-100 pt-3">
                <p className="px-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  History ({conversations.length})
                </p>
                {conversations.length === 0 ? (
                  <p className="px-2 py-3 text-xs text-slate-500">
                    No conversations yet. Start a new chat or type a question.
                  </p>
                ) : (
                  <ul className="space-y-1">
                    {conversations.map((conv) => (
                      <li key={conv.id} className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => handleSelectConv(conv)}
                          className={`min-w-0 flex-1 rounded-xl px-3 py-2 text-left text-sm transition ${
                            activeConv?.id === conv.id
                              ? 'bg-brand-50 font-semibold text-brand-700'
                              : 'text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <p className="truncate">{conv.title}</p>
                          <p className="truncate text-[11px] text-slate-400">
                            {conv.document_title}
                          </p>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteConv(conv.id)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          aria-label={`Delete ${conv.title}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </Card>

            {/* Chat Area */}
            <Card className="flex min-h-[520px] flex-col justify-between gap-4 p-5">
              <div className="flex-1 space-y-4 overflow-y-auto pr-1">
                {loadingMsgs ? (
                  <div className="flex items-center justify-center py-16">
                    <Spinner />
                  </div>
                ) : messages.length === 0 ? (
                  <EmptyState
                    icon={MessageSquareText}
                    title="Ask anything from your PDFs"
                    description={
                      docs.length === 0
                        ? 'Upload and process a PDF in My Documents first so the assistant can cite your notes.'
                        : 'Your questions are answered strictly from your uploaded documents with page citations.'
                    }
                  />
                ) : (
                  messages.map((msg) => (
                    <div
                      key={msg.id}
                      className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      <div
                        className={`max-w-[85%] space-y-2 rounded-2xl px-4 py-3 text-sm ${
                          msg.role === 'user'
                            ? 'bg-brand-600 text-white'
                            : 'border border-slate-200 bg-slate-50 text-slate-800'
                        }`}
                      >
                        <p className="whitespace-pre-line leading-relaxed">{msg.content}</p>
                        {msg.role === 'assistant' && msg.grounded === false && (
                          <span className="inline-block rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                            Not covered in uploaded PDFs
                          </span>
                        )}
                        {msg.role === 'assistant' &&
                          Array.isArray(msg.sources) &&
                          msg.sources.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 pt-1">
                              {msg.sources.map((src, idx) => (
                                <span
                                  key={idx}
                                  className="inline-flex items-center gap-1 rounded-lg border border-brand-200 bg-white px-2 py-0.5 text-[11px] font-medium text-brand-700"
                                  title={src.snippet}
                                >
                                  <BookOpen className="h-3 w-3" />
                                  {src.document_title} · p. {src.page_number}
                                </span>
                              ))}
                            </div>
                          )}
                      </div>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleSend} className="flex items-center gap-2 border-t border-slate-100 pt-4">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a question about your study material..."
                  disabled={sending}
                  className="flex-1 rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
                <Button type="submit" loading={sending} disabled={!question.trim()}>
                  <Send className="h-4 w-4" />
                  Ask
                </Button>
              </form>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}
