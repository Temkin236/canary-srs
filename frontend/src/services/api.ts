import { HealthResponse } from '../types';

export const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '');

export function apiUrl(path: string): string {
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  if (!API_BASE) {
    return cleanPath.startsWith('/api/v1') ? cleanPath : `/api/v1${cleanPath}`;
  }
  const baseHasV1 = API_BASE.endsWith('/api/v1');
  const pathHasV1 = cleanPath.startsWith('/api/v1');
  if (baseHasV1 && pathHasV1) {
    return `${API_BASE}${cleanPath.substring(7)}`;
  }
  if (!baseHasV1 && !pathHasV1) {
    return `${API_BASE}/api/v1${cleanPath}`;
  }
  return `${API_BASE}${cleanPath}`;
}

export const AUTH_TOKEN_KEY = 'canary_auth_token';
export const ACTIVE_ORG_KEY = 'canary_active_org_id';

const memStore: Record<string, string> = {};

function getStorageItem(key: string): string | null {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      return window.localStorage.getItem(key);
    }
  } catch {
    // ignore
  }
  return memStore[key] || null;
}

function setStorageItem(key: string, val: string): void {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.setItem(key, val);
      return;
    }
  } catch {
    // ignore
  }
  memStore[key] = val;
}

function removeStorageItem(key: string): void {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.removeItem(key);
      return;
    }
  } catch {
    // ignore
  }
  delete memStore[key];
}

export function getAuthToken(): string | null {
  return getStorageItem(AUTH_TOKEN_KEY);
}

export function setAuthToken(token: string): void {
  setStorageItem(AUTH_TOKEN_KEY, token);
}

export function clearAuthToken(): void {
  removeStorageItem(AUTH_TOKEN_KEY);
}

export function getActiveOrgId(): string | null {
  return getStorageItem(ACTIVE_ORG_KEY);
}

export function setActiveOrgId(orgId: string): void {
  setStorageItem(ACTIVE_ORG_KEY, orgId);
}

export function clearActiveOrgId(): void {
  removeStorageItem(ACTIVE_ORG_KEY);
}

export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers || {});

  const token = getAuthToken();
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const activeOrgId = getActiveOrgId();
  if (activeOrgId && !headers.has('X-Organization-Id')) {
    headers.set('X-Organization-Id', activeOrgId);
  }

  if (options.body && typeof options.body === 'string' && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const url = apiUrl(path);
  return fetch(url, {
    ...options,
    headers,
  });
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await apiFetch('/health');
  if (!res.ok) {
    throw new Error(`Failed to fetch health status: ${res.statusText}`);
  }
  return res.json();
}
