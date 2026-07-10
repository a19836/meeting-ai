import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { safeJoin, request } from '../../src/models/http';

// ── safeJoin ──────────────────────────────────────────────────────────────────
// safeJoin delegates to normalizeBaseUrl internally, so we test both via the
// public API.

describe('safeJoin', () => {
  it('joins baseUrl and path without double slash', () => {
    expect(safeJoin('http://localhost:8000', '/api/v1/health')).toBe(
      'http://localhost:8000/api/v1/health'
    );
  });

  it('strips a trailing slash from baseUrl', () => {
    expect(safeJoin('http://localhost:8000/', '/api/v1/status')).toBe(
      'http://localhost:8000/api/v1/status'
    );
  });

  it('strips a trailing /api/v1 suffix from baseUrl to avoid doubling', () => {
    expect(safeJoin('http://localhost:8000/api/v1', '/api/v1/status')).toBe(
      'http://localhost:8000/api/v1/status'
    );
  });

  it('handles a base URL with a path that is not /api/v1', () => {
    expect(safeJoin('http://host:8000/prefix', '/api/v1/status')).toBe(
      'http://host:8000/prefix/api/v1/status'
    );
  });

  it('handles an empty baseUrl', () => {
    expect(safeJoin('', '/api/v1/health')).toBe('/api/v1/health');
  });
});

// ── request ───────────────────────────────────────────────────────────────────

describe('request', () => {
  const BASE = 'http://localhost:8000';

  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function mockFetch(status: number, body: unknown, ok = status >= 200 && status < 300) {
    const bodyText = body === null ? '' : JSON.stringify(body);
    (globalThis.fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok,
      status,
      statusText: ok ? 'OK' : 'Error',
      text: () => Promise.resolve(bodyText),
    });
  }

  it('returns parsed JSON on a successful response', async () => {
    mockFetch(200, { status: 'ok' });
    const result = await request('/health', {}, BASE);
    expect(result).toEqual({ status: 'ok' });
  });

  it('sends Content-Type: application/json by default', async () => {
    mockFetch(200, {});
    await request('/health', {}, BASE);
    const [, options] = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0];
    expect((options.headers as Headers).get('Content-Type')).toBe('application/json');
  });

  it('does not override an existing Content-Type header', async () => {
    mockFetch(200, {});
    await request('/health', { headers: { 'Content-Type': 'text/plain' } }, BASE);
    const [, options] = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0];
    expect((options.headers as Headers).get('Content-Type')).toBe('text/plain');
  });

  it('throws an Error with status + detail on a non-ok response', async () => {
    mockFetch(404, { detail: 'Not found' }, false);
    await expect(request('/missing', {}, BASE)).rejects.toThrow('404 Not found');
  });

  it('throws an Error using statusText when detail is absent', async () => {
    mockFetch(500, {}, false);
    await expect(request('/crash', {}, BASE)).rejects.toThrow('500');
  });

  it('returns null for an empty response body', async () => {
    (globalThis.fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok: true,
      status: 204,
      statusText: 'No Content',
      text: () => Promise.resolve(''),
    });
    const result = await request('/api/v1/recording/stop', { method: 'POST' }, BASE);
    expect(result).toBeNull();
  });

  it('calls fetch with the joined URL', async () => {
    mockFetch(200, {});
    await request('/api/v1/recording/status', {}, BASE);
    const [url] = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe('http://localhost:8000/api/v1/recording/status');
  });

  it('passes method and body through to fetch', async () => {
    mockFetch(200, { session_id: 'abc' });
    await request('/api/v1/recording/start', { method: 'POST', body: '{"model":"base.en"}' }, BASE);
    const [, options] = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(options.method ?? (options as any).method).toBe('POST');
    expect(options.body).toBe('{"model":"base.en"}');
  });
});

