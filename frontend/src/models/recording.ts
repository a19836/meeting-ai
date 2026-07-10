/**
 * Recording domain API.
 * Covers: health probe, session lifecycle, status polling, language, SSE event stream.
 */
import { request, safeJoin } from './http';

export function health(baseUrl: string): Promise<any> {
  return request('/health', {}, baseUrl);
}

export function getStatus(baseUrl: string): Promise<any> {
  return request('/api/v1/recording/status', {}, baseUrl);
}

export function startRecording(payload: Record<string, unknown>, baseUrl: string): Promise<any> {
  return request('/api/v1/recording/start', {
    method: 'POST',
    body: JSON.stringify(payload),
  }, baseUrl);
}

export function stopRecording(payload: Record<string, unknown>, baseUrl: string): Promise<any> {
  return request('/api/v1/recording/stop', {
    method: 'POST',
    body: JSON.stringify(payload),
  }, baseUrl);
}

export function updateLanguage(language: string, baseUrl: string): Promise<any> {
  return request('/api/v1/recording/language', {
    method: 'POST',
    body: JSON.stringify({ language }),
  }, baseUrl);
}

export function getSessions(baseUrl: string): Promise<any> {
  return request('/api/v1/recording/sessions', {}, baseUrl);
}

export function getCurrentSession(baseUrl: string): Promise<any> {
  return request('/api/v1/recording/sessions/current', {}, baseUrl);
}

export function makeEventStreamUrl(
  baseUrl: string,
  sessionId: string | null | undefined,
  options: { replayHistory?: boolean } = {}
): string {
  const params = new URLSearchParams();
  if (sessionId) {
    params.set('session_id', sessionId);
  }
  if (options.replayHistory !== undefined) {
    params.set('replay_history', String(options.replayHistory));
  }
  return safeJoin(
    baseUrl,
    `/api/v1/recording/events${params.toString() ? `?${params.toString()}` : ''}`
  );
}


