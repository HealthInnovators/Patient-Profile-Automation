'use client';

import { useEffect, useRef, useState } from 'react';
import { submitVoiceNote } from '../lib/api';
import type { UploadResponse } from '../lib/types';

interface Props {
  patientId: string;
  onUpload: (response: UploadResponse) => void;
}

export function VoiceNoteRecorder({ patientId, onUpload }: Props) {
  const [isRecording, setIsRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [transcript, setTranscript] = useState('');
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      mediaRecorderRef.current?.stream.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const startRecording = async () => {
    setError(null);
    if (!patientId) {
      setError('Enter a patient ID first');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: 'audio/webm' });
        setAudioBlob(blob);
        setIsRecording(false);
        if (timerRef.current) clearInterval(timerRef.current);
        setElapsed(0);
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setIsRecording(true);
      timerRef.current = setInterval(() => setElapsed((prev) => prev + 1), 1000);
    } catch (err) {
      setError('Microphone permission denied or unavailable.');
    }
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
  };

  const handleSubmit = async () => {
    if (!patientId) {
      setError('Patient ID is required.');
      return;
    }
    if (!audioBlob && !transcript.trim()) {
      setError('Record audio or type a note before submitting.');
      return;
    }
    setIsSubmitting(true);
    setError(null);
    try {
      const response = await submitVoiceNote(Number(patientId), {
        transcript: transcript.trim() || undefined,
        audio: audioBlob || undefined
      });
      setTranscript(response.document.transcript ?? transcript);
      setAudioBlob(null);
      onUpload(response);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="voice-card">
      <h2>Speak Your Current Condition</h2>
      <p>Use the mic to describe what you’re feeling today. We’ll transcribe and populate your chart.</p>
      <div className="voice-controls">
        <button
          type="button"
          className={`mic-button ${isRecording ? 'recording' : ''}`}
          onClick={isRecording ? stopRecording : startRecording}
        >
          <span className="mic-icon" />
          {isRecording ? `Recording… ${elapsed}s` : 'Tap to Record'}
        </button>
        <textarea
          className="transcript-input"
          value={transcript}
          onChange={(event) => setTranscript(event.target.value)}
          placeholder="Or type a quick summary here"
          rows={3}
        />
      </div>
      {audioBlob && <p className="hint">Audio captured – you can resubmit after editing.</p>}
      <button type="button" onClick={handleSubmit} disabled={isSubmitting}>
        {isSubmitting ? 'Processing…' : 'Save Voice Note'}
      </button>
      {error && <p style={{ color: '#f87171' }}>{error}</p>}
    </section>
  );
}
