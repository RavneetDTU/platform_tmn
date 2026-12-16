import { TMN_API_URL, TMN_STORAGE } from './config';
import type {
  TmnAuthTokens,
  TmnChatServer,
  TmnLanguage,
  TmnMe,
  TmnRemoteConfig,
  TmnStats,
  TmnTaskNext,
} from './types';

type RequestOptions = RequestInit & {
  skipAuth?: boolean;
  _retried?: boolean;
};

export class TmnApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function readTmnAuth(): TmnAuthTokens | undefined {
  try {
    const raw = localStorage.getItem(TMN_STORAGE.auth);
    if (!raw) return undefined;
    const parsed = JSON.parse(raw) as TmnAuthTokens;
    if (parsed?.access_token && parsed?.refresh_token) return parsed;
  } catch {
    // ignore
  }
  return undefined;
}

export function writeTmnAuth(tokens: TmnAuthTokens) {
  localStorage.setItem(TMN_STORAGE.auth, JSON.stringify(tokens));
}

export function clearTmnAuth() {
  localStorage.removeItem(TMN_STORAGE.auth);
}

function headersFor(skipAuth?: boolean): Record<string, string> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (!skipAuth) {
    const auth = readTmnAuth();
    if (auth?.access_token) {
      headers.Authorization = `Bearer ${auth.access_token}`;
    }
  }
  return headers;
}

async function parseJson(response: Response) {
  const text = await response.text();
  if (!text) return undefined;
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

async function refreshAccess(): Promise<boolean> {
  const auth = readTmnAuth();
  if (!auth?.refresh_token || !TMN_API_URL) return false;
  try {
    const response = await fetch(`${TMN_API_URL}/auth/refresh`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: auth.refresh_token }),
    });
    const data = await parseJson(response);
    if (!response.ok || !data?.access_token) {
      clearTmnAuth();
      return false;
    }
    writeTmnAuth({ access_token: data.access_token, refresh_token: auth.refresh_token });
    return true;
  } catch {
    return false;
  }
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  if (!TMN_API_URL) {
    throw new TmnApiError(0, 'TMN API URL is not set');
  }
  const { skipAuth, headers, body, _retried, ...rest } = options;
  let response: Response;
  try {
    response = await fetch(`${TMN_API_URL}${path}`, {
      ...rest,
      headers: {
        ...headersFor(skipAuth),
        ...(body ? { 'Content-Type': 'application/json' } : {}),
        ...headers,
      },
      body,
    });
  } catch (err) {
    throw new TmnApiError(0, err instanceof Error ? err.message : 'Failed to fetch');
  }

  if (response.status === 401 && !skipAuth && !_retried) {
    const ok = await refreshAccess();
    if (ok) {
      return request<T>(path, { ...options, _retried: true });
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await parseJson(response);
  if (!response.ok) {
    const detail = (data && (data.detail || data.message)) || response.statusText;
    throw new TmnApiError(response.status, typeof detail === 'string' ? detail : 'Request failed');
  }
  return data as T;
}

export async function tmnGetConfig(): Promise<TmnRemoteConfig> {
  return request('/config', { skipAuth: true });
}

export async function tmnAuthStart(payload: { email?: string; phone?: string }) {
  return request<{ sent: boolean }>('/auth/start', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify(payload),
  });
}

export async function tmnAuthVerify(payload: { email?: string; phone?: string; code: string }) {
  const data = await request<TmnAuthTokens & { user: unknown }>('/auth/verify', {
    method: 'POST',
    skipAuth: true,
    body: JSON.stringify(payload),
  });
  writeTmnAuth({ access_token: data.access_token, refresh_token: data.refresh_token });
  return data;
}

export async function tmnGetMe(): Promise<TmnMe> {
  return request('/me');
}

export async function tmnPutProfile(payload: Record<string, unknown>): Promise<TmnMe> {
  return request('/me/profile', { method: 'PUT', body: JSON.stringify(payload) });
}

export async function tmnGetLanguages(): Promise<TmnLanguage[]> {
  return request('/languages');
}

export async function tmnGetStats(): Promise<TmnStats> {
  return request('/me/stats');
}

export async function tmnPresign(contentType: string, size: number) {
  return request<{ upload_url: string; key: string }>('/uploads/presign', {
    method: 'POST',
    body: JSON.stringify({ content_type: contentType, size }),
  });
}

export async function tmnPutUpload(uploadUrl: string, blob: Blob, contentType: string) {
  const response = await fetch(uploadUrl, {
    method: 'PUT',
    headers: { 'Content-Type': contentType },
    body: blob,
  });
  if (!response.ok) {
    throw new TmnApiError(response.status, 'Upload failed');
  }
}

export async function tmnCreateChat(payload: {
  chat_type: 'private' | 'group' | 'channel';
  sector: string;
  consent_confirmed: true;
  items: Array<{
    position: number;
    kind: 'text' | 'photo';
    speaker_label: string;
    source_text?: string;
    photo_key?: string;
    detected_language?: string;
  }>;
}): Promise<TmnChatServer> {
  return request('/chats', { method: 'POST', body: JSON.stringify(payload) });
}

export async function tmnPutChatItems(
  chatId: string,
  payload: {
    items: Array<{
      id?: string;
      position: number;
      confirmed_language?: string;
      output_text?: string;
      skipped: boolean;
      photo_key?: string;
    }>;
    summary_text?: string;
  },
): Promise<TmnChatServer> {
  return request(`/chats/${chatId}/items`, { method: 'PUT', body: JSON.stringify(payload) });
}

export async function tmnSubmitChat(chatId: string): Promise<TmnChatServer> {
  return request(`/chats/${chatId}/submit`, { method: 'POST' });
}

export async function tmnListChats(): Promise<TmnChatServer[]> {
  return request('/chats');
}

export async function tmnNextTask(): Promise<TmnTaskNext | undefined> {
  return request('/tasks/next');
}

export async function tmnSubmitTask(id: string, outputText: string, language: string) {
  return request(`/tasks/${id}/submit`, {
    method: 'POST',
    body: JSON.stringify({ output_text: outputText, language }),
  });
}

export async function tmnSkipTask(id: string) {
  return request(`/tasks/${id}/skip`, { method: 'POST' });
}

export async function tmnCreatePaymentRequest(payload: { method: string; message?: string }) {
  return request('/payment-requests', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
