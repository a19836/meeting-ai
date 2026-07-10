
type TopBarProps = {
  isRunning?: boolean;
  health: unknown;
  healthError: string;
  statusAvailable: boolean;
  baseUrl: string;
  setBaseUrl: (value: string) => void;
  busy: boolean;
  onRefresh: () => void;
  error: string;
  message: string;
};

export default function TopBar({
  isRunning,
  health,
  healthError,
  statusAvailable,
  baseUrl,
  setBaseUrl,
  busy,
  onRefresh,
  error,
  message,
}: TopBarProps) {
  const healthLabel = health
    ? 'ok'
    : statusAvailable
      ? 'reachable via status (/health unavailable)'
      : 'not loaded';

  return (
    <>
      <header className="topbar card">
        <div>
          <h1>Meeting AI Control Panel</h1>
          <p>Browser UI for the backend CLI/API workflow.</p>
        </div>
        <div className="status-pill">{isRunning ? 'Recording' : 'Idle'}</div>
      </header>

      <section className="card grid two">
        <label>
          Backend API URL
          <input
            value={baseUrl}
            onChange={(e) => setBaseUrl(e.target.value)}
            placeholder="http://127.0.0.1:8000"
          />
        </label>
        <div className="actions align-end">
          <button disabled={busy} onClick={onRefresh}>
            Refresh
          </button>
        </div>
        <div className="inline-note">
          Health: {healthLabel}
          {healthError && !health ? ` - ${healthError}` : ''}
        </div>
      </section>

      {error && <section className="card error">{error}</section>}
      {message && <section className="card success">{message}</section>}
    </>
  );
}


