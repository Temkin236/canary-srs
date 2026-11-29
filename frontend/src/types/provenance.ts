export interface DatasetVersion {
  id: string;
  provenance_id: string;
  version_number: number;
  parent_version_id?: string | null;
  content_sha256: string;
  canonical_content_sha256?: string | null;
  schema_fingerprint: string;
  record_count: number;
  file_size_bytes: number;
  transformation_summary?: string | null;
  created_by?: string | null;
  created_at: string;
  processing_metadata: Record<string, any>;
}

export interface ProvenanceEvent {
  id: string;
  organization_id?: string | null;
  provenance_id: string;
  dataset_version_id?: string | null;
  actor_user_id?: string | null;
  event_type: string;
  event_timestamp: string;
  event_sequence: number;
  previous_event_hash: string;
  event_hash: string;
  payload_json: Record<string, any>;
  created_at: string;
}

export interface ProcessingSnapshot {
  id: string;
  provenance_id?: string | null;
  dataset_version_id?: string | null;
  audit_id?: string | null;
  benchmark_run_id?: string | null;
  execution_type: string;
  engine_version: string;
  app_version: string;
  git_commit?: string | null;
  dataset_content_hash: string;
  detector_configurations: Record<string, any>;
  threshold_snapshot: Record<string, any>;
  summary_metrics: Record<string, any>;
  execution_duration_ms: number;
  status: string;
  created_at: string;
}

export interface ProvenanceVerificationResult {
  provenance_id: string;
  status: 'verified' | 'partially_verified' | 'legacy_unverified' | 'integrity_warning' | 'integrity_failed' | 'verification_failed';
  total_events: number;
  verified_events: number;
  dataset_hash_valid: boolean;
  version_hashes_valid: boolean;
  chain_valid: boolean;
  earliest_inconsistency?: string | null;
  verified_at: string;
  details: Record<string, any>;
}

export interface DatasetProvenance {
  id: string;
  organization_id?: string | null;
  audit_id?: string | null;
  dataset_name: string;
  original_filename: string;
  source_type: string;
  source_description?: string | null;
  submitted_by?: string | null;
  created_at: string;
  original_content_sha256: string;
  canonical_content_sha256?: string | null;
  canonical_algorithm: string;
  current_version_number: number;
  record_count: number;
  file_size_bytes: number;
  detected_format: string;
  retention_expires_at?: string | null;
  status: 'verified' | 'partial' | 'legacy_unverified' | 'integrity_warning' | 'integrity_failed';
  metadata_json: Record<string, any>;
  latest_verification?: ProvenanceVerificationResult | null;
}

export interface ProvenanceListResponse {
  items: DatasetProvenance[];
  total: number;
  page: number;
  page_size: number;
}

export interface LineageNode {
  id: string;
  label: string;
  type: 'origin' | 'ingestion' | 'validation' | 'version' | 'detection' | 'review' | 'export' | 'event';
  timestamp: string;
  actor?: string | null;
  status: string;
  details: Record<string, any>;
}

export interface LineageEdge {
  source: string;
  target: string;
  relationship: string;
}

export interface LineageGraphResponse {
  provenance_id: string;
  nodes: LineageNode[];
  edges: LineageEdge[];
}
