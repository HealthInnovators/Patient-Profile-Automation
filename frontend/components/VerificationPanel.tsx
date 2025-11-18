'use client';

import { useState } from 'react';
import { fetchProfile } from '../lib/api';
import type { ExtractionField, ProfileSummary } from '../lib/types';

interface Props {
  patientId?: number;
}

export function VerificationPanel({ patientId }: Props) {
  const [profile, setProfile] = useState<ProfileSummary | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRefresh = async () => {
    if (!patientId) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await fetchProfile(patientId);
      setProfile(data);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setIsLoading(false);
    }
  };

  const pending = profile?.pending_verification ?? [];

  return (
    <section>
      <h2>Verification Queue</h2>
      <p>Low-confidence fields appear here for quick patient confirmation.</p>
      <button onClick={handleRefresh} disabled={!patientId || isLoading}>
        {isLoading ? 'Loading…' : 'Sync Latest Extraction'}
      </button>
      {error && <p style={{ color: '#f87171' }}>{error}</p>}
      {pending.length === 0 && <p>No outstanding verification items.</p>}
      {pending.map((field: ExtractionField) => (
        <div key={`${field.label}-${field.value}`} className={`field-card ${field.needs_review ? 'low-confidence' : ''}`}>
          <div style={{ display: 'flex', justify-content: 'space-between' }}>
            <strong>{field.label}</strong>
            <span className="confidence">Confidence: {(field.confidence.value * 100).toFixed(0)}%</span>
          </div>
          <p>{field.value ?? 'Unknown value'}</p>
          {field.confidence.source_document_id && (
            <small>Source document #{field.confidence.source_document_id}</small>
          )}
        </div>
      ))}
    </section>
  );
}
