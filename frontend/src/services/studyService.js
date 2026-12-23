import api from './api';

export async function listSummaries() {
  const { data } = await api.get('/summaries');
  return data.summaries || [];
}

export async function generateSummary(documentId, summaryType) {
  const { data } = await api.post(
    '/summaries/generate',
    { document_id: documentId, summary_type: summaryType },
    { timeout: 60000 }
  );
  return data.summary;
}

export async function deleteSummary(summaryId) {
  const { data } = await api.delete(`/summaries/${summaryId}`);
  return data;
}

export async function listFlashcardDecks() {
  const { data } = await api.get('/flashcards');
  return data.decks || [];
}

export async function generateFlashcards(documentId, count = 10) {
  const { data } = await api.post(
    '/flashcards/generate',
    { document_id: documentId, count: Number(count) },
    { timeout: 60000 }
  );
  return data.deck;
}

export async function toggleFlashcardMastery(deckId, cardId, mastered) {
  const { data } = await api.patch(`/flashcards/${deckId}`, {
    card_id: cardId,
    mastered,
  });
  return data.deck;
}

export async function deleteFlashcardDeck(deckId) {
  const { data } = await api.delete(`/flashcards/${deckId}`);
  return data;
}
