'use client';

import { useState, FormEvent } from 'react';
import { uploadDocument } from '../lib/api';
import type { UploadResponse } from '../lib/types';

interface Props {
  onUpload: (response: UploadResponse) => void;
}

export function UploadForm({ onUpload }: Props) {
  const [patientId, setPatientId] = useState('1001');
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) {
      setError('Select a medical document to continue.');
      return;
    }
    setIsUploading(true);
    setError(null);
    try {
      const response = await uploadDocument(Number(patientId), file);
      onUpload(response);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <section>
      <h2>Upload Medical Files</h2>
      <p>Drop any PDF, image, discharge summary, or wearable export. AI handles the rest.</p>
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
        <label>
          Patient ID
          <input value={patientId} onChange={(e) => setPatientId(e.target.value)} />
        </label>
        <label>
          Choose file
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </label>
        <button type="submit" disabled={isUploading}>
          {isUploading ? 'Uploading…' : 'Upload & Auto-Populate'}
        </button>
      </form>
      {error && <p style={{ color: '#f87171' }}>{error}</p>}
    </section>
  );
}
