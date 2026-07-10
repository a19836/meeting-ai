import type { Dispatch, FormEvent, SetStateAction } from 'react';
import { formatPreResult } from '../utils/format';

const MODEL_OPTIONS = ['base.en', 'tiny', 'base', 'small', 'medium', 'large'];
const LANGUAGE_PRESETS = ['auto', 'en', 'es', 'fr', 'de', 'it', 'pt', 'ja', 'zh'];

type StartFormState = {
  session_name: string;
  model: string;
  language: string;
  use_system_audio: boolean;
};

type StopFormState = {
  wait_for_transcription: boolean;
  join_timeout: string;
};

type RecordingSectionProps = {
  status: { is_running?: boolean } | null;
  busy: boolean;
  startForm: StartFormState;
  setStartForm: Dispatch<SetStateAction<StartFormState>>;
  handleStartRecording: (e: FormEvent<HTMLFormElement>) => void | Promise<void>;
  stopForm: StopFormState;
  setStopForm: Dispatch<SetStateAction<StopFormState>>;
  handleStopRecording: (e: FormEvent<HTMLFormElement>) => void | Promise<void>;
  languageInput: string;
  setLanguageInput: (value: string) => void;
  handleLanguageUpdate: (e: FormEvent<HTMLFormElement>) => void | Promise<void>;
  showLanguageControls?: boolean;
};

export default function RecordingSection({
  status,
  busy,
  startForm,
  setStartForm,
  handleStartRecording,
  stopForm,
  setStopForm,
  handleStopRecording,
  languageInput,
  setLanguageInput,
  handleLanguageUpdate,
  showLanguageControls = true,
}: RecordingSectionProps) {
  return (
    <section className="card">
      <h2>Recording Controls (CLI option 1)</h2>

      <div className="grid two">
        <form onSubmit={handleStartRecording} className="stack">
          <h3>Start Recording</h3>
          <label>
            Session Name (optional)
            <input
              value={startForm.session_name}
              onChange={(e) => setStartForm((p) => ({ ...p, session_name: e.target.value }))}
              placeholder="team_sync"
            />
          </label>
          <label>
            Model
            <select
              value={startForm.model}
              onChange={(e) => setStartForm((p) => ({ ...p, model: e.target.value }))}
            >
              {MODEL_OPTIONS.map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>
          </label>
          <label>
            Language
            <input
              list="language-options"
              value={startForm.language}
              onChange={(e) => setStartForm((p) => ({ ...p, language: e.target.value }))}
              placeholder="auto"
            />
            <datalist id="language-options">
              {LANGUAGE_PRESETS.map((lang) => (
                <option key={lang} value={lang} />
              ))}
            </datalist>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={startForm.use_system_audio}
              onChange={(e) => setStartForm((p) => ({ ...p, use_system_audio: e.target.checked }))}
            />
            Include system audio
          </label>
          <button type="submit" disabled={busy || status?.is_running}>
            Start
          </button>
        </form>

        <form onSubmit={handleStopRecording} className="stack">
          <h3>Stop Recording</h3>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={stopForm.wait_for_transcription}
              onChange={(e) =>
                setStopForm((p) => ({ ...p, wait_for_transcription: e.target.checked }))
              }
            />
            Wait for transcription queue to finish
          </label>
          <label>
            Join timeout (seconds)
            <input
              type="number"
              min="0"
              step="0.5"
              value={stopForm.join_timeout}
              onChange={(e) => setStopForm((p) => ({ ...p, join_timeout: e.target.value }))}
              placeholder="optional"
            />
          </label>
          <button type="submit" disabled={busy || !status?.is_running}>
            Stop
          </button>
        </form>
      </div>

      {showLanguageControls && (
      <form onSubmit={handleLanguageUpdate} className="inline-form">
        <label>
          Language mode
          <input
            list="language-options"
            value={languageInput}
            onChange={(e) => setLanguageInput(e.target.value)}
            placeholder="auto"
          />
        </label>
        <button type="submit" disabled={busy}>
          Update Language
        </button>
      </form>
      )}

      <pre dangerouslySetInnerHTML={{ __html: formatPreResult(status || {}) }} />
    </section>
  );
}


