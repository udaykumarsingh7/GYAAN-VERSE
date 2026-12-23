import { useCallback, useEffect, useState } from 'react';
import { Check, ChevronLeft, ChevronRight, Eye, Layers, Sparkles, Trash2 } from 'lucide-react';
import AppShell from '../components/layout/AppShell';
import { Alert, Button, Card, EmptyState, Spinner } from '../components/common/UI';
import { getApiErrorMessage } from '../services/api';
import { listDocuments } from '../services/documentService';
import {
  deleteFlashcardDeck,
  generateFlashcards,
  listFlashcardDecks,
  toggleFlashcardMastery,
} from '../services/studyService';

export default function FlashcardsPage() {
  const [docs, setDocs] = useState([]);
  const [decks, setDecks] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState('');
  const [count, setCount] = useState(10);
  const [activeDeck, setActiveDeck] = useState(null);
  const [cardIndex, setCardIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [docList, deckList] = await Promise.all([listDocuments(), listFlashcardDecks()]);
      const readyDocs = docList.filter((d) => d.status === 'ready');
      setDocs(readyDocs);
      setDecks(deckList);
      if (readyDocs.length > 0) {
        setSelectedDocId((prev) => prev || readyDocs[0].id);
      }
      if (deckList.length > 0) {
        setActiveDeck((prev) => prev || deckList[0]);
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

  function selectDeck(deck) {
    setActiveDeck(deck);
    setCardIndex(0);
    setRevealed(false);
  }

  async function handleGenerate(e) {
    e.preventDefault();
    if (!selectedDocId) return;
    setError('');
    setGenerating(true);
    try {
      const created = await generateFlashcards(selectedDocId, count);
      setDecks((prev) => [created, ...prev]);
      selectDeck(created);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function handleToggleMastered(card) {
    if (!activeDeck) return;
    try {
      const updated = await toggleFlashcardMastery(activeDeck.id, card.id, !card.mastered);
      setActiveDeck(updated);
      setDecks((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  async function handleDeleteDeck(id) {
    try {
      await deleteFlashcardDeck(id);
      setDecks((prev) => {
        const next = prev.filter((d) => d.id !== id);
        if (activeDeck?.id === id) {
          selectDeck(next[0] || null);
        }
        return next;
      });
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  }

  const cards = activeDeck?.cards || [];
  const currentCard = cards[cardIndex];
  const masteredCount = cards.filter((c) => c.mastered).length;

  return (
    <AppShell
      title="Flashcards"
      subtitle="Generate active-recall flashcards from your PDFs and track card mastery."
    >
      <div className="space-y-6">
        <Card>
          <form
            onSubmit={handleGenerate}
            className="grid gap-4 sm:grid-cols-[1fr_140px_auto] sm:items-end"
          >
            <div className="space-y-1.5">
              <label htmlFor="fc-doc" className="block text-sm font-medium text-slate-700">
                Study Document
              </label>
              <select
                id="fc-doc"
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
              <label htmlFor="fc-count" className="block text-sm font-medium text-slate-700">
                Cards (5–30)
              </label>
              <input
                id="fc-count"
                type="number"
                min={5}
                max={30}
                value={count}
                onChange={(e) => setCount(e.target.value)}
                className="block w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>

            <Button type="submit" loading={generating} disabled={!selectedDocId}>
              <Sparkles className="h-4 w-4" />
              Generate Deck
            </Button>
          </form>
        </Card>

        {error && <Alert variant="error">{error}</Alert>}

        {loading ? (
          <Card className="flex items-center justify-center gap-3 py-14">
            <Spinner />
            <span className="text-sm text-slate-600">Loading flashcard decks...</span>
          </Card>
        ) : decks.length === 0 ? (
          <EmptyState
            icon={Layers}
            title="No flashcard decks yet"
            description="Select a ready PDF above to generate your first interactive flashcard deck."
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-[290px_1fr]">
            <Card className="h-fit space-y-2 p-4">
              <h2 className="px-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Decks ({decks.length})
              </h2>
              <ul className="space-y-1">
                {decks.map((deck) => (
                  <li key={deck.id} className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => selectDeck(deck)}
                      className={`min-w-0 flex-1 rounded-xl px-3 py-2 text-left text-sm transition ${
                        activeDeck?.id === deck.id
                          ? 'bg-brand-50 font-semibold text-brand-700'
                          : 'text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      <p className="truncate">{deck.title}</p>
                      <p className="text-[11px] text-slate-400">{deck.card_count} cards</p>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteDeck(deck.id)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      aria-label={`Delete ${deck.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            </Card>

            {activeDeck && currentCard && (
              <div className="space-y-4">
                <Card className="space-y-6">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
                    <div>
                      <h2 className="text-lg font-bold text-slate-900">{activeDeck.title}</h2>
                      <p className="text-xs text-slate-500">
                        Card {cardIndex + 1} of {cards.length} · Mastered {masteredCount}/
                        {cards.length}
                      </p>
                    </div>
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
                      {currentCard.topic}
                    </span>
                  </div>

                  <div
                    onClick={() => setRevealed((r) => !r)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        setRevealed((r) => !r);
                      }
                    }}
                    className="flex min-h-[220px] cursor-pointer flex-col items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 p-6 text-center transition hover:border-brand-300"
                  >
                    <span className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-brand-600">
                      {revealed ? 'Answer' : 'Question'}
                    </span>
                    <p className="max-w-xl text-base font-medium leading-relaxed text-slate-900">
                      {revealed ? currentCard.answer : currentCard.question}
                    </p>
                    {!revealed && (
                      <span className="mt-4 inline-flex items-center gap-1 text-xs text-slate-400">
                        <Eye className="h-3.5 w-3.5" />
                        Click to reveal answer
                      </span>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <Button
                        variant="secondary"
                        disabled={cardIndex === 0}
                        onClick={() => {
                          setCardIndex((i) => Math.max(0, i - 1));
                          setRevealed(false);
                        }}
                      >
                        <ChevronLeft className="h-4 w-4" />
                        Previous
                      </Button>
                      <Button
                        variant="secondary"
                        disabled={cardIndex >= cards.length - 1}
                        onClick={() => {
                          setCardIndex((i) => Math.min(cards.length - 1, i + 1));
                          setRevealed(false);
                        }}
                      >
                        Next
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>

                    <Button
                      variant={currentCard.mastered ? 'primary' : 'secondary'}
                      onClick={() => handleToggleMastered(currentCard)}
                    >
                      <Check className="h-4 w-4" />
                      {currentCard.mastered ? 'Mastered' : 'Mark as Mastered'}
                    </Button>
                  </div>
                </Card>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
