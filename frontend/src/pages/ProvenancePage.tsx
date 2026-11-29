import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck,
  ShieldAlert,
  FileText,
  Search,
  Filter,
  RefreshCw,
  GitBranch,
  History,
  CheckCircle,
  AlertTriangle,
  ArrowRight,
  Database,
  Lock,
} from 'lucide-react';
import { useOrganization } from '../context/OrganizationContext';
import { listProvenance } from '../services/provenance';
import { DatasetProvenance } from '../types/provenance';

export const ProvenancePage: React.FC = () => {
  const { activeOrg } = useOrganization();
  const [datasets, setDatasets] = useState<DatasetProvenance[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const fetchDatasets = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listProvenance({
        page,
        pageSize: 20,
        search: search.trim() || undefined,
        status: statusFilter,
      });
      setDatasets(data.items);
      setTotal(data.total);
    } catch (err: any) {
      setError(err.message || 'Failed to load dataset provenance records');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, [activeOrg?.id, page, statusFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchDatasets();
  };

  // Metrics
  const verifiedCount = datasets.filter((d) => d.status === 'verified').length;
  const integrityRate = datasets.length > 0 ? Math.round((verifiedCount / datasets.length) * 100) : 100;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-100 flex items-center gap-2">
            <GitBranch className="w-6 h-6 text-primary-400" />
            Dataset Provenance & Lineage
          </h1>
          <p className="text-sm text-slate-400">
            {activeOrg
              ? `Traceable dataset lineage and tamper-evident audit history for ${activeOrg.name}`
              : 'Traceable dataset lineage and tamper-evident audit history'}
          </p>
        </div>

        <button
          onClick={() => fetchDatasets()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 bg-slate-800 border border-slate-700 rounded-md hover:bg-slate-700 transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Philosophical Invariant Notice */}
      <div className="p-3.5 bg-primary-950/40 border border-primary-900/60 rounded-lg text-xs text-primary-300 flex items-start gap-2.5">
        <Lock className="w-4 h-4 text-primary-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-primary-200">Evidence, Not Verdict:</span> Cryptographic content
          hashes prove exact bitwise or canonical reproduction of submitted data. Hashes do not establish authorship,
          truthfulness, or guilt. Every operation in the dataset lifecycle is preserved in an append-only,
          tamper-evident audit chain.
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Tracked Datasets</span>
            <Database className="w-4 h-4 text-primary-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-100">{total}</p>
          <p className="text-[11px] text-slate-500 mt-0.5">Ingested with SHA-256 verification</p>
        </div>

        <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Chain Integrity</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-emerald-400">{integrityRate}%</p>
          <p className="text-[11px] text-slate-500 mt-0.5">Verified tamper-evident chains</p>
        </div>

        <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Active Versions</span>
            <GitBranch className="w-4 h-4 text-amber-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-100">
            {datasets.reduce((acc, d) => acc + (d.current_version_number || 1), 0)}
          </p>
          <p className="text-[11px] text-slate-500 mt-0.5">Immutable version snapshots</p>
        </div>

        <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Hash Algorithm</span>
            <History className="w-4 h-4 text-purple-400" />
          </div>
          <p className="mt-2 text-lg font-bold text-slate-100">SHA-256</p>
          <p className="text-[11px] text-slate-500 mt-0.5">canary-canonical-v1 format</p>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 bg-slate-900/70 border border-slate-800 rounded-lg flex flex-col md:flex-row gap-3 items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="flex-1 w-full flex items-center gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search by dataset name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 rounded-md pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-primary-500"
            />
          </div>
          <button
            type="submit"
            className="px-3 py-1.5 text-xs font-medium text-white bg-primary-600 hover:bg-primary-500 rounded-md transition"
          >
            Search
          </button>
        </form>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="bg-slate-800 border border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-primary-500"
          >
            <option value="all">All Statuses</option>
            <option value="verified">Verified</option>
            <option value="integrity_warning">Integrity Warning</option>
            <option value="integrity_failed">Integrity Failed</option>
            <option value="legacy_unverified">Legacy Unverified</option>
          </select>
        </div>
      </div>

      {/* Datasets Table */}
      {error && (
        <div className="p-4 bg-red-950/40 border border-red-900/60 rounded-lg text-xs text-red-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-red-400" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-slate-400 bg-slate-900/40 border border-slate-800 rounded-lg">
          <RefreshCw className="w-6 h-6 animate-spin mx-auto text-primary-400 mb-2" />
          <p className="text-xs">Loading dataset provenance records...</p>
        </div>
      ) : datasets.length === 0 ? (
        <div className="p-12 text-center text-slate-400 bg-slate-900/40 border border-slate-800 rounded-lg space-y-2">
          <FileText className="w-8 h-8 mx-auto text-slate-600 mb-2" />
          <p className="text-sm font-medium text-slate-300">No provenance records found</p>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            {search || statusFilter !== 'all'
              ? 'No dataset provenance records match your search filters.'
              : 'Upload a dataset audit or run a calibration evaluation to automatically track dataset provenance, immutable versioning, and tamper-evident event chains.'}
          </p>
        </div>
      ) : (
        <div className="bg-slate-900/70 border border-slate-800 rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/60 text-slate-400 font-medium uppercase tracking-wider text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Dataset Name</th>
                  <th className="py-3 px-4">Source</th>
                  <th className="py-3 px-4">Records</th>
                  <th className="py-3 px-4">Content SHA-256</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Ingested At</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {datasets.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-100 flex items-center gap-1.5">
                        <FileText className="w-3.5 h-3.5 text-primary-400 shrink-0" />
                        {d.dataset_name}
                      </div>
                      <div className="text-[11px] text-slate-500">{d.original_filename}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-300 border border-slate-700">
                        {d.source_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono">
                      {d.record_count.toLocaleString()} rows
                      <span className="text-[10px] text-slate-500 block">
                        {(d.file_size_bytes / 1024).toFixed(1)} KB
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                      <span title={d.original_content_sha256}>
                        {d.original_content_sha256.slice(0, 12)}...
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      {d.status === 'verified' && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-950/60 text-emerald-400 border border-emerald-800/60">
                          <CheckCircle className="w-3 h-3" />
                          Verified
                        </span>
                      )}
                      {d.status === 'integrity_failed' && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-red-950/60 text-red-400 border border-red-800/60">
                          <ShieldAlert className="w-3 h-3" />
                          Integrity Failed
                        </span>
                      )}
                      {d.status === 'legacy_unverified' && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-amber-950/60 text-amber-400 border border-amber-800/60">
                          <AlertTriangle className="w-3 h-3" />
                          Legacy Unverified
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-400 text-[11px]">
                      {new Date(d.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <Link
                        to={`/provenance/${d.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-primary-400 hover:text-primary-300 hover:bg-primary-950/40 rounded transition"
                      >
                        Inspect Lineage
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
