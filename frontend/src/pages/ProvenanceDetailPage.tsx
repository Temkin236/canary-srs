import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  ShieldCheck,
  ShieldAlert,
  GitBranch,
  History,
  FileText,
  Download,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  Lock,
  Layers,
  Cpu,
  Copy,
  Check,
} from 'lucide-react';
import {
  exportProvenance,
  getProcessingHistory,
  getProvenance,
  getProvenanceEvents,
  getProvenanceLineage,
  getProvenanceReport,
  getProvenanceVersions,
  verifyProvenance,
} from '../services/provenance';
import {
  DatasetProvenance,
  DatasetVersion,
  LineageGraphResponse,
  ProcessingSnapshot,
  ProvenanceEvent,
  ProvenanceVerificationResult,
} from '../types/provenance';

type Tab = 'overview' | 'lineage' | 'versions' | 'events' | 'verification' | 'snapshots';

export const ProvenanceDetailPage: React.FC = () => {
  const { provenanceId } = useParams<{ provenanceId: string }>();

  const [activeTab, setActiveTab] = useState<Tab>('overview');
  const [provenance, setProvenance] = useState<DatasetProvenance | null>(null);
  const [versions, setVersions] = useState<DatasetVersion[]>([]);
  const [events, setEvents] = useState<ProvenanceEvent[]>([]);
  const [lineage, setLineage] = useState<LineageGraphResponse | null>(null);
  const [snapshots, setSnapshots] = useState<ProcessingSnapshot[]>([]);
  const [verification, setVerification] = useState<ProvenanceVerificationResult | null>(null);

  const [loading, setLoading] = useState<boolean>(true);
  const [verifying, setVerifying] = useState<boolean>(false);
  const [exporting, setExporting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);

  const loadData = async () => {
    if (!provenanceId) return;
    setLoading(true);
    setError(null);
    try {
      const [provData, versData, evData, linData, snapData] = await Promise.all([
        getProvenance(provenanceId),
        getProvenanceVersions(provenanceId),
        getProvenanceEvents(provenanceId),
        getProvenanceLineage(provenanceId),
        getProcessingHistory(provenanceId),
      ]);
      setProvenance(provData);
      setVersions(versData);
      setEvents(evData);
      setLineage(linData);
      setSnapshots(snapData);
      if (provData.latest_verification) {
        setVerification(provData.latest_verification as ProvenanceVerificationResult);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load provenance record');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [provenanceId]);

  const handleVerify = async () => {
    if (!provenanceId) return;
    setVerifying(true);
    try {
      const res = await verifyProvenance(provenanceId);
      setVerification(res);
      if (provenance) {
        setProvenance({
          ...provenance,
          status: res.status as any,
          latest_verification: res,
        });
      }
    } catch (err: any) {
      setError(err.message || 'Failed to execute verification');
    } finally {
      setVerifying(false);
    }
  };

  const handleExport = async (format: 'json' | 'csv') => {
    if (!provenanceId) return;
    setExporting(format);
    try {
      const blob = await exportProvenance(provenanceId, format);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `provenance_${provenanceId.slice(0, 8)}.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err.message || `Export failed`);
    } finally {
      setExporting(null);
    }
  };

  const handleDownloadReport = async () => {
    if (!provenanceId) return;
    setExporting('md');
    try {
      const reportMd = await getProvenanceReport(provenanceId);
      const blob = new Blob([reportMd], { type: 'text/markdown;charset=utf-8' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `provenance_report_${provenanceId.slice(0, 8)}.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err.message || 'Failed to download report');
    } finally {
      setExporting(null);
    }
  };

  const handleCopy = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    setCopiedHash(label);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  if (loading) {
    return (
      <div className="p-16 text-center text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin mx-auto text-primary-400 mb-3" />
        <p className="text-sm">Loading dataset provenance and audit trail...</p>
      </div>
    );
  }

  if (error || !provenance) {
    return (
      <div className="space-y-4">
        <Link
          to="/provenance"
          className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Provenance List
        </Link>
        <div className="p-6 bg-red-950/40 border border-red-900/60 rounded-lg text-sm text-red-300 flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
          <div>{error || 'Provenance record not found or access denied.'}</div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Navigation */}
      <div className="flex items-center justify-between">
        <Link
          to="/provenance"
          className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200 transition"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Datasets
        </Link>

        {/* Action Buttons */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleVerify}
            disabled={verifying}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-emerald-300 bg-emerald-950/60 border border-emerald-800/80 rounded-md hover:bg-emerald-900/60 transition"
          >
            <ShieldCheck className={`w-3.5 h-3.5 ${verifying ? 'animate-spin' : ''}`} />
            {verifying ? 'Verifying...' : 'Verify Hash Chain'}
          </button>

          <button
            onClick={() => handleExport('json')}
            disabled={exporting !== null}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-md hover:bg-slate-700 transition"
          >
            <Download className="w-3.5 h-3.5" />
            JSON
          </button>

          <button
            onClick={() => handleExport('csv')}
            disabled={exporting !== null}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-md hover:bg-slate-700 transition"
          >
            <Download className="w-3.5 h-3.5" />
            CSV
          </button>

          <button
            onClick={handleDownloadReport}
            disabled={exporting !== null}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-primary-300 bg-primary-950/60 border border-primary-800/80 rounded-md hover:bg-primary-900/60 transition"
          >
            <FileText className="w-3.5 h-3.5" />
            Report (.md)
          </button>
        </div>
      </div>

      {/* Title & Metadata Banner */}
      <div className="p-5 bg-slate-900/80 border border-slate-800 rounded-lg">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl font-bold text-slate-100">{provenance.dataset_name}</h1>
              {provenance.status === 'verified' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-950/70 text-emerald-400 border border-emerald-800">
                  <CheckCircle className="w-3.5 h-3.5" />
                  Verified Integrity
                </span>
              )}
              {provenance.status === 'integrity_failed' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-950/70 text-red-400 border border-red-800">
                  <ShieldAlert className="w-3.5 h-3.5" />
                  Integrity Failed
                </span>
              )}
              {provenance.status === 'legacy_unverified' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-950/70 text-amber-400 border border-amber-800">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  Legacy Unverified
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Source: <span className="text-slate-300 font-medium">{provenance.source_type}</span> &bull; File:{' '}
              <span className="text-slate-300 font-medium">{provenance.original_filename}</span> &bull; Ingested:{' '}
              <span className="text-slate-300">{new Date(provenance.created_at).toUTCString()}</span>
            </p>
          </div>

          <div className="flex items-center gap-4 text-xs font-mono text-slate-300 bg-slate-800/80 px-3.5 py-2 rounded-md border border-slate-700/80">
            <div>
              <span className="text-slate-500 block text-[10px] uppercase">Records</span>
              <span className="font-bold">{provenance.record_count.toLocaleString()}</span>
            </div>
            <div className="border-l border-slate-700 pl-4">
              <span className="text-slate-500 block text-[10px] uppercase">Size</span>
              <span className="font-bold">{(provenance.file_size_bytes / 1024).toFixed(1)} KB</span>
            </div>
            <div className="border-l border-slate-700 pl-4">
              <span className="text-slate-500 block text-[10px] uppercase">Versions</span>
              <span className="font-bold">{provenance.current_version_number}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-slate-800 space-x-1">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'overview'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          Overview & Hashes
        </button>

        <button
          onClick={() => setActiveTab('lineage')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'lineage'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitBranch className="w-3.5 h-3.5" />
          Lineage Timeline ({lineage?.nodes.length || 0})
        </button>

        <button
          onClick={() => setActiveTab('versions')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'versions'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          Dataset Versions ({versions.length})
        </button>

        <button
          onClick={() => setActiveTab('events')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'events'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <History className="w-3.5 h-3.5" />
          Event Trail ({events.length})
        </button>

        <button
          onClick={() => setActiveTab('verification')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'verification'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck className="w-3.5 h-3.5" />
          Chain Verification
        </button>

        <button
          onClick={() => setActiveTab('snapshots')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition flex items-center gap-1.5 ${
            activeTab === 'snapshots'
              ? 'border-primary-500 text-primary-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          Execution Snapshots ({snapshots.length})
        </button>
      </div>

      {/* Tab 1: Overview & Hashes */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg space-y-3">
              <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <Lock className="w-4 h-4 text-primary-400" />
                Original File Hash (Bitwise SHA-256)
              </h3>
              <p className="text-xs text-slate-400">
                Exact bitwise representation of the uploaded file bytes. Used to verify byte-for-byte authenticity.
              </p>
              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800 rounded font-mono text-xs text-slate-200">
                <span className="break-all">{provenance.original_content_sha256}</span>
                <button
                  onClick={() => handleCopy(provenance.original_content_sha256, 'orig')}
                  className="ml-2 text-slate-400 hover:text-slate-200 shrink-0"
                >
                  {copiedHash === 'orig' ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg space-y-3">
              <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <Lock className="w-4 h-4 text-amber-400" />
                Canonical Logical Hash ({provenance.canonical_algorithm})
              </h3>
              <p className="text-xs text-slate-400">
                Deterministic hash of normalized JSON rows. Eliminates line-ending (CRLF/LF) and header-ordering discrepancies.
              </p>
              <div className="flex items-center justify-between p-2.5 bg-slate-950 border border-slate-800 rounded font-mono text-xs text-slate-200">
                <span className="break-all">{provenance.canonical_content_sha256 || 'N/A'}</span>
                {provenance.canonical_content_sha256 && (
                  <button
                    onClick={() => handleCopy(provenance.canonical_content_sha256!, 'canon')}
                    className="ml-2 text-slate-400 hover:text-slate-200 shrink-0"
                  >
                    {copiedHash === 'canon' ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                  </button>
                )}
              </div>
            </div>
          </div>

          <div className="p-5 bg-slate-900/70 border border-slate-800 rounded-lg space-y-4">
            <h3 className="text-sm font-semibold text-slate-200">Provenance Invariants & Properties</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-300">
              <div>
                <span className="text-slate-500 block">Source Description</span>
                <span>{provenance.source_description || 'Standard CSV/JSONL Ingestion'}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Submitted By</span>
                <span>{provenance.submitted_by || 'Anonymous / Local Ingestion'}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Retention Expiry</span>
                <span>
                  {provenance.retention_expires_at
                    ? new Date(provenance.retention_expires_at).toLocaleDateString()
                    : 'Default 7-Day Ephemeral Retention'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Lineage Timeline */}
      {activeTab === 'lineage' && (
        <div className="p-5 bg-slate-900/70 border border-slate-800 rounded-lg space-y-4">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-primary-400" />
            Dataset Lifecycle Timeline & Dependency Flow
          </h3>
          <p className="text-xs text-slate-400">
            Chronological DAG showing every transformation, version creation, and evaluation stage.
          </p>

          <div className="relative border-l-2 border-slate-800 ml-4 pl-6 space-y-6 pt-2">
            {lineage?.nodes.map((node) => (
              <div key={node.id} className="relative group">
                <div className="absolute -left-[31px] top-1.5 w-3.5 h-3.5 rounded-full border-2 border-slate-900 bg-primary-500 ring-4 ring-slate-900" />
                <div className="p-3.5 bg-slate-800/60 border border-slate-700/80 rounded-lg space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-slate-200">{node.label}</span>
                    <span className="text-[10px] font-mono text-slate-400">
                      {new Date(node.timestamp).toLocaleString()}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-2">
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-slate-900 text-slate-300">
                      {node.type}
                    </span>
                    {node.actor && <span>Actor: {node.actor}</span>}
                  </div>
                  {Object.keys(node.details).length > 0 && (
                    <div className="text-[10px] font-mono bg-slate-950 p-2 rounded text-slate-300 border border-slate-800/80">
                      {JSON.stringify(node.details, null, 2)}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: Dataset Versions */}
      {activeTab === 'versions' && (
        <div className="bg-slate-900/70 border border-slate-800 rounded-lg overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-800/60 text-slate-400 uppercase text-[10px] border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Version</th>
                <th className="py-3 px-4">Content SHA-256</th>
                <th className="py-3 px-4">Schema Fingerprint</th>
                <th className="py-3 px-4">Records</th>
                <th className="py-3 px-4">Transformation Summary</th>
                <th className="py-3 px-4">Created At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {versions.map((v) => (
                <tr key={v.id} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-bold text-primary-400">v{v.version_number}</td>
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-300">
                    {v.content_sha256.slice(0, 16)}...
                  </td>
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                    {v.schema_fingerprint.slice(0, 12)}...
                  </td>
                  <td className="py-3 px-4 font-mono">{v.record_count.toLocaleString()}</td>
                  <td className="py-3 px-4 text-slate-300">{v.transformation_summary || 'Initial normalization'}</td>
                  <td className="py-3 px-4 text-slate-400 text-[11px]">
                    {new Date(v.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 4: Event Trail */}
      {activeTab === 'events' && (
        <div className="bg-slate-900/70 border border-slate-800 rounded-lg overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-800/60 text-slate-400 uppercase text-[10px] border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Seq</th>
                <th className="py-3 px-4">Event Type</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Event Hash</th>
                <th className="py-3 px-4">Previous Hash</th>
                <th className="py-3 px-4">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {events.map((ev) => (
                <tr key={ev.id} className="hover:bg-slate-800/30 font-mono text-[11px]">
                  <td className="py-3 px-4 text-slate-400 font-bold">#{ev.event_sequence}</td>
                  <td className="py-3 px-4 text-slate-200 font-sans font-medium">{ev.event_type}</td>
                  <td className="py-3 px-4 text-slate-400">{ev.actor_user_id || 'system'}</td>
                  <td className="py-3 px-4 text-emerald-400" title={ev.event_hash}>
                    {ev.event_hash.slice(0, 12)}...
                  </td>
                  <td className="py-3 px-4 text-slate-500" title={ev.previous_event_hash}>
                    {ev.previous_event_hash.slice(0, 12)}...
                  </td>
                  <td className="py-3 px-4 text-slate-400 font-sans">
                    {new Date(ev.event_timestamp).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 5: Integrity Verification */}
      {activeTab === 'verification' && (
        <div className="p-5 bg-slate-900/70 border border-slate-800 rounded-lg space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                Cryptographic Chain Verification Report
              </h3>
              <p className="text-xs text-slate-400">
                Walks sequence 1 through N, validating event hashes and SHA-256 chain continuity.
              </p>
            </div>
            <button
              onClick={handleVerify}
              disabled={verifying}
              className="px-3 py-1.5 text-xs font-medium text-emerald-300 bg-emerald-950 border border-emerald-800 rounded-md hover:bg-emerald-900 transition flex items-center gap-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${verifying ? 'animate-spin' : ''}`} />
              Re-Verify Now
            </button>
          </div>

          {verification ? (
            <div className="space-y-4">
              <div
                className={`p-4 rounded-lg border text-xs flex items-center gap-3 ${
                  verification.chain_valid
                    ? 'bg-emerald-950/40 border-emerald-900 text-emerald-300'
                    : 'bg-red-950/40 border-red-900 text-red-300'
                }`}
              >
                {verification.chain_valid ? (
                  <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
                ) : (
                  <ShieldAlert className="w-5 h-5 text-red-400 shrink-0" />
                )}
                <div>
                  <div className="font-semibold text-sm">
                    {verification.chain_valid ? 'Hash Chain Integrity Verified' : 'Integrity Verification Failed'}
                  </div>
                  <div>
                    {verification.chain_valid
                      ? `All ${verification.verified_events} events sequentially verified. Zero tampering detected.`
                      : verification.earliest_inconsistency || 'Corrupted hash chain detected.'}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                <div className="p-3 bg-slate-950 border border-slate-800 rounded">
                  <span className="text-slate-500 block">Verified Events</span>
                  <span className="font-bold text-slate-200">
                    {verification.verified_events} / {verification.total_events}
                  </span>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded">
                  <span className="text-slate-500 block">Dataset Hash Status</span>
                  <span className="font-bold text-emerald-400">
                    {verification.dataset_hash_valid ? 'Valid (SHA-256)' : 'Invalid'}
                  </span>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded">
                  <span className="text-slate-500 block">Verified Timestamp</span>
                  <span className="font-mono text-slate-300">
                    {new Date(verification.verified_at).toLocaleTimeString()}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <div className="p-8 text-center text-slate-500 text-xs">
              Click &quot;Re-Verify Now&quot; to execute real-time cryptographic verification.
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Execution Snapshots */}
      {activeTab === 'snapshots' && (
        <div className="space-y-4">
          {snapshots.length === 0 ? (
            <div className="p-8 text-center text-slate-500 bg-slate-900/40 border border-slate-800 rounded-lg text-xs">
              No detection or benchmark execution snapshots recorded yet.
            </div>
          ) : (
            snapshots.map((s) => (
              <div key={s.id} className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-xs text-slate-200 flex items-center gap-1.5">
                    <Cpu className="w-3.5 h-3.5 text-primary-400" />
                    {s.execution_type.toUpperCase()} (Engine v{s.engine_version})
                  </span>
                  <span className="text-[10px] font-mono text-slate-400">
                    Duration: {s.execution_duration_ms}ms &bull; {new Date(s.created_at).toLocaleString()}
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] font-mono bg-slate-950 p-2.5 rounded border border-slate-800/80">
                  <div>
                    <span className="text-slate-500 block">Threshold Snapshot</span>
                    <pre className="text-slate-300 overflow-x-auto">
                      {JSON.stringify(s.threshold_snapshot, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Summary Metrics</span>
                    <pre className="text-slate-300 overflow-x-auto">
                      {JSON.stringify(s.summary_metrics, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};
