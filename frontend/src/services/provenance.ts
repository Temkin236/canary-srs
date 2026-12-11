import { apiFetch } from './api';
import {
  DatasetProvenance,
  DatasetVersion,
  LineageGraphResponse,
  ProcessingSnapshot,
  ProvenanceEvent,
  ProvenanceListResponse,
  ProvenanceVerificationResult,
} from '../types/provenance';

export async function listProvenance(params?: {
  page?: number;
  pageSize?: number;
  search?: string;
  status?: string;
}): Promise<ProvenanceListResponse> {
  const query = new URLSearchParams();
  if (params?.page) query.append('page', params.page.toString());
  if (params?.pageSize) query.append('page_size', params.pageSize.toString());
  if (params?.search) query.append('search', params.search);
  if (params?.status && params.status !== 'all') query.append('status', params.status);

  const qs = query.toString();
  const res = await apiFetch(`/provenance${qs ? `?${qs}` : ''}`);
  if (!res.ok) {
    throw new Error('Failed to fetch dataset provenance list');
  }
  return res.json();
}

export async function getProvenance(provenanceId: string): Promise<DatasetProvenance> {
  const res = await apiFetch(`/provenance/${provenanceId}`);
  if (!res.ok) {
    throw new Error('Dataset provenance not found or access denied');
  }
  return res.json();
}

export async function getProvenanceVersions(provenanceId: string): Promise<DatasetVersion[]> {
  const res = await apiFetch(`/provenance/${provenanceId}/versions`);
  if (!res.ok) {
    throw new Error('Failed to fetch dataset versions');
  }
  return res.json();
}

export async function getProvenanceVersion(
  provenanceId: string,
  versionId: string
): Promise<DatasetVersion> {
  const res = await apiFetch(`/provenance/${provenanceId}/versions/${versionId}`);
  if (!res.ok) {
    throw new Error('Dataset version not found');
  }
  return res.json();
}

export async function getProvenanceEvents(provenanceId: string): Promise<ProvenanceEvent[]> {
  const res = await apiFetch(`/provenance/${provenanceId}/events`);
  if (!res.ok) {
    throw new Error('Failed to fetch provenance event trail');
  }
  return res.json();
}

export async function getProvenanceLineage(provenanceId: string): Promise<LineageGraphResponse> {
  const res = await apiFetch(`/provenance/${provenanceId}/lineage`);
  if (!res.ok) {
    throw new Error('Failed to fetch dataset lineage');
  }
  return res.json();
}

export async function verifyProvenance(provenanceId: string): Promise<ProvenanceVerificationResult> {
  const res = await apiFetch(`/provenance/${provenanceId}/verify`, {
    method: 'POST',
  });
  if (!res.ok) {
    throw new Error('Failed to verify dataset provenance');
  }
  return res.json();
}

export async function getProcessingHistory(provenanceId: string): Promise<ProcessingSnapshot[]> {
  const res = await apiFetch(`/provenance/${provenanceId}/processing-history`);
  if (!res.ok) {
    throw new Error('Failed to fetch processing snapshots');
  }
  return res.json();
}

export async function exportProvenance(
  provenanceId: string,
  format: 'json' | 'csv'
): Promise<Blob> {
  const res = await apiFetch(`/provenance/${provenanceId}/export?format=${format}`);
  if (!res.ok) {
    throw new Error(`Failed to export provenance as ${format.toUpperCase()}`);
  }
  return res.blob();
}

export async function getProvenanceReport(provenanceId: string): Promise<string> {
  const res = await apiFetch(`/provenance/${provenanceId}/report`);
  if (!res.ok) {
    throw new Error('Failed to fetch provenance markdown report');
  }
  return res.text();
}
