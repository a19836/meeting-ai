import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useLiveEvents } from '../../src/controllers/useLiveEvents';

type MessageListener = (event: MessageEvent) => void;

class FakeEventSource {
  static instances: FakeEventSource[] = [];

  url: string;
  onopen: ((event: Event) => void) | null = null;
  onmessage: MessageListener | null = null;
  onerror: ((event: Event) => void) | null = null;
  closed = false;
  private listeners = new Map<string, Set<MessageListener>>();

  constructor(url: string) {
    this.url = url;
    FakeEventSource.instances.push(this);
  }

  static reset() {
    FakeEventSource.instances = [];
  }

  addEventListener(eventName: string, listener: MessageListener) {
    const bucket = this.listeners.get(eventName) || new Set<MessageListener>();
    bucket.add(listener);
    this.listeners.set(eventName, bucket);
  }

  close() {
    this.closed = true;
  }

  emitOpen() {
    this.onopen?.(new Event('open'));
  }

  emitMessage(payload: unknown, eventName?: string) {
    const evt = { data: JSON.stringify(payload) } as MessageEvent;
    if (eventName) {
      this.listeners.get(eventName)?.forEach((l) => l(evt));
      return;
    }
    this.onmessage?.(evt);
  }

  emitError() {
    this.onerror?.(new Event('error'));
  }
}

describe('useLiveEvents', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    FakeEventSource.reset();
    vi.stubGlobal('EventSource', FakeEventSource as unknown as typeof EventSource);
  });

  afterEach(() => {
    vi.runOnlyPendingTimers();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('always requests replay_history=true on every connection', () => {
    renderHook(() => useLiveEvents('http://localhost:8000', 'session-1', true));

    expect(FakeEventSource.instances).toHaveLength(1);
    expect(FakeEventSource.instances[0].url).toContain('replay_history=true');

    // After a transient error the reconnect also uses replay_history=true
    act(() => {
      FakeEventSource.instances[0].emitOpen();
      FakeEventSource.instances[0].emitError();
      vi.advanceTimersByTime(2000);
    });

    expect(FakeEventSource.instances).toHaveLength(2);
    expect(FakeEventSource.instances[1].url).toContain('replay_history=true');
  });

  it('deduplicates replayed events across reconnects', () => {
    const { result } = renderHook(() => useLiveEvents('http://localhost:8000', 'session-1', true));

    const segment = {
      event: 'transcript.segment',
      session_id: 'session-1',
      timestamp: '2026-07-10T12:00:00Z',
      data: { segment: { text: 'hello' } },
    };

    act(() => {
      FakeEventSource.instances[0].emitOpen();
      FakeEventSource.instances[0].emitMessage(segment, 'transcript.segment');
      FakeEventSource.instances[0].emitError();
      vi.advanceTimersByTime(2000);
    });

    // Reconnect replays same event — should still only appear once
    act(() => {
      FakeEventSource.instances[1].emitOpen();
      FakeEventSource.instances[1].emitMessage(segment, 'transcript.segment');
    });

    expect(result.current.events).toHaveLength(1);
    expect(result.current.events[0]).toEqual(segment);
  });

  it('stops reconnecting after a terminal event and closes the connection', () => {
    const { result } = renderHook(() => useLiveEvents('http://localhost:8000', 'session-1', true));

    const stopped = {
      event: 'session.stopped',
      session_id: 'session-1',
      timestamp: '2026-07-10T12:00:05Z',
      data: { status: 'stopped' },
    };

    act(() => {
      FakeEventSource.instances[0].emitOpen();
      FakeEventSource.instances[0].emitMessage(stopped, 'session.stopped');
    });

    expect(result.current.connectionStatus).toBe('closed');
    expect(FakeEventSource.instances[0].closed).toBe(true);

    // onerror after explicit close should not trigger a reconnect
    act(() => {
      FakeEventSource.instances[0].emitError();
      vi.advanceTimersByTime(10_000);
    });

    expect(FakeEventSource.instances).toHaveLength(1);
    expect(result.current.reconnectAttempt).toBe(0);
  });

  it('guards the reconnect timer: if terminal event arrives while waiting, does not open new connection', () => {
    const { result } = renderHook(() => useLiveEvents('http://localhost:8000', 'session-1', true));

    const stopped = {
      event: 'session.stopped',
      session_id: 'session-1',
      timestamp: '2026-07-10T12:00:05Z',
      data: {},
    };

    act(() => {
      FakeEventSource.instances[0].emitOpen();
      // Error fires first (onerror before session.stopped — edge case in some browsers)
      FakeEventSource.instances[0].emitError();
    });

    // Before the reconnect timer fires, the terminal event arrives on the OLD stream
    act(() => {
      FakeEventSource.instances[0].emitMessage(stopped, 'session.stopped');
    });

    // Timer fires — should NOT open a new connection because terminal was seen
    act(() => {
      vi.advanceTimersByTime(10_000);
    });

    expect(FakeEventSource.instances).toHaveLength(1);
    expect(result.current.connectionStatus).toBe('closed');
  });

  it('clears events and resets dedup when session changes', () => {
    const { result, rerender } = renderHook(
      ({ sessionId }: { sessionId: string }) =>
        useLiveEvents('http://localhost:8000', sessionId, true),
      { initialProps: { sessionId: 'session-1' } }
    );

    act(() => {
      FakeEventSource.instances[0].emitOpen();
      FakeEventSource.instances[0].emitMessage(
        { event: 'session.started', session_id: 'session-1', timestamp: 'ts1', data: {} },
        'session.started'
      );
    });

    expect(result.current.events).toHaveLength(1);

    rerender({ sessionId: 'session-2' });

    expect(result.current.events).toHaveLength(0);
    expect(FakeEventSource.instances).toHaveLength(2);
    expect(FakeEventSource.instances[1].url).toContain('session-2');
  });
});
