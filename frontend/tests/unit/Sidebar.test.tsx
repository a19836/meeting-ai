import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Sidebar from '../../src/views/Sidebar';

const NAV_LABELS = [
  'Dashboard',
  '1) Start/Stop Recording',
  '2) Audio Devices',
  '3) Language Selection',
  '4) Run Scripts',
  '5) Run Tests',
  'Events (Live SSE)',
];

const NAV_IDS = ['dashboard', 'recording', 'audio', 'language', 'scripts', 'tests', 'events'];

function renderSidebar(activePage = 'dashboard', onNavigate = vi.fn(), onToggle = vi.fn()) {
  return render(
    <Sidebar activePage={activePage} onNavigate={onNavigate} onToggleVisibility={onToggle} />
  );
}

describe('Sidebar', () => {
  it('renders all navigation items', () => {
    renderSidebar();
    for (const label of NAV_LABELS) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
  });

  it('applies "active" class only to the current page button', () => {
    renderSidebar('recording');
    const activeBtn = screen.getByText('1) Start/Stop Recording').closest('button');
    expect(activeBtn).toHaveClass('active');

    const inactiveBtn = screen.getByText('Dashboard').closest('button');
    expect(inactiveBtn).not.toHaveClass('active');
  });

  it('calls onNavigate with the correct page id when a nav item is clicked', async () => {
    const user = userEvent.setup();
    const onNavigate = vi.fn();
    renderSidebar('dashboard', onNavigate);

    await user.click(screen.getByText('2) Audio Devices'));
    expect(onNavigate).toHaveBeenCalledWith('audio');
  });

  it('calls onNavigate for every nav item with the right id', async () => {
    const user = userEvent.setup();
    const onNavigate = vi.fn();
    renderSidebar('dashboard', onNavigate);

    for (let i = 0; i < NAV_LABELS.length; i++) {
      await user.click(screen.getByText(NAV_LABELS[i]));
      expect(onNavigate).toHaveBeenCalledWith(NAV_IDS[i]);
    }
    expect(onNavigate).toHaveBeenCalledTimes(NAV_LABELS.length);
  });

  it('calls onToggleVisibility when the "Hide" button is clicked', async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();
    renderSidebar('dashboard', vi.fn(), onToggle);

    await user.click(screen.getByText('Hide'));
    expect(onToggle).toHaveBeenCalledOnce();
  });

  it('renders a Navigation heading', () => {
    renderSidebar();
    expect(screen.getByText('Navigation')).toBeInTheDocument();
  });
});

