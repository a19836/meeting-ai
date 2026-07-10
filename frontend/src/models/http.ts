/**
 * HTTP transport layer.
 * Owns the base URL resolution, fetch wrapper, and error normalization.
 */
export const DEFAULT_BASE_URL: string = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const API_PREFIX = '/api/v1';

function normalizeBaseUrl(baseUrl: string): string {
  const trimmed = baseUrl.replace(/\/$/, '');
  return trimmed.endsWith(API_PREFIX) ? trimmed.slice(0, -API_PREFIX.length) : trimmed;
}

export function safeJoin(baseUrl: string, path: string): string {
  return `${normalizeBaseUrl(baseUrl)}${path}`;
}

export async function request(
  path: string,
  options: RequestInit = {},
  baseUrl = DEFAULT_BASE_URL
): Promise<any> {
  const headers = new Headers(options.headers ?? undefined);
  if (!headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const requestOptions: RequestInit = Object.assign({}, options);
  requestOptions.headers = headers;

  const response = await fetch(safeJoin(baseUrl, path), requestOptions);

  const bodyText = await response.text();
  const data = bodyText ? JSON.parse(bodyText) : null;

  if (!response.ok) {
    const detail = data?.detail || response.statusText;
    throw new Error(`${response.status} ${detail}`);
  }

  return data;
}


