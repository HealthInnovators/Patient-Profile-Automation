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
