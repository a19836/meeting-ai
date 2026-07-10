
type StatusTileProps = {
  label: string;
  value: string | number;
};

type DashboardSectionProps = {
  status: any;
  sessionsCount: number;
  transcriptCount: number;
  runningSessionId: string | null;
};

function StatusTile({ label, value }: StatusTileProps) {
  return (
    <article className="status-tile card">
      <div className="muted">{label}</div>
      <strong>{value}</strong>
    </article>
  );
}

export default function DashboardSection({
  status,
  sessionsCount,
  transcriptCount,
  runningSessionId,
}: DashboardSectionProps) {
  return (
    <section className="grid two">
      <StatusTile label="Recorder" value={status?.is_running ? 'Running' : 'Idle'} />
      <StatusTile label="Current Session" value={status?.session_name || runningSessionId || 'None'} />
      <StatusTile
        label="Transcriber File Queue (pending/processing/failed)"
        value={`${status?.transcriber_status?.pending_count ?? 0} / ${status?.transcriber_status?.processing_count ?? 0} / ${status?.transcriber_status?.failed_count ?? 0}`}
      />
      <StatusTile label="Saved Recording Sessions" value={sessionsCount} />
      <StatusTile label="Transcript Folders" value={transcriptCount} />
      <StatusTile label="Language Mode" value={status?.language_mode || 'n/a'} />
    </section>
  );
}


