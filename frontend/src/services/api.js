import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

export function extractErrorMessage(error, fallback = 'An unexpected error occurred.') {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item.msg || JSON.stringify(item)).join('; ');
    }
  }
  if (error?.message) return error.message;
  return fallback;
}

export async function getHealth() {
  const { data } = await apiClient.get('/api/health');
  return data;
}

export async function uploadPdf(file, onUploadProgress) {
  const formData = new FormData();
  formData.append('file', file);

  const { data } = await apiClient.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent) => {
      if (onUploadProgress && progressEvent.total) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onUploadProgress(percent);
      }
    },
  });
  return data;
}

export async function getDocumentStatus(documentId) {
  const { data } = await apiClient.get(`/api/status/${documentId}`);
  return data;
}

export async function generateQuiz(documentId) {
  const { data } = await apiClient.post('/api/generate-quiz', {
    document_id: documentId,
  });
  return data;
}

export async function submitQuiz(quizId, answers) {
  const { data } = await apiClient.post('/api/submit-quiz', {
    quiz_id: quizId,
    answers,
  });
  return data;
}
