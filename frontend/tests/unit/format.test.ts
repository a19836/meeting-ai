import { describe, it, expect } from 'vitest';
import {
  prettyJson,
  escapeHtml,
  formatPreText,
  formatPreResult,
} from '../../src/utils/format';

// ── prettyJson ────────────────────────────────────────────────────────────────

describe('prettyJson', () => {
  it('serialises a plain object with 2-space indent', () => {
    const result = prettyJson({ a: 1, b: 'hello' });
    expect(result).toBe(JSON.stringify({ a: 1, b: 'hello' }, null, 2));
  });

  it('serialises an array', () => {
    expect(prettyJson([1, 2, 3])).toBe('[\n  1,\n  2,\n  3\n]');
  });

  it('returns a string as-is via JSON.stringify', () => {
    expect(prettyJson('hello')).toBe('"hello"');
  });

  it('serialises null as the string "null"', () => {
    expect(prettyJson(null)).toBe('null');
  });

  it('falls back to String() for circular objects', () => {
    const circ: any = {};
    circ.self = circ;
    const result = prettyJson(circ);
    expect(typeof result).toBe('string');
    expect(result.length).toBeGreaterThan(0);
  });
});

// ── escapeHtml ────────────────────────────────────────────────────────────────

describe('escapeHtml', () => {
  it('escapes ampersand', () => {
    expect(escapeHtml('a & b')).toBe('a &amp; b');
  });

  it('escapes less-than', () => {
    expect(escapeHtml('<script>')).toBe('&lt;script&gt;');
  });

  it('escapes double quotes', () => {
    expect(escapeHtml('"hello"')).toBe('&quot;hello&quot;');
  });

  it('escapes single quotes', () => {
    expect(escapeHtml("it's")).toBe('it&#39;s');
  });

  it('leaves safe characters untouched', () => {
    expect(escapeHtml('Hello World 123')).toBe('Hello World 123');
  });

  it('escapes all special chars in one string', () => {
    expect(escapeHtml('<a href="x">it\'s a & b</a>')).toBe(
      '&lt;a href=&quot;x&quot;&gt;it&#39;s a &amp; b&lt;/a&gt;'
    );
  });
});

// ── formatPreText ─────────────────────────────────────────────────────────────

describe('formatPreText', () => {
  it('replaces Unix newlines with <br />', () => {
    expect(formatPreText('line1\nline2')).toBe('line1<br />line2');
  });

  it('replaces Windows CRLF newlines with <br />', () => {
    expect(formatPreText('line1\r\nline2')).toBe('line1<br />line2');
  });

  it('escapes HTML before replacing newlines', () => {
    expect(formatPreText('<b>\nhello')).toBe('&lt;b&gt;<br />hello');
  });

  it('converts non-string input via String()', () => {
    expect(formatPreText(42 as any)).toBe('42');
  });

  it('returns empty string for null (null coalesced to "" via ??)', () => {
    // The implementation uses String(text ?? '') so null → '' → ''
    expect(formatPreText(null as any)).toBe('');
  });

  it('returns empty string for undefined (undefined coalesced to "" via ??)', () => {
    expect(formatPreText(undefined as any)).toBe('');
  });
});

// ── formatPreResult ───────────────────────────────────────────────────────────

describe('formatPreResult', () => {
  it('expands literal \\n escape sequences into <br />', () => {
    const data = { message: 'line1\nline2' };
    const result = formatPreResult(data);
    expect(result).toContain('<br />');
  });

  it('expands literal \\t sequences into tab characters', () => {
    const data = { msg: 'a\tb' };
    // After expansion \t becomes a real tab, which escapeHtml leaves as-is.
    const result = formatPreResult(data);
    expect(result).toContain('\t');
  });

  it('works on a plain object with no special chars', () => {
    const data = { status: 'ok' };
    const result = formatPreResult(data);
    expect(result).toContain('status');
    expect(result).toContain('ok');
  });

  it('returns a safe HTML string — no raw < or > from object keys', () => {
    const data = { '<key>': 'value' };
    const result = formatPreResult(data);
    expect(result).not.toContain('<key>');
    expect(result).toContain('&lt;key&gt;');
  });
});


