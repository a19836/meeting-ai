import { useState, useEffect, useRef } from 'react';
import { makeEventStreamUrl } from '../models/recording';

type LiveEvent = {
  event?: string;
  session_id?: string;
  timestamp?: string;
  data?: unknown;
  [key: string]: unknown;
};

const TERMINAL_EVENTS = new Set(['session.stopped', 'session.failed']);

function getEventKey(event: LiveEvent, fallbackSessionId: string): string {
  let dataKey: string;
  try {
    dataKey = JSON.stringify(event.data ?? null) || '';
  } catch {
    dataKey = '';
  }
  return [
    event.session_id || fallbackSessionId,
    event.event || '',
    event.timestamp || '',
    dataKey,
  ].join('::');
}

/**
 * Subscribes to the backend SSE event stream for the given session.
 * Always requests full replay history and deduplicates on the client side,
 * so reconnects never show duplicate events. Stops reconnecting permanently
 * once session.stopped / session.failed is received.
 */
export function useLiveEvents(baseUrl: string, sessionId: string | null, enabled = false) {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [connectionStatus, setConnectionStatus] = useState('idle');
  const [reconnectAttempt, setReconnectAttempt] = useState(0);
  const [lastError, setLastError] = useState('');

  const esRef = useRef<EventSource | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const isMountedRef = useRef(true);
  const terminalEventSeenRef = useRef(false);
  // Track the last (baseUrl, sessionId) pair so we know when a real session change occurs.
  const lastConnectionKeyRef = useRef<string | null>(null);
  const seenEventKeysRef = useRef<Set<string>>(new Set());
  const seenEventOrderRef = useRef<string[]>([]);

  useEffect(() => {
    isMountedRef.current = true;

    function clearConnection() {
      if (reconnectTimerRef.current) {
        window.clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
      if (esRef.current) {
        esRef.current.close();
        esRef.current = null;
      }
    }

    // ── Disabled or no session ──────────────────────────────────────────────
    if (!enabled || !sessionId) {
      clearConnection();
      // Full reset so coming back to this page shows history fresh.
      terminalEventSeenRef.current = false;
      lastConnectionKeyRef.current = null;
      seenEventKeysRef.current.clear();
      seenEventOrderRef.current = [];
      setEvents([]);
      setConnectionStatus('idle');
      setReconnectAttempt(0);
      setLastError('');
      return;
    }

    const connectionKey = `${baseUrl}::${sessionId}`;
    const isNewConnection = lastConnectionKeyRef.current !== connectionKey;

    if (isNewConnection) {
      // New session or new backend URL — clear everything and start fresh.
      lastConnectionKeyRef.current = connectionKey;
      terminalEventSeenRef.current = false;
      seenEventKeysRef.current.clear();
      seenEventOrderRef.current = [];
      setEvents([]);
      setLastError('');
    }

    // ── Connect ─────────────────────────────────────────────────────────────
    function connect(attempt = 0) {
      if (!isMountedRef.current) return;

      setConnectionStatus(attempt === 0 ? 'connecting' : 'reconnecting');
      setReconnectAttempt(attempt);

      // Always request full history replay; client-side dedup prevents
      // duplicate rows from showing up across reconnects.
      const url = makeEventStreamUrl(baseUrl, sessionId, { replayHistory: true });
      const es = new EventSource(url);
      esRef.current = es;

      function handleIncomingEvent(evt: MessageEvent) {
        try {
          const parsed = JSON.parse(evt.data);
          const key = getEventKey(parsed, sessionId!);

          if (!seenEventKeysRef.current.has(key)) {
            seenEventKeysRef.current.add(key);
            seenEventOrderRef.current.push(key);
            // Keep the dedup set bounded.
            if (seenEventOrderRef.current.length > 500) {
              const removed = seenEventOrderRef.current.shift();
              if (removed) seenEventKeysRef.current.delete(removed);
            }
            setEvents((prev) => [parsed, ...prev].slice(0, 200));
          }

          if (TERMINAL_EVENTS.has(String(parsed.event || ''))) {
            terminalEventSeenRef.current = true;
            clearConnection();
            setConnectionStatus('closed');
            setReconnectAttempt(0);
            setLastError('');
          }
        } catch {
          // Ignore malformed event payloads.
        }
      }

      es.onopen = () => {
        if (!isMountedRef.current) return;
        setConnectionStatus('open');
        setReconnectAttempt(0);
        setLastError('');
      };

      // Default/unnamed SSE events.
      es.onmessage = handleIncomingEvent;

      // Backend emits named events (e.g. event: session.started).
      ['session.started', 'session.stopped', 'session.failed', 'transcript.segment']
        .forEach((name) => es.addEventListener(name, handleIncomingEvent));

      es.onerror = () => {
        if (!isMountedRef.current) return;

        // Terminal event already processed — do not reconnect.
        if (terminalEventSeenRef.current) {
          clearConnection();
          setConnectionStatus('closed');
          setReconnectAttempt(0);
          setLastError('');
          return;
        }

        es.close();
        if (esRef.current === es) esRef.current = null;

        const nextAttempt = attempt + 1;
        const backoffMs = Math.min(10_000, 1000 * 2 ** Math.min(nextAttempt, 4));
        setConnectionStatus('reconnecting');
        setLastError('Disconnected from event stream, retrying…');

        reconnectTimerRef.current = window.setTimeout(() => {
          // Double-check: a terminal event might have arrived while we waited.
          if (terminalEventSeenRef.current) {
            console.log('[useLiveEvents] Reconnect timer fired but terminal event was seen — not reconnecting');
            setConnectionStatus('closed');
            setReconnectAttempt(0);
            setLastError('');
            return;
          }
          console.log(`[useLiveEvents] Reconnect timer fired, connecting attempt ${nextAttempt}`);
          connect(nextAttempt);
        }, backoffMs);
      };
    }

    clearConnection();
    connect(0);

    return () => {
      isMountedRef.current = false;
      clearConnection();
    };
  }, [baseUrl, sessionId, enabled]);

  return { events, connectionStatus, reconnectAttempt, lastError };
}
