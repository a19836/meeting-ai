import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import DashboardSection from '../../src/views/DashboardSection';

function renderDashboard(overrides: Partial<Parameters<typeof DashboardSection>[0]> = {}) {
  const defaultProps = {
    status: null,
    sessionsCount: 0,
    transcriptCount: 0,
    runningSessionId: null,
    ...overrides,
  };
  return render(<DashboardSection {...defaultProps} />);
}

describe('DashboardSection', () => {
  it('renders all six status tile labels', () => {
    renderDashboard();
    expect(screen.getByText('Recorder')).toBeInTheDocument();
    expect(screen.getByText('Current Session')).toBeInTheDocument();
    expect(screen.getByText(/Transcriber File Queue/)).toBeInTheDocument();
    expect(screen.getByText('Saved Recording Sessions')).toBeInTheDocument();
    expect(screen.getByText('Transcript Folders')).toBeInTheDocument();
    expect(screen.getByText('Language Mode')).toBeInTheDocument();
  });

  it('shows "Idle" when status is null', () => {
    renderDashboard({ status: null });
    expect(screen.getByText('Idle')).toBeInTheDocument();
  });

  it('shows "Idle" when status.is_running is false', () => {
    renderDashboard({ status: { is_running: false } });
    expect(screen.getByText('Idle')).toBeInTheDocument();
  });

  it('shows "Running" when status.is_running is true', () => {
    renderDashboard({ status: { is_running: true } });
    expect(screen.getByText('Running')).toBeInTheDocument();
  });

  it('shows the session name when provided in status', () => {
    renderDashboard({ status: { is_running: true, session_name: 'my_meeting' } });
    expect(screen.getByText('my_meeting')).toBeInTheDocument();
  });

  it('falls back to runningSessionId when status has no session_name', () => {
    renderDashboard({ runningSessionId: 'sess-42', status: { is_running: true } });
    expect(screen.getByText('sess-42')).toBeInTheDocument();
  });

  it('shows "None" when neither session_name nor runningSessionId is set', () => {
    renderDashboard({ runningSessionId: null, status: null });
    expect(screen.getByText('None')).toBeInTheDocument();
  });

  it('shows the sessions count', () => {
    renderDashboard({ sessionsCount: 7 });
    expect(screen.getByText('7')).toBeInTheDocument();
  });

  it('shows the transcript count', () => {
    renderDashboard({ transcriptCount: 3 });
    expect(screen.getByText('3')).toBeInTheDocument();
  });

  it('shows language mode from status', () => {
    renderDashboard({ status: { language_mode: 'pt' } });
    expect(screen.getByText('pt')).toBeInTheDocument();
  });

  it('shows "n/a" when language_mode is absent', () => {
    renderDashboard({ status: null });
    expect(screen.getByText('n/a')).toBeInTheDocument();
  });

  it('shows queue counts from transcriber_status', () => {
    renderDashboard({
      status: {
        transcriber_status: { pending_count: 2, processing_count: 1, failed_count: 0 },
      },
    });
    expect(screen.getByText('2 / 1 / 0')).toBeInTheDocument();
  });
});

