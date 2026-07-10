import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LanguageSection from '../../src/views/LanguageSection';

function renderLanguage(
  overrides: Partial<Parameters<typeof LanguageSection>[0]> = {}
) {
  const defaults = {
    busy: false,
    status: null,
    languageInput: 'auto',
    setLanguageInput: vi.fn(),
    handleLanguageUpdate: vi.fn((e) => e.preventDefault()),
    ...overrides,
  };
  return render(<LanguageSection {...defaults} />);
}

describe('LanguageSection', () => {
  it('renders the section heading', () => {
    renderLanguage();
    expect(screen.getByText(/Language Selection/)).toBeInTheDocument();
  });

  it('renders the language input with the current value', () => {
    renderLanguage({ languageInput: 'pt' });
    expect(screen.getByRole('textbox')).toHaveValue('pt');
  });

  it('shows current mode from status', () => {
    renderLanguage({ status: { language_mode: 'fr' } });
    expect(screen.getByText(/Current mode:.*fr/)).toBeInTheDocument();
  });

  it('shows "n/a" for current mode when status is null', () => {
    renderLanguage({ status: null });
    expect(screen.getByText(/Current mode:.*n\/a/)).toBeInTheDocument();
  });

  it('calls setLanguageInput when the input changes', async () => {
    const user = userEvent.setup();
    const setLanguageInput = vi.fn();
    renderLanguage({ setLanguageInput });

    const input = screen.getByRole('textbox');
    await user.clear(input);
    await user.type(input, 'en');
    expect(setLanguageInput).toHaveBeenCalled();
  });

  it('calls handleLanguageUpdate when the form is submitted', async () => {
    const user = userEvent.setup();
    const handleLanguageUpdate = vi.fn((e) => e.preventDefault());
    renderLanguage({ handleLanguageUpdate });

    await user.click(screen.getByRole('button', { name: /Update Language/i }));
    expect(handleLanguageUpdate).toHaveBeenCalledOnce();
  });

  it('disables the submit button when busy is true', () => {
    renderLanguage({ busy: true });
    expect(screen.getByRole('button', { name: /Update Language/i })).toBeDisabled();
  });

  it('enables the submit button when busy is false', () => {
    renderLanguage({ busy: false });
    expect(screen.getByRole('button', { name: /Update Language/i })).not.toBeDisabled();
  });
});

