export function prettyJson(data: unknown): string {
  try {
    return JSON.stringify(data, null, 2);
  } catch {
    return String(data);
  }
}

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function formatPreText(text: unknown): string {
  return escapeHtml(String(text ?? '')).replace(/\r?\n/g, '<br />');
}

/**
 * Converts a data object into an HTML-safe string suitable for dangerouslySetInnerHTML.
 * JSON.stringify encodes real newlines inside string values as the 2-char literal sequence \n,
 * so we expand those back to actual newlines first, then unify all line endings to <br />.
 */
export function formatPreResult(data: unknown): string {
  const expanded = prettyJson(data)
    .replace(/\\n/g, '\n')
    .replace(/\\r/g, '\r')
    .replace(/\\t/g, '\t');
  return formatPreText(expanded);
}


