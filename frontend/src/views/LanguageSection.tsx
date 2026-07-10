
import type { FormEvent } from 'react';

type LanguageSectionProps = {
  busy: boolean;
  status: { language_mode?: string } | null;
  languageInput: string;
  setLanguageInput: (value: string) => void;
  handleLanguageUpdate: (e: FormEvent<HTMLFormElement>) => void | Promise<void>;
};

export default function LanguageSection({
  busy,
  status,
  languageInput,
  setLanguageInput,
  handleLanguageUpdate,
}: LanguageSectionProps) {
  return (
    <section className="card">
      <h2>Language Selection (CLI option 3)</h2>
      <p>Use <code>auto</code> to detect language from first interventions, or enter an ISO code.</p>

      <form onSubmit={handleLanguageUpdate} className="inline-form">
        <label>
          Language mode
          <input
            value={languageInput}
            onChange={(e) => setLanguageInput(e.target.value)}
            placeholder="auto"
          />
        </label>
        <button type="submit" disabled={busy}>
          Update Language
        </button>
      </form>

      <div className="inline-note">Current mode: {status?.language_mode || 'n/a'}</div>
    </section>
  );
}


