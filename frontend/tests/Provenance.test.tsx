import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ProvenancePage } from '../src/pages/ProvenancePage';
import { ProvenanceDetailPage } from '../src/pages/ProvenanceDetailPage';
import { OrganizationProvider } from '../src/context/OrganizationContext';
import * as provenanceService from '../src/services/provenance';
import {
  DatasetProvenance,
  DatasetVersion,
  LineageGraphResponse,
  ProcessingSnapshot,
  ProvenanceEvent,
  ProvenanceVerificationResult,
} from '../src/types/provenance';

describe('Dataset Provenance & Lineage Frontend (Milestone 6)', () => {
  const mockProvenance: DatasetProvenance = {
    id: 'prov-100',
    organization_id: 'org-456',
    audit_id: 'audit-999',
    dataset_name: 'test_dataset.csv',
    original_filename: 'test_dataset.csv',
    source_type: 'csv_upload',
    source_description: 'Standard dataset ingestion',
    submitted_by: 'user-123',
    created_at: '2026-11-29T12:00:00Z',
    original_content_sha256: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
    canonical_content_sha256: 'a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0',
    canonical_algorithm: 'canary-canonical-v1',
    current_version_number: 1,
    record_count: 150,
    file_size_bytes: 45000,
    detected_format: 'csv',
    retention_expires_at: '2026-12-06T12:00:00Z',
    status: 'verified',
    metadata_json: {},
    latest_verification: {
      provenance_id: 'prov-100',
      status: 'verified',
      total_events: 4,
      verified_events: 4,
      dataset_hash_valid: true,
      version_hashes_valid: true,
      chain_valid: true,
      earliest_inconsistency: null,
      verified_at: '2026-11-29T12:05:00Z',
      details: { chain_status: 'intact' },
    },
  };

  const mockVersions: DatasetVersion[] = [
    {
      id: 'ver-1',
      provenance_id: 'prov-100',
      version_number: 1,
      parent_version_id: null,
      content_sha256: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
      canonical_content_sha256: 'a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0',
      schema_fingerprint: 'schema-fp-123456789',
      record_count: 150,
      file_size_bytes: 45000,
      transformation_summary: 'Initial dataset upload and schema normalization',
      created_by: 'user-123',
      created_at: '2026-11-29T12:00:00Z',
      processing_metadata: {},
    },
  ];

  const mockEvents: ProvenanceEvent[] = [
    {
      id: 'ev-1',
      organization_id: 'org-456',
      provenance_id: 'prov-100',
      dataset_version_id: null,
      actor_user_id: 'user-123',
      event_type: 'dataset.uploaded',
      event_timestamp: '2026-11-29T12:00:00Z',
      event_sequence: 1,
      previous_event_hash: '0'.repeat(64),
      event_hash: 'hash-ev-1',
      payload_json: { filename: 'test_dataset.csv' },
      created_at: '2026-11-29T12:00:00Z',
    },
    {
      id: 'ev-2',
      organization_id: 'org-456',
      provenance_id: 'prov-100',
      dataset_version_id: null,
      actor_user_id: 'user-123',
      event_type: 'dataset.validated',
      event_timestamp: '2026-11-29T12:00:01Z',
      event_sequence: 2,
      previous_event_hash: 'hash-ev-1',
      event_hash: 'hash-ev-2',
      payload_json: { status: 'valid', record_count: 150 },
      created_at: '2026-11-29T12:00:01Z',
    },
    {
      id: 'ev-3',
      organization_id: 'org-456',
      provenance_id: 'prov-100',
      dataset_version_id: 'ver-1',
      actor_user_id: 'user-123',
      event_type: 'dataset.version_created',
      event_timestamp: '2026-11-29T12:00:02Z',
      event_sequence: 3,
      previous_event_hash: 'hash-ev-2',
      event_hash: 'hash-ev-3',
      payload_json: { version_number: 1 },
      created_at: '2026-11-29T12:00:02Z',
    },
  ];

  const mockLineage: LineageGraphResponse = {
    provenance_id: 'prov-100',
    nodes: [
      {
        id: 'node-1',
        label: 'Origin: csv_upload',
        type: 'origin',
        timestamp: '2026-11-29T12:00:00Z',
        actor: 'user-123',
        status: 'completed',
        details: { source_type: 'csv_upload' },
      },
      {
        id: 'node-2',
        label: 'Dataset Uploaded',
        type: 'ingestion',
        timestamp: '2026-11-29T12:00:00Z',
        actor: 'user-123',
        status: 'completed',
        details: { sequence: 1 },
      },
    ],
    edges: [
      {
        source: 'node-1',
        target: 'node-2',
        relationship: 'followed_by',
      },
    ],
  };

  const mockSnapshots: ProcessingSnapshot[] = [
    {
      id: 'snap-1',
      provenance_id: 'prov-100',
      dataset_version_id: 'ver-1',
      audit_id: 'audit-999',
      benchmark_run_id: null,
      execution_type: 'audit_detection',
      engine_version: '0.2.0',
      app_version: '0.2.0',
      git_commit: 'HEAD',
      dataset_content_hash: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
      detector_configurations: {},
      threshold_snapshot: { speed_min_wpm: 120 },
      summary_metrics: { total_answers: 150, flagged_workers_count: 2 },
      execution_duration_ms: 1250,
      status: 'completed',
      created_at: '2026-11-29T12:02:00Z',
    },
  ];

  beforeEach(() => {
    vi.spyOn(provenanceService, 'listProvenance').mockResolvedValue({
      items: [mockProvenance],
      total: 1,
      page: 1,
      page_size: 20,
    });
    vi.spyOn(provenanceService, 'getProvenance').mockResolvedValue(mockProvenance);
    vi.spyOn(provenanceService, 'getProvenanceVersions').mockResolvedValue(mockVersions);
    vi.spyOn(provenanceService, 'getProvenanceEvents').mockResolvedValue(mockEvents);
    vi.spyOn(provenanceService, 'getProvenanceLineage').mockResolvedValue(mockLineage);
    vi.spyOn(provenanceService, 'getProcessingHistory').mockResolvedValue(mockSnapshots);
    vi.spyOn(provenanceService, 'verifyProvenance').mockResolvedValue({
      provenance_id: 'prov-100',
      status: 'verified',
      total_events: 4,
      verified_events: 4,
      dataset_hash_valid: true,
      version_hashes_valid: true,
      chain_valid: true,
      earliest_inconsistency: null,
      verified_at: '2026-11-29T12:10:00Z',
      details: { chain_status: 'intact' },
    });
  });

  it('renders the Provenance Overview page with stat cards and dataset table', async () => {
    render(
      <MemoryRouter>
        <OrganizationProvider>
          <ProvenancePage />
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Dataset Provenance & Lineage/i)).toBeInTheDocument();
      expect(screen.getAllByText('test_dataset.csv').length).toBeGreaterThan(0);
      expect(screen.getAllByText(/Verified/i).length).toBeGreaterThan(0);
      expect(screen.getByText(/150 rows/i)).toBeInTheDocument();
    });
  });

  it('renders the Provenance Detail page with tabs and hashes', async () => {
    render(
      <MemoryRouter initialEntries={['/provenance/prov-100']}>
        <OrganizationProvider>
          <Routes>
            <Route path="/provenance/:provenanceId" element={<ProvenanceDetailPage />} />
          </Routes>
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('test_dataset.csv').length).toBeGreaterThan(0);
      expect(screen.getByText(/Original File Hash/i)).toBeInTheDocument();
      expect(screen.getByText(/Canonical Logical Hash/i)).toBeInTheDocument();
      expect(screen.getByText(/e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855/i)).toBeInTheDocument();
    });
  });

  it('allows switching between tabs in Provenance Detail page', async () => {
    render(
      <MemoryRouter initialEntries={['/provenance/prov-100']}>
        <OrganizationProvider>
          <Routes>
            <Route path="/provenance/:provenanceId" element={<ProvenanceDetailPage />} />
          </Routes>
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('test_dataset.csv').length).toBeGreaterThan(0);
    });

    // Switch to Lineage tab
    fireEvent.click(screen.getByText(/Lineage Timeline/i));
    await waitFor(() => {
      expect(screen.getByText(/Dataset Lifecycle Timeline/i)).toBeInTheDocument();
    });

    // Switch to Event Trail tab
    fireEvent.click(screen.getByText(/Event Trail/i));
    await waitFor(() => {
      expect(screen.getByText('dataset.uploaded')).toBeInTheDocument();
      expect(screen.getByText('dataset.validated')).toBeInTheDocument();
      expect(screen.getByText('dataset.version_created')).toBeInTheDocument();
    });

    // Switch to Chain Verification tab
    fireEvent.click(screen.getByText(/Chain Verification/i));
    await waitFor(() => {
      expect(screen.getByText(/Hash Chain Integrity Verified/i)).toBeInTheDocument();
    });
  });

  it('triggers verification when Verify Hash Chain is clicked', async () => {
    render(
      <MemoryRouter initialEntries={['/provenance/prov-100']}>
        <OrganizationProvider>
          <Routes>
            <Route path="/provenance/:provenanceId" element={<ProvenanceDetailPage />} />
          </Routes>
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('test_dataset.csv').length).toBeGreaterThan(0);
    });

    const verifyBtn = screen.getByText('Verify Hash Chain');
    fireEvent.click(verifyBtn);

    await waitFor(() => {
      expect(provenanceService.verifyProvenance).toHaveBeenCalledWith('prov-100');
    });
  });
});
