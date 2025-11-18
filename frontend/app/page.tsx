'use client';

import { useState } from 'react';
import { UploadForm } from '../components/UploadForm';
import { StatusFeed } from '../components/StatusFeed';
import { VerificationPanel } from '../components/VerificationPanel';
import type { UploadResponse } from '../lib/types';

export default function Page() {
  const [upload, setUpload] = useState<UploadResponse | null>(null);

  return (
    <>
      <header>
        <h1>Zero-Typing Patient Onboarding</h1>
        <p>Upload messy PDFs, get structured timelines with AI provenance in minutes.</p>
      </header>
      <UploadForm onUpload={setUpload} />
      <StatusFeed
        documentId={upload?.document.doc_id}
        statusPath={upload?.document.status_stream_url}
      />
      <VerificationPanel patientId={upload?.document.patient_id} />
    </>
  );
}
