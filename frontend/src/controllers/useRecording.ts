import { useState, useEffect, useMemo, type FormEvent } from 'react';
import {
  health as getHealth,
  getStatus,
  getSessions,
  getCurrentSession,
  startRecording,
  stopRecording,
  updateLanguage,
} from '../models/recording';
import { getAudioDevices } from '../models/audio';
import { getTranscriptSessions } from '../models/maintenance';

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

type HookMessageSetter = (value: string) => void;
type HookBusySetter = (value: boolean) => void;

function getErrorMessage(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

/**
 * Manages all recording-related state and API interactions.
 * Owns: status polling, start/stop/language actions, sessions, audio devices, scripts list.
 */
export function useRecording(
  baseUrl: string,
  setBusy: HookBusySetter,
  setError: HookMessageSetter,
  setMessage: HookMessageSetter
) {
  const [health, setHealth] = useState<any>(null);
  const [healthCheckedAt, setHealthCheckedAt] = useState<string | null>(null);
  const [healthError, setHealthError] = useState('');
  const [status, setStatus] = useState<any>(null);
  const [statusCheckedAt, setStatusCheckedAt] = useState<string | null>(null);
  const [statusError, setStatusError] = useState('');
  const [sessions, setSessions] = useState<any[]>([]);
  const [sessionsError, setSessionsError] = useState('');
  const [currentSession, setCurrentSession] = useState<any>(null);
  const [audioDevices, setAudioDevices] = useState<{ devices: any[]; pulse_sources: any[] }>({
    devices: [],
    pulse_sources: [],
  });
  const [audioDevicesError, setAudioDevicesError] = useState('');
  const [transcriptSessions, setTranscriptSessions] = useState<any[]>([]);
  const [transcriptSessionsError, setTranscriptSessionsError] = useState('');

  const [startForm, setStartForm] = useState<StartFormState>({
    session_name: '',
    model: 'base.en',
    language: 'auto',
    use_system_audio: true,
  });
  const [stopForm, setStopForm] = useState<StopFormState>({
    wait_for_transcription: true,
    join_timeout: '',
  });
  const [languageInput, setLanguageInput] = useState('auto');

  const runningSessionId = useMemo<string | null>(
    () => status?.session_id || currentSession?.session_id || null,
    [status, currentSession]
  );

  async function refreshAudioDevices(options: { silent?: boolean } = {}) {
    const { silent = false } = options;
    try {
      const res = await getAudioDevices(baseUrl);
      setAudioDevices(res || { devices: [], pulse_sources: [] });
      setAudioDevicesError('');
      return true;
    } catch (err) {
      setAudioDevicesError(getErrorMessage(err, 'Failed to load audio devices'));
      if (!silent) {
        setError(getErrorMessage(err, 'Failed to load audio devices'));
      }
      return false;
    }
  }

  async function refreshSessionData(options: { silent?: boolean } = {}) {
    const { silent = false } = options;
    const settled = await Promise.allSettled([
      getSessions(baseUrl),
      getCurrentSession(baseUrl),
      getTranscriptSessions(baseUrl),
    ]);

    const [sessionsRes, currentRes, transcriptRes] = settled;

    if (sessionsRes.status === 'fulfilled') {
      setSessions(sessionsRes.value?.sessions || []);
      setSessionsError('');
    } else {
      setSessionsError(sessionsRes.reason?.message || 'Failed to load recording sessions');
      if (!silent) {
        setError(sessionsRes.reason?.message || 'Failed to load recording sessions');
      }
    }

    if (currentRes.status === 'fulfilled') {
      setCurrentSession(currentRes.value?.session || null);
    }

    if (transcriptRes.status === 'fulfilled') {
      setTranscriptSessions(transcriptRes.value?.sessions || []);
      setTranscriptSessionsError('');
    } else {
      setTranscriptSessionsError(transcriptRes.reason?.message || 'Failed to load transcript sessions');
      if (!silent) {
        setError(transcriptRes.reason?.message || 'Failed to load transcript sessions');
      }
    }
  }

  async function refreshAll(options: { silent?: boolean } = {}) {
    const { silent = false } = options;
    if (!silent) {
      setError('');
    }
    const settled = await Promise.allSettled([
      getHealth(baseUrl),
      getStatus(baseUrl),
      getSessions(baseUrl),
      getCurrentSession(baseUrl),
      getAudioDevices(baseUrl),
      getTranscriptSessions(baseUrl),
    ]);

    const [
      healthRes,
      statusRes,
      sessionsRes,
      currentRes,
      audioRes,
      transcriptRes,
    ] = settled;

    const failures = [];

    if (healthRes.status === 'fulfilled') {
      setHealth(healthRes.value);
      setHealthCheckedAt(new Date().toISOString());
      setHealthError('');
    } else {
      setHealth(null);
      setHealthCheckedAt(new Date().toISOString());
      setHealthError(healthRes.reason?.message || 'Backend not reachable');
      failures.push('health');
    }

    if (statusRes.status === 'fulfilled') {
      setStatus(statusRes.value);
      setStatusCheckedAt(new Date().toISOString());
      setStatusError('');
      if (statusRes.value.language_mode) {
        setLanguageInput(statusRes.value.language_mode);
      }
    } else {
      setStatusError(statusRes.reason?.message || 'Status endpoint unavailable');
      failures.push('recording status');
    }

    if (sessionsRes.status === 'fulfilled') {
      setSessions(sessionsRes.value?.sessions || []);
      setSessionsError('');
    } else {
      setSessionsError(sessionsRes.reason?.message || 'Failed to load recording sessions');
      failures.push('sessions');
    }

    if (currentRes.status === 'fulfilled') {
      setCurrentSession(currentRes.value?.session || null);
    } else {
      failures.push('current session');
    }

    if (audioRes.status === 'fulfilled') {
      setAudioDevices(audioRes.value);
      setAudioDevicesError('');
    } else {
      setAudioDevicesError(audioRes.reason?.message || 'Failed to load audio devices');
      failures.push('audio devices');
    }

    if (transcriptRes.status === 'fulfilled') {
      setTranscriptSessions(transcriptRes.value?.sessions || []);
      setTranscriptSessionsError('');
    } else {
      setTranscriptSessionsError(transcriptRes.reason?.message || 'Failed to load transcript sessions');
      failures.push('transcript sessions');
    }

    if (failures.length > 0) {
      // If status works but /health does not, backend is still reachable for core features.
      if (failures.length === 1 && failures[0] === 'health') {
        if (!silent) {
          setMessage('Connected via status endpoint; /health endpoint is unavailable.');
        }
        return;
      }
      if (!silent) {
        setError(`Some data failed to load: ${failures.join(', ')}.`);
        setMessage('Data refreshed with partial results.');
      }
      return;
    }

    if (!silent) {
      setMessage('Data refreshed from backend API.');
    }
  }

  async function handleStartRecording(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setBusy(true);
      setError('');
      const result = await startRecording(
        {
          session_name: startForm.session_name || null,
          model: startForm.model || null,
          language: startForm.language || null,
          use_system_audio: startForm.use_system_audio,
        },
        baseUrl
      );
      setStatus(result);
      setMessage(`Recording started (${result.session_name || result.session_id}).`);
      await refreshAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to start recording.'));
    } finally {
      setBusy(false);
    }
  }

  async function handleStopRecording(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setBusy(true);
      setError('');
      const result = await stopRecording(
        {
          wait_for_transcription: stopForm.wait_for_transcription,
          join_timeout: stopForm.join_timeout ? Number(stopForm.join_timeout) : null,
        },
        baseUrl
      );
      setStatus(result);
      setMessage('Stop request sent.');
      await refreshAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to stop recording.'));
    } finally {
      setBusy(false);
    }
  }

  async function handleLanguageUpdate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setBusy(true);
      setError('');
      const updated = await updateLanguage(languageInput.trim().toLowerCase(), baseUrl);
      setStatus(updated);
      if (updated?.language_mode) {
        setLanguageInput(updated.language_mode);
      }
      setMessage(`Language mode updated to ${updated.language_mode}.`);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update language.'));
    } finally {
      setBusy(false);
    }
  }

  // Status polling — background, does not touch busy state.
  useEffect(() => {
    refreshAll();
    const statusTimer = window.setInterval(() => {
      getStatus(baseUrl)
        .then((res) => {
          setStatus(res);
          setStatusCheckedAt(new Date().toISOString());
          setStatusError('');
        })
        .catch((err) => {
          setStatusError(err.message || 'Status endpoint unavailable');
        });
    }, 2000);

    const healthTimer = window.setInterval(() => {
      getHealth(baseUrl)
        .then((res) => {
          setHealth(res);
          setHealthCheckedAt(new Date().toISOString());
          setHealthError('');
        })
        .catch((err) => {
          setHealth(null);
          setHealthCheckedAt(new Date().toISOString());
          setHealthError(err.message || 'Backend not reachable');
        });
    }, 10000);

    // Keep non-status dashboard data warm (devices, sessions, transcripts) without noisy banners.
    const sessionTimer = window.setInterval(() => {
      refreshSessionData({ silent: true });
    }, 7000);

    const fullRefreshTimer = window.setInterval(() => {
      refreshAll({ silent: true });
    }, 30000);

    return () => {
      window.clearInterval(statusTimer);
      window.clearInterval(healthTimer);
      window.clearInterval(sessionTimer);
      window.clearInterval(fullRefreshTimer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [baseUrl]);

  // Keep Recording option 1 and Language option 3 inputs in sync.
  useEffect(() => {
    const normalized = startForm.language ?? '';
    if (languageInput !== normalized) {
      setLanguageInput(normalized);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startForm.language]);

  useEffect(() => {
    setStartForm((prev) => {
      const normalized = languageInput ?? '';
      if ((prev.language ?? '') === normalized) {
        return prev;
      }
      return { ...prev, language: normalized };
    });
  }, [languageInput]);

  return {
    health,
    healthCheckedAt,
    healthError,
    statusCheckedAt,
    statusError,
    status,
    sessions,
    sessionsError,
    currentSession,
    audioDevices,
    audioDevicesError,
    transcriptSessions,
    transcriptSessionsError,
    runningSessionId,
    startForm,
    setStartForm,
    stopForm,
    setStopForm,
    languageInput,
    setLanguageInput,
    refreshAll,
    refreshAudioDevices,
    refreshSessionData,
    handleStartRecording,
    handleStopRecording,
    handleLanguageUpdate,
  };
}



