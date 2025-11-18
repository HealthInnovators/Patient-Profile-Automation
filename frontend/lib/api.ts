import { API_BASE } from './config';
import type { ProfileSummary, UploadResponse } from './types';

export async function uploadDocument(patientId: number, file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('patient_id', String(patientId));
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/api/documents/upload?patient_id=${patientId}`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    throw new Error(`Upload failed: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchProfile(patientId: number): Promise<ProfileSummary> {
  const res = await fetch(`${API_BASE}/api/patients/${patientId}/profile`);
  if (!res.ok) {
    throw new Error('Unable to fetch profile');
  }
  return res.json();
}

interface VoiceNotePayload {
  transcript?: string;
  audio?: Blob;
}

export async function submitVoiceNote(
  patientId: number,
  payload: VoiceNotePayload
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('patient_id', String(patientId));
  if (payload.transcript) {
    formData.append('transcript', payload.transcript);
  }
  if (payload.audio) {
    const file = new File([payload.audio], 'voice-note.webm', { type: 'audio/webm' });
    formData.append('audio', file);
  }
  const res = await fetch(`${API_BASE}/api/documents/voice-note`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || 'Voice note failed');
  }
  return res.json();
}
