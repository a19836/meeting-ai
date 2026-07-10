import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import AudioDevicesSection from '../../src/views/AudioDevicesSection';

const SAMPLE_DEVICES = [
  { index: 0, name: 'Microphone (USB)', max_input_channels: 2, max_output_channels: 0 },
  { index: 1, name: 'Speakers (Built-in)', max_input_channels: 0, max_output_channels: 2 },
];

const SAMPLE_PULSE = [
  { index: 0, name: 'alsa_input.pci-0000', state: 'IDLE', is_monitor: false },
  { index: 1, name: 'alsa_output.monitor', state: 'RUNNING', is_monitor: true },
];

describe('AudioDevicesSection', () => {
  it('renders the section heading', () => {
    render(<AudioDevicesSection audioDevices={null} />);
    expect(screen.getByText(/Audio Devices/)).toBeInTheDocument();
  });

  it('shows empty-state messages when no devices are available', () => {
    render(<AudioDevicesSection audioDevices={{ devices: [], pulse_sources: [] }} />);
    expect(screen.getByText(/No audio devices returned yet/)).toBeInTheDocument();
    expect(screen.getByText(/No PulseAudio sources returned yet/)).toBeInTheDocument();
  });

  it('shows empty-state messages when audioDevices is null', () => {
    render(<AudioDevicesSection audioDevices={null} />);
    expect(screen.getByText(/No audio devices returned yet/)).toBeInTheDocument();
    expect(screen.getByText(/No PulseAudio sources returned yet/)).toBeInTheDocument();
  });

  it('renders device names in the table', () => {
    render(<AudioDevicesSection audioDevices={{ devices: SAMPLE_DEVICES, pulse_sources: [] }} />);
    expect(screen.getByText('Microphone (USB)')).toBeInTheDocument();
    expect(screen.getByText('Speakers (Built-in)')).toBeInTheDocument();
  });

  it('renders PulseAudio source names', () => {
    render(<AudioDevicesSection audioDevices={{ devices: [], pulse_sources: SAMPLE_PULSE }} />);
    expect(screen.getByText('alsa_input.pci-0000')).toBeInTheDocument();
    expect(screen.getByText('alsa_output.monitor')).toBeInTheDocument();
  });

  it('shows "yes" for monitor sources and "no" for non-monitors', () => {
    render(<AudioDevicesSection audioDevices={{ devices: [], pulse_sources: SAMPLE_PULSE }} />);
    const cells = screen.getAllByText('yes');
    expect(cells).toHaveLength(1);
    const noCells = screen.getAllByText('no');
    expect(noCells).toHaveLength(1);
  });

  it('shows correct device + pulse counts in the summary', () => {
    render(
      <AudioDevicesSection audioDevices={{ devices: SAMPLE_DEVICES, pulse_sources: SAMPLE_PULSE }} />
    );
    expect(screen.getByText(/Devices: 2/)).toBeInTheDocument();
    expect(screen.getByText(/Pulse sources: 2/)).toBeInTheDocument();
  });

  it('displays an error message when audioDevicesError is provided', () => {
    render(
      <AudioDevicesSection
        audioDevices={null}
        audioDevicesError="Failed to reach backend"
      />
    );
    expect(screen.getByText(/Failed to reach backend/)).toBeInTheDocument();
  });

  it('does not show an error message when no error is provided', () => {
    render(<AudioDevicesSection audioDevices={null} />);
    expect(screen.queryByText(/Audio devices error/)).not.toBeInTheDocument();
  });
});

