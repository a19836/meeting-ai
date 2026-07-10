import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import BackendBanner from '../../src/views/BackendBanner';

function renderBanner(overrides: Partial<Parameters<typeof BackendBanner>[0]> = {}) {
  const defaults = {
    health: null,
    healthError: '',
    healthCheckedAt: null,
    statusAvailable: false,
    statusError: '',
    statusCheckedAt: null,
    sseStatus: 'idle',
    reconnectAttempt: 0,
    sseError: '',
    ...overrides,
  };
  return render(<BackendBanner {...defaults} />);
}

describe('BackendBanner', () => {
  it('shows "unreachable" when nothing is available', () => {
    renderBanner();
    expect(screen.getByText(/unreachable/)).toBeInTheDocument();
  });

  it('shows "healthy" when health is truthy and no error', () => {
    renderBanner({ health: { status: 'ok' }, healthError: '' });
    expect(screen.getByText(/healthy/)).toBeInTheDocument();
  });

  it('shows "reachable (status endpoint)" when statusAvailable is true', () => {
    renderBanner({ statusAvailable: true });
    expect(screen.getByText(/reachable \(status endpoint\)/)).toBeInTheDocument();
  });

  it('displays the SSE status', () => {
    renderBanner({ sseStatus: 'open' });
    expect(screen.getByText(/open/)).toBeInTheDocument();
  });

  it('displays retry number when reconnectAttempt > 0', () => {
    renderBanner({ sseStatus: 'reconnecting', reconnectAttempt: 3 });
    expect(screen.getByText(/retry #3/)).toBeInTheDocument();
  });

  it('does not show retry text when reconnectAttempt is 0', () => {
    renderBanner({ reconnectAttempt: 0 });
    expect(screen.queryByText(/retry/)).not.toBeInTheDocument();
  });

  it('shows a health error message when provided', () => {
    renderBanner({ healthError: 'Connection refused' });
    expect(screen.getByText(/Connection refused/)).toBeInTheDocument();
  });

  it('shows a status error message when provided', () => {
    renderBanner({ statusError: 'Status endpoint unavailable' });
    expect(screen.getByText(/Status endpoint unavailable/)).toBeInTheDocument();
  });

  it('shows an SSE error when provided', () => {
    renderBanner({ sseError: 'Disconnected from event stream, retrying...' });
    expect(screen.getByText(/Disconnected from event stream/)).toBeInTheDocument();
  });

  it('does not show error text when errors are empty strings', () => {
    renderBanner({ healthError: '', statusError: '', sseError: '' });
    expect(screen.queryByText(/Health error/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Status error/)).not.toBeInTheDocument();
  });

  it('shows "Last check:" label with time from statusCheckedAt', () => {
    renderBanner({ statusCheckedAt: new Date('2026-07-10T12:00:00').toISOString() });
    expect(screen.getByText(/Last check:/)).toBeInTheDocument();
  });

  it('shows "Last check: never" when both timestamps are null', () => {
    renderBanner({ healthCheckedAt: null, statusCheckedAt: null });
    expect(screen.getByText(/Last check: never/)).toBeInTheDocument();
  });
});

