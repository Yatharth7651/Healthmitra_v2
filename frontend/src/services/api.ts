import axios, { AxiosError } from 'axios';

/**
 * Resolve backend API base URL purely from environment configuration.
 * - Set REACT_APP_API_URL in .env / Vercel / Render (e.g. https://your-backend.onrender.com)
 * - Leave blank behind Nginx reverse proxy to use same-origin /api routes.
 * - Defaults to http://localhost:8000 on local dev.
 */
export function resolveBackendUrl(): string {
  const rawEnv = process.env.REACT_APP_API_URL?.trim();
  if (rawEnv) {
    const cleaned = rawEnv.replace(/\/$/, '');
    return cleaned.endsWith('/api') ? cleaned.slice(0, -4) : cleaned;
  }

  if (typeof window !== 'undefined') {
    const hostname = window.location.hostname;
    if (hostname === 'localhost' || hostname === '127.0.0.1') {
      return 'http://localhost:8000';
    }
    // Same-origin proxy when hosted behind Nginx / reverse proxy
    return '';
  }

  return 'http://localhost:8000';
}

export const api = axios.create({
  baseURL: resolveBackendUrl(),
  timeout: 30000,
});

export default api;

type ApiError = {
  response?: {
    data?: {
      detail?: unknown;
    };
  };
};

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!error) return fallback;

  const isAxios = (error as AxiosError)?.isAxiosError;
  if (isAxios && !(error as AxiosError)?.response) {
    if ((error as AxiosError)?.code === 'ECONNABORTED') {
      return 'Request timed out. Please try again.';
    }
    return 'Unable to reach the HealthMitra backend server. Please verify the server is running and try again.';
  }

  const detail = (error as ApiError)?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (item && typeof item === 'object' && 'msg' in item) {
          return String((item as { msg?: unknown }).msg ?? 'Invalid request');
        }
        return 'Invalid request';
      })
      .join('; ');
  }
  return fallback;
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Clear expired/revoked tokens on 401 from protected API endpoints (except auth login/register)
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const status = error.response?.status;
    const url = error.config?.url || '';
    const isAuthAttempt = url.includes('/auth/login') || url.includes('/auth/register');

    if (status === 401 && !isAuthAttempt) {
      const hadToken = Boolean(localStorage.getItem('token'));
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      if (
        hadToken &&
        typeof window !== 'undefined' &&
        !window.location.pathname.startsWith('/login') &&
        !window.location.pathname.startsWith('/register')
      ) {
        window.dispatchEvent(new CustomEvent('healthmitra:unauthorized'));
      }
    }
    return Promise.reject(error);
  }
);
