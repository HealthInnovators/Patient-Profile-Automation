export interface UploadedDocument {
  doc_id: number;
  patient_id: number;
  document_type: string;
  media_type: string;
  status: string;
  original_filename: string;
  stored_path?: string;
  size_bytes: number;
  mime_type: string;
  sha256?: string;
  transcript?: string;
  status_stream_url?: string;
}

export interface AgentStatus {
  name: string;
  started_at: string;
  finished_at?: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  error_message?: string;
}

export interface StatusEvent {
  document_id: number;
  agent_status: AgentStatus;
}

export interface UploadResponse {
  message: string;
  document: UploadedDocument;
}

export interface ExtractionField {
  label: string;
  value?: string;
  normalized_value?: string;
  confidence: {
    value: number;
    source_document_id?: number;
  };
  needs_review: boolean;
}

export interface ProfileSummary {
  patient_id: number;
  pending_verification: ExtractionField[];
}
