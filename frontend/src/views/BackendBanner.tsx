
type BackendBannerProps = {
  health: unknown;
  healthError: string;
  healthCheckedAt: string | null;
  statusAvailable: boolean;
  statusError: string;
  statusCheckedAt: string | null;
  sseStatus: string;
  reconnectAttempt: number;
  sseError: string;
};

function formatCheckedAt(timestamp: string | null) {
  if (!timestamp) {
    return 'never';
  }
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) {
    return timestamp;
  }
  return date.toLocaleTimeString();
}

export default function BackendBanner({
  health,
  healthError,
  healthCheckedAt,
  statusAvailable,
  statusError,
  statusCheckedAt,
  sseStatus,
  reconnectAttempt,
  sseError,
}: BackendBannerProps) {
  const backendUp = statusAvailable || (Boolean(health) && !healthError);
  const backendLabel = statusAvailable
    ? 'reachable (status endpoint)'
    : backendUp
      ? 'healthy'
      : 'unreachable';

  return (
    <section className={`card banner ${backendUp ? 'banner-ok' : 'banner-warn'}`}>
      <div>
        <strong>Backend:</strong> {backendLabel}
        {'  '}
        <span className="muted">
          Last check: {formatCheckedAt(statusCheckedAt || healthCheckedAt)}
        </span>
      </div>
      <div>
        <strong>SSE:</strong> {sseStatus}
        {reconnectAttempt > 0 ? ` (retry #${reconnectAttempt})` : ''}
      </div>
      {statusError && <div className="muted">Status error: {statusError}</div>}
      {healthError && <div className="muted">Health error: {healthError}</div>}
      {sseError && <div className="muted">Event stream: {sseError}</div>}
    </section>
  );
}


