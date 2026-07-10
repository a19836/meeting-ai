/**
 * Maintenance domain API.
 * Covers: script discovery and execution, test runner, transcript session listing.
 */
import { request, safeJoin } from './http';

export type TranscriptSession = {
  name: string;
  path: string;
};

export type TranscriptSessionEntry = {
  name: string;
  relative_path: string;
  is_dir: boolean;
  size: number | null;
  modified_at: string;
};

export type TranscriptSessionEntriesResponse = {
  session_name: string;
  session_path: string;
  current_prefix: string;
  entries: TranscriptSessionEntry[];
};

export function getScripts(baseUrl: string): Promise<any> {
  return request('/api/v1/scripts', {}, baseUrl);
}

export function runScript(
  scriptName: string,
  payload: Record<string, unknown>,
  baseUrl: string
): Promise<any> {
  return request(`/api/v1/scripts/${encodeURIComponent(scriptName)}/run`, {
    method: 'POST',
    body: JSON.stringify(payload),
  }, baseUrl);
}

export function runAllScripts(payload: Record<string, unknown>, baseUrl: string): Promise<any> {
  return request('/api/v1/scripts/run-all', {
    method: 'POST',
    body: JSON.stringify(payload),
  }, baseUrl);
}

export function runTests(baseUrl: string): Promise<any> {
  return request('/api/v1/tests/run', { method: 'POST' }, baseUrl);
}

export function getTranscriptSessions(baseUrl: string): Promise<any> {
  return request('/api/v1/transcripts/sessions', {}, baseUrl);
}

export function getTranscriptSessionFiles(
  sessionName: string,
  baseUrl: string,
  prefix = ''
): Promise<TranscriptSessionEntriesResponse> {
  const params = new URLSearchParams();
  if (prefix) {
    params.set('prefix', prefix);
  }
  const query = params.toString() ? `?${params.toString()}` : '';
  return request(`/api/v1/transcripts/sessions/${encodeURIComponent(sessionName)}/files${query}`, {}, baseUrl);
}

export function buildTranscriptSessionFileUrl(
  sessionName: string,
  relativePath: string,
  baseUrl: string,
  download = false
): string {
  const params = new URLSearchParams({ path: relativePath });
  if (download) {
    params.set('download', 'true');
  }
  return safeJoin(
    baseUrl,
    `/api/v1/transcripts/sessions/${encodeURIComponent(sessionName)}/file?${params.toString()}`
  );
}


