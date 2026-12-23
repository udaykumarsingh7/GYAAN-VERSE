import api from './api';

export async function listDocuments() {
  const { data } = await api.get('/documents');
  return data.documents || [];
}

export async function uploadDocument(file, title = '') {
  const formData = new FormData();
  formData.append('file', file);
  if (title.trim()) {
    formData.append('title', title.trim());
  }
  const { data } = await api.post('/documents', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return data.document;
}

export async function getDocumentViewUrl(docId) {
  const { data } = await api.get(`/documents/${docId}/view-url`);
  return data.url;
}

export async function retryDocument(docId) {
  const { data } = await api.post(`/documents/${docId}/retry`);
  return data.document;
}

export async function deleteDocument(docId) {
  const { data } = await api.delete(`/documents/${docId}`);
  return data;
}
