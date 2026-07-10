import { describe, it, expect, vi, beforeAll } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ScriptResultViewer from '../../src/views/ScriptResultViewer';

// clipboard.writeText is not available in jsdom — stub it globally
beforeAll(() => {
  Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: vi.fn().mockResolvedValue(undefined) },
    configurable: true,
  });
});

const RESULT_WITH_OUTPUT = {
  success: true,
  returncode: 0,
  command: ['python3', 'scripts/diagnose.py'],
  stdout: 'All checks passed\nAudio OK',
  stderr: '',
};

const RESULT_FAILED = {
  success: false,
  returncode: 1,
  command: ['python3', 'scripts/diagnose.py'],
  stdout: '',
  stderr: 'Error: device not found',
};

describe('ScriptResultViewer', () => {
  it('renders the provided title', () => {
    render(<ScriptResultViewer title="My Script" result={RESULT_WITH_OUTPUT} />);
    expect(screen.getByText('My Script')).toBeInTheDocument();
  });

  it('shows a Summary tab by default', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);
    expect(screen.getByText('Summary')).toBeInTheDocument();
  });

  it('shows a Stdout tab when stdout is non-empty', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);
    expect(screen.getByText('Stdout')).toBeInTheDocument();
  });

  it('does not show a Stdout tab when stdout is empty', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_FAILED} />);
    expect(screen.queryByText('Stdout')).not.toBeInTheDocument();
  });

  it('shows a Stderr tab when stderr is non-empty', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_FAILED} />);
    expect(screen.getByText('Stderr')).toBeInTheDocument();
  });

  it('always shows a Raw JSON tab', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);
    expect(screen.getByText('Raw JSON')).toBeInTheDocument();
  });

  it('shows success status in the Summary tab', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);
    // Summary is the default active tab — the <pre> innerHTML reflects it
    const pre = document.querySelector('pre');
    expect(pre?.innerHTML ?? '').toContain('success: true');
  });

  it('switches to Stdout tab on click', async () => {
    const user = userEvent.setup();
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);

    await user.click(screen.getByText('Stdout'));
    const pre = document.querySelector('pre');
    expect(pre?.innerHTML ?? '').toContain('All checks passed');
  });

  it('switches to Stderr tab on click', async () => {
    const user = userEvent.setup();
    render(<ScriptResultViewer title="Test" result={RESULT_FAILED} />);

    await user.click(screen.getByText('Stderr'));
    const pre = document.querySelector('pre');
    expect(pre?.innerHTML ?? '').toContain('Error: device not found');
  });

  it('switches to Raw JSON tab on click', async () => {
    const user = userEvent.setup();
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);

    await user.click(screen.getByText('Raw JSON'));
    const pre = document.querySelector('pre');
    expect(pre?.innerHTML ?? '').toContain('returncode');
  });

  it('shows the Copy button', () => {
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);
    expect(screen.getByRole('button', { name: /Copy/i })).toBeInTheDocument();
  });

  it('shows "Copied" feedback after clicking Copy', async () => {
    const user = userEvent.setup();
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);

    await user.click(screen.getByRole('button', { name: /Copy/i }));
    await waitFor(() => expect(screen.getByText('Copied')).toBeInTheDocument());
  });

  it('marks the active tab with "active" class', async () => {
    const user = userEvent.setup();
    render(<ScriptResultViewer title="Test" result={RESULT_WITH_OUTPUT} />);

    await user.click(screen.getByText('Stdout'));
    const stdoutBtn = screen.getByText('Stdout').closest('button');
    expect(stdoutBtn).toHaveClass('active');

    const summaryBtn = screen.getByText('Summary').closest('button');
    expect(summaryBtn).not.toHaveClass('active');
  });
});


