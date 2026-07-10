import type { Dispatch, FormEvent, SetStateAction } from 'react';
import ScriptResultViewer from './ScriptResultViewer';

type ScriptDescriptor = {
  name: string;
  input_mode?: string | null;
};

type ScriptInputState = {
  session_dir?: string;
  input_file?: string;
};

type RunAllInputState = {
  session_dir: string;
  input_file: string;
  skip_missing_inputs: boolean;
};

type MaintenanceSectionProps = {
  scripts: ScriptDescriptor[];
  busy: boolean;
  scriptInputs: Record<string, ScriptInputState>;
  setScriptInputs: Dispatch<SetStateAction<Record<string, ScriptInputState>>>;
  scriptResults: Record<string, any>;
  handleRunScript: (scriptName: string, inputMode: string) => void | Promise<void>;
  runAllInput: RunAllInputState;
  setRunAllInput: Dispatch<SetStateAction<RunAllInputState>>;
  runAllResult: any;
  handleRunAll: (e: FormEvent<HTMLFormElement>) => void | Promise<void>;
  testResult: any;
  handleRunTests: () => void | Promise<void>;
  showScripts?: boolean;
  showTests?: boolean;
};

export default function MaintenanceSection({
  scripts,
  busy,
  scriptInputs,
  setScriptInputs,
  scriptResults,
  handleRunScript,
  runAllInput,
  setRunAllInput,
  runAllResult,
  handleRunAll,
  testResult,
  handleRunTests,
  showScripts = true,
  showTests = true,
}: MaintenanceSectionProps) {
  return (
    <>
      {showScripts && (
        <section className="card">
          <h2>Run Scripts (CLI option 4)</h2>

          <div className="stack">
            {scripts.length === 0 ? (
              <div className="muted">No scripts loaded yet. Refreshing or waiting for backend response...</div>
            ) : (
              scripts.map((script) => {
                const input = scriptInputs[script.name] || { session_dir: '', input_file: '' };
                const result = scriptResults[script.name];
                return (
                  <article key={script.name} className="script-card">
                    <div className="script-header">
                      <div>
                        <strong>{script.name}</strong>
                        <span className="mono">{script.input_mode || 'no input required'}</span>
                      </div>
                      <button
                        disabled={busy}
                        onClick={() => handleRunScript(script.name, script.input_mode)}
                      >
                        Run
                      </button>
                    </div>

                    {script.input_mode?.startsWith('session_dir') && (
                      <label>
                        Session directory
                        <input
                          value={input.session_dir || ''}
                          onChange={(e) =>
                            setScriptInputs((prev) => ({
                              ...prev,
                              [script.name]: { ...input, session_dir: e.target.value },
                            }))
                          }
                          placeholder="/absolute/path/to/transcripts/session"
                        />
                      </label>
                    )}

                    {script.input_mode === 'audio_input_flag' && (
                      <label>
                        Input audio file
                        <input
                          value={input.input_file || ''}
                          onChange={(e) =>
                            setScriptInputs((prev) => ({
                              ...prev,
                              [script.name]: { ...input, input_file: e.target.value },
                            }))
                          }
                          placeholder="/absolute/path/to/audio.wav"
                        />
                      </label>
                    )}

                    {result && (
                      <details>
                        <summary>
                          Result: {result.success ? 'success' : 'failed'} (exit{' '}
                          {String(result.returncode)})
                        </summary>
                        <ScriptResultViewer title={`Script: ${script.name}`} result={result} />
                      </details>
                    )}
                  </article>
                );
              })
            )}
          </div>

          <form onSubmit={handleRunAll} className="stack section-top">
            <h3>Run All Scripts</h3>
            <label>
              Session directory (optional)
              <input
                value={runAllInput.session_dir}
                onChange={(e) => setRunAllInput((p) => ({ ...p, session_dir: e.target.value }))}
                placeholder="/absolute/path/to/transcripts/session"
              />
            </label>
            <label>
              Input file (optional)
              <input
                value={runAllInput.input_file}
                onChange={(e) => setRunAllInput((p) => ({ ...p, input_file: e.target.value }))}
                placeholder="/absolute/path/to/audio.wav"
              />
            </label>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={runAllInput.skip_missing_inputs}
                onChange={(e) =>
                  setRunAllInput((p) => ({ ...p, skip_missing_inputs: e.target.checked }))
                }
              />
              Skip scripts with missing required input
            </label>
            <button type="submit" disabled={busy}>
              Run All
            </button>
          </form>

          {runAllResult && <ScriptResultViewer title="Run All Scripts" result={runAllResult} />}
        </section>
      )}

      {showTests && (
        <section className="card">
          <h2>Run Tests (CLI option 5)</h2>
          <button disabled={busy} onClick={handleRunTests}>
            Run Backend Tests
          </button>
          {testResult && <ScriptResultViewer title="Backend Tests" result={testResult} />}
        </section>
      )}
    </>
  );
}


