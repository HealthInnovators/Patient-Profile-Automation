'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '../lib/config';
import type { StatusEvent } from '../lib/types';

interface Props {
  documentId?: number;
  statusPath?: string;
}

export function StatusFeed({ documentId, statusPath }: Props) {
  const [events, setEvents] = useState<StatusEvent[]>([]);

  useEffect(() => {
    if (!documentId || !statusPath) {
      return;
    }
    const eventSource = new EventSource(`${API_BASE}${statusPath}`);
    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as StatusEvent;
        setEvents((prev) => {
          const next = prev.filter((item) => item.agent_status.name !== data.agent_status.name);
          return [...next, data];
        });
      } catch (err) {
        console.error('Failed to parse status event', err);
      }
    };
    eventSource.onerror = () => {
      eventSource.close();
    };
    return () => {
      eventSource.close();
    };
  }, [documentId, statusPath]);

  if (!documentId) {
    return null;
  }

  return (
    <section className="status-feed">
      <h2>Agent Status</h2>
      {events.length === 0 && <p>Waiting for the pipeline to pick up this document…</p>}
      <ul>
        {events.map((event) => (
          <li key={event.agent_status.name}>
            <strong>{event.agent_status.name}</strong>: {event.agent_status.status}
            {event.agent_status.error_message && (
              <span style={{ color: '#f87171' }}> – {event.agent_status.error_message}</span>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
