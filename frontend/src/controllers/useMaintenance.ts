import { useState, type FormEvent } from 'react';
import { getScripts, runScript, runAllScripts, runTests } from '../models/maintenance';

type HookMessageSetter = (value: string) => void;
type HookBusySetter = (value: boolean) => void;

function getErrorMessage(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

/**
 * Manages maintenance operations: running individual scripts, run-all, and tests.
 */
export function useMaintenance(
  baseUrl: string,
  setBusy: HookBusySetter,
  setError: HookMessageSetter,
  setMessage: HookMessageSetter
) {
  const [scripts, setScripts] = useState<any[]>([]);
  const [scriptInputs, setScriptInputs] = useState<Record<string, any>>({});
  const [scriptResults, setScriptResults] = useState<Record<string, any>>({});
  const [runAllInput, setRunAllInput] = useState<{
    session_dir: string;
    input_file: string;
    skip_missing_inputs: boolean;
  }>({
    session_dir: '',
    input_file: '',
    skip_missing_inputs: true,
  });
  const [runAllResult, setRunAllResult] = useState<any>(null);
  const [testResult, setTestResult] = useState<any>(null);

  async function refreshScripts() {
    try {
      const result = await getScripts(baseUrl);
      setScripts(result.scripts || []);
      return result;
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load scripts.'));
      setScripts([]);
      return null;
    }
  }

  async function handleRunScript(scriptName: string, inputMode: string) {
    try {
      setBusy(true);
      setError('');
      const input = scriptInputs[scriptName] || {};
      const result = await runScript(
        scriptName,
        {
          session_dir: inputMode?.startsWith('session_dir') ? input.session_dir || null : null,
          input_file: inputMode === 'audio_input_flag' ? input.input_file || null : null,
        },
        baseUrl
      );
      setScriptResults((prev) => ({ ...prev, [scriptName]: result }));
      setMessage(`Script '${scriptName}' executed.`);
    } catch (err) {
      setError(getErrorMessage(err, 'Script execution failed.'));
    } finally {
      setBusy(false);
    }
  }

  async function handleRunAll(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setBusy(true);
      setError('');
      const result = await runAllScripts(
        {
          session_dir: runAllInput.session_dir || null,
          input_file: runAllInput.input_file || null,
          skip_missing_inputs: runAllInput.skip_missing_inputs,
        },
        baseUrl
      );
      setRunAllResult(result);
      setMessage('Run-all scripts completed.');
    } catch (err) {
      setError(getErrorMessage(err, 'Run all scripts failed.'));
    } finally {
      setBusy(false);
    }
  }

  async function handleRunTests() {
    try {
      setBusy(true);
      setError('');
      const result = await runTests(baseUrl);
      setTestResult(result);
      setMessage('Test run finished.');
    } catch (err) {
      setError(getErrorMessage(err, 'Test run failed.'));
    } finally {
      setBusy(false);
    }
  }

  return {
    scripts,
    refreshScripts,
    scriptInputs,
    setScriptInputs,
    scriptResults,
    runAllInput,
    setRunAllInput,
    runAllResult,
    testResult,
    handleRunScript,
    handleRunAll,
    handleRunTests,
  };
}


