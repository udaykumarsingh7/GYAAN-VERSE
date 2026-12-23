import api from './api';

export async function listConversations() {
  const { data } = await api.get('/assistant/conversations');
  return data.conversations || [];
}

export async function createConversation(documentId = null, title = '') {
  const { data } = await api.post('/assistant/conversations', {
    document_id: documentId || null,
    title,
  });
  return data.conversation;
}

export async function deleteConversation(convId) {
  const { data } = await api.delete(`/assistant/conversations/${convId}`);
  return data;
}

export async function listMessages(convId) {
  const { data } = await api.get(`/assistant/conversations/${convId}/messages`);
  return data.messages || [];
}

export async function sendQuestion(convId, question) {
  const { data } = await api.post(
    `/assistant/conversations/${convId}/chat`,
    { question },
    { timeout: 60000 }
  );
  return data;
}
