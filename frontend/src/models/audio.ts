/**
 * Audio domain API.
 * Covers: input/output device enumeration and PulseAudio source listing.
 */
import { request } from './http';

export function getAudioDevices(baseUrl: string): Promise<any> {
  return request('/api/v1/system/audio-devices', {}, baseUrl);
}


