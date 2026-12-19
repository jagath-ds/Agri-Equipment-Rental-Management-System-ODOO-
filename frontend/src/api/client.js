// Single fetch wrapper injecting JWT and normalizing API errors.
import { STORAGE_KEYS } from '@/lib/storage';

const BASE_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

/**
 * Normalized API error with HTTP status, message, and optional 409 suggested slot payload.
 */
export class ApiError extends Error {
  /**
   * @param {{ status: number, message: string, data?: any, suggestedSlot?: Object | null, isNetworkError?: boolean }} params
   */
  constructor({ status, message, data = null, suggestedSlot = null, isNetworkError = false }) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
    this.suggestedSlot = suggestedSlot;
    this.isNetworkError = isNetworkError;
  }
}

let unauthorizedHandler = null;
let forbiddenHandler = null;

/**
 * Registers global handlers invoked automatically on 401 and 403 API responses.
 * @param {{ onUnauthorized?: (err: ApiError) => void, onForbidden?: (err: ApiError) => void }} handlers
 */
export function registerApiErrorHandlers({ onUnauthorized, onForbidden }) {
  unauthorizedHandler = onUnauthorized || null;
  forbiddenHandler = onForbidden || null;
}

/**
 * UX-only check of a standard 3-part JWT's exp claim (backend still verifies signature).
 * @param {string} token
 * @returns {boolean}
 */
function isJwtExpired(token) {
  if (!token) return false;
  const parts = token.split('.');
  if (parts.length !== 3) return false;
  try {
    const raw = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const base64 = raw.padEnd(Math.ceil(raw.length / 4) * 4, '=');
    const payload = JSON.parse(atob(base64));
    if (typeof payload?.exp !== 'number') return false;
    return Date.now() >= payload.exp * 1000;
  } catch {
    return true;
  }
}

/** Reads the JWT token from localStorage and clears it if already expired. */
export function getToken() {
  try {
    const token = window.localStorage.getItem(STORAGE_KEYS.JWT);
    if (!token) return null;
    if (isJwtExpired(token)) {
      window.localStorage.removeItem(STORAGE_KEYS.JWT);
      return null;
    }
    return token;
  } catch {
    return null;
  }
}

/** Persists or clears the JWT token in localStorage. */
export function setToken(token) {
  try {
    if (token) window.localStorage.setItem(STORAGE_KEYS.JWT, token);
    else window.localStorage.removeItem(STORAGE_KEYS.JWT);
  } catch {
    // Ignore storage errors
  }
}

function buildError(status, payload) {
  const message =
    payload?.message ||
    (typeof payload?.detail === 'string' ? payload.detail : null) ||
    `Request failed (${status})`;
  const suggestedSlot = payload?.suggested_slot || payload?.next_free_slot || null;
  return new ApiError({ status, message, data: payload, suggestedSlot });
}

/**
 * Executes an API call against FastAPI.
 * @param {string} path
 * @param {{ method?: string, body?: any, headers?: Record<string, string>, params?: Record<string, any>, skipAuthRedirect?: boolean, asBlob?: boolean }} [options]
 * @returns {Promise<any>}
 */
export async function apiRequest(path, options = {}) {
  const { method = 'GET', body, headers = {}, params, skipAuthRedirect = false, asBlob = false } = options;
  const token = getToken();

  let finalPath = path;
  if (params) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const str = qs.toString();
    if (str) finalPath = `${path}?${str}`;
  }

  let status;
  let data;

  const isFile = body instanceof Blob;
  const hasBody = body !== undefined;
  const reqHeaders = {
    ...(hasBody ? { 'Content-Type': isFile ? body.type || 'application/octet-stream' : 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...headers,
  };

  let response;
  try {
    response = await fetch(`${BASE_URL}${finalPath}`, {
      method,
      headers: reqHeaders,
      body: body === undefined || isFile ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError({
      status: 0,
      message: 'Unable to reach the server. Check your connection and retry.',
      isNetworkError: true,
    });
  }

  status = response.status;
  if (status === 204) return null;
  if (response.ok && asBlob) return response.blob();

  const ct = response.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    data = await response.json().catch(() => ({}));
  } else {
    const text = await response.text().catch(() => '');
    const isHtml = /^\s*</.test(text);
    data = { message: isHtml ? '' : text };
  }

  if (response.ok) return data;

  const err = buildError(status, data);
  if (status === 401 && !skipAuthRedirect && unauthorizedHandler) {
    unauthorizedHandler(err);
  } else if (status === 403 && forbiddenHandler) {
    forbiddenHandler(err);
  }
  throw err;
}
