import axios from 'axios';
import { supabase } from '../config/supabase';

function resolveApiBaseUrl() {
  const raw = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
  if (!raw) {
    return 'http://localhost:5000/api/v1';
  }
  return raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
}

const API_BASE_URL = resolveApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 45000,
});

api.interceptors.request.use(
  async (config) => {
    if (supabase) {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (session?.access_token) {
        config.headers.Authorization = `Bearer ${session.access_token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

export function getApiErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (error?.response?.data?.error?.message) {
    return error.response.data.error.message;
  }
  if (error?.code === 'ERR_NETWORK' || error?.code === 'ECONNABORTED') {
    const isDeployed =
      typeof window !== 'undefined' &&
      !['localhost', '127.0.0.1'].includes(window.location.hostname);
    if (isDeployed && API_BASE_URL.includes('localhost')) {
      return 'Backend API URL is not configured for production. Set VITE_API_BASE_URL in Render to your Flask backend URL.';
    }
    return 'Cannot reach the StudyAI server. Make sure the Flask backend is running.';
  }
  return error?.message || fallback;
}

export default api;
