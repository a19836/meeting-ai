
import { useState } from 'react';
import {
  buildTranscriptSessionFileUrl,
  getTranscriptSessionFiles,
  type TranscriptSession,
  type TranscriptSessionEntry,
} from '../models/maintenance';

type RecordingSession = {
  session_id: string;
  session_name?: string | null;
  status: string;
  updated_at: string;
};

type SessionsSectionProps = {
  baseUrl: string;
  sessions: RecordingSession[];
  transcriptSessions: TranscriptSession[];
  sessionsError?: string;
  transcriptSessionsError?: string;
};

type BrowserState = {
  sessionName: string;
  sessionPath: string;
  currentPrefix: string;
  entries: TranscriptSessionEntry[];
};

function formatBytes(size: number | null): string {
  if (size == null) {
    return '—';
  }
  if (size < 1024) {
    return `${size} B`;
  }
  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`;
  }
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

function getParentPrefix(prefix: string): string {
  if (!prefix) {
    return '';
  }
  const parts = prefix.split('/').filter(Boolean);
  parts.pop();
  return parts.join('/');
}

export default function SessionsSection({
  baseUrl,
  sessions,
  transcriptSessions,
  sessionsError = '',
  transcriptSessionsError = '',
}: SessionsSectionProps) {
  const safeSessions = sessions || [];
  const safeTranscriptSessions = transcriptSessions || [];
  const [browserState, setBrowserState] = useState<BrowserState | null>(null);
  const [browserBusy, setBrowserBusy] = useState(false);
  const [browserError, setBrowserError] = useState('');

  async function openTranscriptSession(session: TranscriptSession, prefix = '') {
    try {
      setBrowserBusy(true);
      setBrowserError('');
      const response = await getTranscriptSessionFiles(session.name, baseUrl, prefix);
      setBrowserState({
        sessionName: response.session_name,
        sessionPath: response.session_path,
        currentPrefix: response.current_prefix,
        entries: response.entries || [],
      });
    } catch (err) {
      setBrowserError(err instanceof Error ? err.message : 'Failed to load transcript folder contents.');
    } finally {
      setBrowserBusy(false);
    }
  }

  return (
    <section className="card">
      <h2>Sessions &amp; Transcript Folders</h2>
      <p className="muted">
        Recording sessions: {safeSessions.length} | Transcript paths: {safeTranscriptSessions.length}
      </p>
      <div className="grid two">
        <div>
          <h3>Recording Sessions</h3>
          {sessionsError && <p className="muted">Sessions error: {sessionsError}</p>}
          {safeSessions.length === 0 ? (
            <p className="muted">No recording sessions returned yet.</p>
          ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Status</th>
                <th>Updated</th>
              </tr>
            </thead>
            <tbody>
              {safeSessions.map((session) => (
                <tr key={session.session_id}>
                  <td>{session.session_name || session.session_id}</td>
                  <td>{session.status}</td>
                  <td>{session.updated_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
          )}
        </div>

        <div>
          <h3>Transcript Session Paths</h3>
          {transcriptSessionsError && (
            <p className="muted">Transcript sessions error: {transcriptSessionsError}</p>
          )}
          {safeTranscriptSessions.length === 0 ? (
            <p className="muted">No transcript session paths returned yet.</p>
          ) : (
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Path</th>
                <th>Browse</th>
              </tr>
            </thead>
            <tbody>
              {safeTranscriptSessions.map((session) => (
                <tr key={`${session.name}-${session.path}`}>
                  <td>{session.name}</td>
                  <td className="mono">{session.path}</td>
                  <td>
                    <button type="button" onClick={() => openTranscriptSession(session)} disabled={browserBusy}>
                      Open files
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          )}

          {browserError && <p className="muted section-top">Browser error: {browserError}</p>}

          {browserState && (
            <div className="transcript-modal-backdrop" onClick={() => setBrowserState(null)}>
              <div className="transcript-modal" onClick={(e) => e.stopPropagation()}>
                <div className="transcript-browser">
              <div className="transcript-browser-header">
                <div>
                  <h4>Files in {browserState.sessionName}</h4>
                  <div className="mono">{browserState.sessionPath}</div>
                  <div className="muted">
                    Current folder: {browserState.currentPrefix || '/'}
                  </div>
                </div>
                <div className="actions">
                  {browserState.currentPrefix && (
                    <button
                      type="button"
                      disabled={browserBusy}
                      onClick={() =>
                        openTranscriptSession(
                          { name: browserState.sessionName, path: browserState.sessionPath },
                          getParentPrefix(browserState.currentPrefix)
                        )
                      }
                    >
                      Up one level
                    </button>
                  )}
                  <button type="button" onClick={() => setBrowserState(null)}>
                    Close
                  </button>
                </div>
              </div>

              {browserBusy ? (
                <p className="muted">Loading transcript files…</p>
              ) : browserState.entries.length === 0 ? (
                <p className="muted">This transcript folder is empty.</p>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Type</th>
                      <th>Size</th>
                      <th>Modified</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {browserState.entries.map((entry) => (
                      <tr key={entry.relative_path}>
                        <td className="mono">{entry.name}</td>
                        <td>{entry.is_dir ? 'Folder' : 'File'}</td>
                        <td>{formatBytes(entry.size)}</td>
                        <td>{entry.modified_at}</td>
                        <td>
                          <div className="actions transcript-file-actions">
                            {entry.is_dir ? (
                              <button
                                type="button"
                                onClick={() =>
                                  openTranscriptSession(
                                    { name: browserState.sessionName, path: browserState.sessionPath },
                                    entry.relative_path
                                  )
                                }
                              >
                                Open folder
                              </button>
                            ) : (
                              <>
                                <a
                                  href={buildTranscriptSessionFileUrl(
                                    browserState.sessionName,
                                    entry.relative_path,
                                    baseUrl,
                                    false
                                  )}
                                  target="_blank"
                                  rel="noreferrer"
                                >
                                  Open
                                </a>
                                <a
                                  href={buildTranscriptSessionFileUrl(
                                    browserState.sessionName,
                                    entry.relative_path,
                                    baseUrl,
                                    true
                                  )}
                                >
                                  Download
                                </a>
                              </>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}


