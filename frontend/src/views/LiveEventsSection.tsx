import { formatPreResult } from '../utils/format';

type LiveEvent = {
  event?: string;
  timestamp?: string;
  data?: unknown;
};

type LiveEventsSectionProps = {
  events: LiveEvent[];
  runningSessionId: string | null;
  connectionStatus: string;
  reconnectAttempt: number;
};

export default function LiveEventsSection({
  events,
  runningSessionId,
  connectionStatus,
  reconnectAttempt,
}: LiveEventsSectionProps) {
  return (
    <section className="card">
      <h2>Live Events (SSE)</h2>
      <p>Streaming from current session: {runningSessionId || 'none'}</p>
      <p className="muted">
        Stream status: {connectionStatus}
        {reconnectAttempt > 0 ? ` (retry #${reconnectAttempt})` : ''}
      </p>
      <div className="events">
        {events.length === 0 ? (
          <p className="muted">No events yet.</p>
        ) : (
          events.map((evt, idx) => (
            <article key={`${evt.timestamp}-${idx}`} className="event-row">
              <div>
                <strong>{evt.event}</strong>
                <span className="muted">{evt.timestamp}</span>
              </div>
              <pre dangerouslySetInnerHTML={{ __html: formatPreResult(evt.data || {}) }} />
            </article>
          ))
        )}
      </div>
    </section>
  );
}


