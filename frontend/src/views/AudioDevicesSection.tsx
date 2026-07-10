
type AudioDevice = {
  index: string | number;
  name: string;
  max_input_channels: number;
  max_output_channels: number;
};

type PulseSource = {
  index: string | number;
  name: string;
  state?: string;
  is_monitor?: boolean;
};

type AudioDevicesSectionProps = {
  audioDevices: {
    devices?: AudioDevice[];
    pulse_sources?: PulseSource[];
  } | null;
  audioDevicesError?: string;
};

export default function AudioDevicesSection({
  audioDevices,
  audioDevicesError = '',
}: AudioDevicesSectionProps) {
  const devices = audioDevices?.devices || [];
  const pulseSources = audioDevices?.pulse_sources || [];

  return (
    <section className="card">
      <h2>Audio Devices (CLI option 2)</h2>
      <p className="muted">
        Devices: {devices.length} | Pulse sources: {pulseSources.length}
      </p>
      {audioDevicesError && <p className="muted">Audio devices error: {audioDevicesError}</p>}

      <div className="grid two">
        <div>
          <h3>Input/Output Devices</h3>
          {devices.length === 0 ? (
            <p className="muted">No audio devices returned yet.</p>
          ) : (
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Name</th>
                <th>In</th>
                <th>Out</th>
              </tr>
            </thead>
            <tbody>
              {devices.map((dev) => (
                <tr key={`${dev.index}-${dev.name}`}>
                  <td>{dev.index}</td>
                  <td>{dev.name}</td>
                  <td>{dev.max_input_channels}</td>
                  <td>{dev.max_output_channels}</td>
                </tr>
              ))}
            </tbody>
          </table>
          )}
        </div>

        <div>
          <h3>PulseAudio Sources</h3>
          {pulseSources.length === 0 ? (
            <p className="muted">No PulseAudio sources returned yet.</p>
          ) : (
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>State</th>
                <th>Monitor</th>
              </tr>
            </thead>
            <tbody>
              {pulseSources.map((source) => (
                <tr key={`${source.index}-${source.name}`}>
                  <td>{source.name}</td>
                  <td>{source.state || '-'}</td>
                  <td>{source.is_monitor ? 'yes' : 'no'}</td>
                </tr>
              ))}
            </tbody>
          </table>
          )}
        </div>
      </div>
    </section>
  );
}


