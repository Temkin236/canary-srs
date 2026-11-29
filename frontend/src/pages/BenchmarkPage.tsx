import React, { useEffect, useState } from 'react';
import {
  Sliders,
  Play,
  GitCompare,
  PlusCircle,
  Database,
  RefreshCw,
  AlertTriangle,
  FileSpreadsheet,
  FileCode,
  Layers,
} from 'lucide-react';
import { apiUrl } from '../services/api';
import {
  BenchmarkSuite,
  BenchmarkRun,
  BenchmarkDataset,
  FailureSample,
} from '../types/benchmark';
import { ConfusionMatrixCard } from '../components/benchmark/ConfusionMatrixCard';
import { PerDetectorBreakdown } from '../components/benchmark/PerDetectorBreakdown';
import { CalibrationLabView } from '../components/benchmark/CalibrationLabView';
import { CreateBenchmarkModal } from '../components/benchmark/CreateBenchmarkModal';
import { RunComparisonModal } from '../components/benchmark/RunComparisonModal';

export const BenchmarkPage: React.FC = () => {
  const [suites, setSuites] = useState<BenchmarkSuite[]>([]);
  const [selectedSuiteId, setSelectedSuiteId] = useState<string>('');
  const [runs, setRuns] = useState<BenchmarkRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string>('');
  const [currentRun, setCurrentRun] = useState<BenchmarkRun | null>(null);
  const [datasets, setDatasets] = useState<BenchmarkDataset[]>([]);

  const [activeTab, setActiveTab] = useState<'overview' | 'calibration' | 'datasets'>('overview');
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showCompareModal, setShowCompareModal] = useState(false);
  const [comparisonRunBId, setComparisonRunBId] = useState<string>('');

  // Fetch suites on mount
  useEffect(() => {
    fetchSuites();
  }, []);

  const fetchSuites = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(apiUrl('/api/v1/benchmarks/suites'));
      if (!res.ok) throw new Error('Failed to load benchmark suites');
      const data: BenchmarkSuite[] = await res.json();
      setSuites(data);
      if (data.length > 0) {
        setSelectedSuiteId(data[0].id);
      }
    } catch (err: any) {
      setError(err.message || 'Error fetching benchmark suites');
    } finally {
      setLoading(false);
    }
  };

  // When suite changes, load its runs and datasets
  useEffect(() => {
    if (!selectedSuiteId) {
      setRuns([]);
      setDatasets([]);
      setCurrentRun(null);
      return;
    }
    loadSuiteDetails(selectedSuiteId);
  }, [selectedSuiteId]);

  const loadSuiteDetails = async (suiteId: string) => {
    try {
      const [runsRes, datasetsRes] = await Promise.all([
        fetch(apiUrl(`/api/v1/benchmarks/suites/${suiteId}/runs`)),
        fetch(apiUrl(`/api/v1/benchmarks/suites/${suiteId}/datasets`)),
      ]);

      if (runsRes.ok) {
        const runsData: BenchmarkRun[] = await runsRes.json();
        setRuns(runsData);
        if (runsData.length > 0) {
          setSelectedRunId(runsData[0].id);
        } else {
          setSelectedRunId('');
          setCurrentRun(null);
        }
      }

      if (datasetsRes.ok) {
        const datasetsData: BenchmarkDataset[] = await datasetsRes.json();
        setDatasets(datasetsData);
      }
    } catch (err: any) {
      setError(err.message || 'Error loading suite details');
    }
  };

  // When run changes, load the full run
  useEffect(() => {
    if (!selectedRunId) {
      setCurrentRun(null);
      return;
    }
    fetchRunDetails(selectedRunId);
  }, [selectedRunId]);

  const fetchRunDetails = async (runId: string) => {
    try {
      const res = await fetch(apiUrl(`/api/v1/benchmarks/runs/${runId}`));
      if (!res.ok) throw new Error('Failed to load run details');
      const data: BenchmarkRun = await res.json();
      setCurrentRun(data);
    } catch (err: any) {
      setError(err.message || 'Error loading run');
    }
  };

  const handleSeedDefault = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(apiUrl('/api/v1/benchmarks/seed-default'), { method: 'POST' });
      if (!res.ok) throw new Error('Failed to seed default benchmark');
      await fetchSuites();
    } catch (err: any) {
      setError(err.message || 'Failed to seed default baseline');
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerRun = async () => {
    if (!selectedSuiteId || datasets.length === 0) return;
    setEvaluating(true);
    setError(null);
    try {
      const datasetId = datasets[0].id;
      const res = await fetch(apiUrl(`/api/v1/benchmarks/suites/${selectedSuiteId}/runs`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dataset_id: datasetId,
          name: `Manual Run - ${new Date().toLocaleTimeString()}`,
          threshold_config: { evidence_threshold: 'medium' },
        }),
      });
      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || 'Evaluation run failed');
      }
      const newRun: BenchmarkRun = await res.json();
      await loadSuiteDetails(selectedSuiteId);
      setSelectedRunId(newRun.id);
    } catch (err: any) {
      setError(err.message || 'Evaluation run failed');
    } finally {
      setEvaluating(false);
    }
  };

  const formatPercent = (val: number | null | undefined): string => {
    if (val === null || val === undefined) return 'N/A';
    return `${(val * 100).toFixed(1)}%`;
  };

  const formatCI = (lower: number | null | undefined, upper: number | null | undefined): string => {
    if (lower === null || lower === undefined || upper === null || upper === undefined) {
      return 'N/A';
    }
    return `[${(lower * 100).toFixed(1)}%, ${(upper * 100).toFixed(1)}%]`;
  };

  return (
    <div className="py-8 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E7E5E4] pb-6">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono uppercase tracking-wider text-[#B8860B] font-semibold flex items-center gap-1.5">
              <Sliders className="w-3.5 h-3.5" />
              Canary SRS 2.0
            </span>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-medium bg-[#F4EFEA] text-[#78716C]">
              Offline Calibration
            </span>
          </div>
          <h1 className="font-editorial text-3xl sm:text-4xl text-[#1C1917] mt-1">
            Benchmark Laboratory & Calibration
          </h1>
          <p className="text-xs sm:text-sm text-[#78716C] mt-1 max-w-3xl">
            Evidence, Not Verdict — Empirical evaluation with Wilson 95% confidence intervals,
            independent per-detector metrics, and interactive detection threshold calibration.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center gap-2.5">
          {suites.length === 0 && (
            <button
              onClick={handleSeedDefault}
              disabled={loading}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-mono font-medium bg-[#B8860B] text-white hover:bg-[#996515] transition-colors shadow-sm"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Seed Default Baseline
            </button>
          )}

          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-mono font-medium bg-[#1C1917] text-white hover:bg-[#292524] transition-colors shadow-sm"
          >
            <PlusCircle className="w-3.5 h-3.5" />
            New Benchmark Suite / Dataset
          </button>

          {runs.length >= 2 && (
            <button
              onClick={() => setShowCompareModal(true)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-mono font-medium border border-[#E7E5E4] bg-white text-[#1C1917] hover:bg-[#FAF8F5] transition-colors shadow-sm"
            >
              <GitCompare className="w-3.5 h-3.5 text-[#B8860B]" />
              Compare Runs
            </button>
          )}
        </div>
      </div>

      {/* Error alert */}
      {error && (
        <div className="p-4 rounded-xl border border-red-200 bg-red-50 text-red-800 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => setError(null)}
            className="text-red-600 hover:text-red-900 font-mono text-[11px]"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Empty State */}
      {suites.length === 0 && !loading && (
        <div className="rounded-2xl border border-dashed border-[#E7E5E4] bg-[#FAF8F5] p-12 text-center max-w-2xl mx-auto space-y-4">
          <Database className="w-12 h-12 text-[#B8860B] mx-auto opacity-75" />
          <h3 className="font-editorial text-2xl text-[#1C1917]">No Benchmark Suites Found</h3>
          <p className="text-xs text-[#78716C] leading-relaxed">
            The Benchmark Laboratory enables transparent evaluation of Canary's detection
            accuracy without guessing or fabricating numbers. Get started by seeding the standard
            synthetic baseline or uploading a custom labeled ground-truth dataset.
          </p>
          <div className="pt-2 flex justify-center gap-3">
            <button
              onClick={handleSeedDefault}
              className="px-4 py-2 rounded-lg text-xs font-mono font-medium bg-[#B8860B] text-white hover:bg-[#996515] transition-colors"
            >
              Seed Standard Baseline (70 records)
            </button>
            <button
              onClick={() => setShowCreateModal(true)}
              className="px-4 py-2 rounded-lg text-xs font-mono font-medium border border-[#E7E5E4] bg-white text-[#1C1917] hover:bg-stone-50 transition-colors"
            >
              Create Custom Suite
            </button>
          </div>
        </div>
      )}

      {/* Main Suite & Run Workspace */}
      {suites.length > 0 && (
        <div className="space-y-6">
          {/* Controls Bar */}
          <div className="p-4 rounded-xl border border-[#E7E5E4] bg-white shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-3">
              {/* Suite Selector */}
              <div>
                <label className="block text-[10px] font-mono uppercase text-[#78716C] mb-1 font-semibold">
                  Benchmark Suite
                </label>
                <select
                  value={selectedSuiteId}
                  onChange={(e) => setSelectedSuiteId(e.target.value)}
                  className="text-xs font-mono border border-[#E7E5E4] rounded-lg px-3 py-1.5 bg-[#FAF8F5] text-[#1C1917] focus:outline-none focus:border-[#B8860B]"
                >
                  {suites.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.dataset_count} datasets, {s.run_count} runs)
                    </option>
                  ))}
                </select>
              </div>

              {/* Run Selector */}
              {runs.length > 0 && (
                <div>
                  <label className="block text-[10px] font-mono uppercase text-[#78716C] mb-1 font-semibold">
                    Evaluation Run
                  </label>
                  <select
                    value={selectedRunId}
                    onChange={(e) => setSelectedRunId(e.target.value)}
                    className="text-xs font-mono border border-[#E7E5E4] rounded-lg px-3 py-1.5 bg-[#FAF8F5] text-[#1C1917] focus:outline-none focus:border-[#B8860B]"
                  >
                    {runs.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name} — {new Date(r.created_at).toLocaleDateString()}{' '}
                        {new Date(r.created_at).toLocaleTimeString()} ({r.status})
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {/* Run Actions */}
            <div className="flex items-center gap-2">
              <button
                onClick={handleTriggerRun}
                disabled={evaluating || datasets.length === 0}
                className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-mono font-medium bg-[#1C1917] text-white hover:bg-[#292524] transition-colors disabled:opacity-50"
              >
                <Play className={`w-3.5 h-3.5 ${evaluating ? 'animate-spin' : ''}`} />
                {evaluating ? 'Evaluating...' : 'Run Evaluation'}
              </button>

              {currentRun && (
                <div className="flex items-center gap-1.5 border-l border-[#E7E5E4] pl-2">
                  <a
                    href={apiUrl(`/api/v1/benchmarks/runs/${currentRun.id}/export?format=json`)}
                    target="_blank"
                    rel="noreferrer"
                    className="p-1.5 rounded-lg border border-[#E7E5E4] text-[#78716C] hover:text-[#1C1917] hover:bg-[#FAF8F5] transition-colors"
                    title="Export Run as JSON"
                  >
                    <FileCode className="w-4 h-4" />
                  </a>
                  <a
                    href={apiUrl(`/api/v1/benchmarks/runs/${currentRun.id}/export?format=csv`)}
                    target="_blank"
                    rel="noreferrer"
                    className="p-1.5 rounded-lg border border-[#E7E5E4] text-[#78716C] hover:text-[#1C1917] hover:bg-[#FAF8F5] transition-colors"
                    title="Export Formula-Safe CSV"
                  >
                    <FileSpreadsheet className="w-4 h-4" />
                  </a>
                </div>
              )}
            </div>
          </div>

          {/* KPI Summary Cards */}
          {currentRun && currentRun.summary_metrics && (
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              {/* Accuracy */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  Accuracy
                </span>
                <div className="text-xl font-editorial font-bold text-[#1C1917]">
                  {formatPercent(currentRun.summary_metrics.accuracy.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Wilson 95%: {formatCI(currentRun.summary_metrics.accuracy.ci_lower, currentRun.summary_metrics.accuracy.ci_upper)}
                </div>
              </div>

              {/* F1 Score */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  F1 Score
                </span>
                <div className="text-xl font-editorial font-bold text-[#B8860B]">
                  {formatPercent(currentRun.summary_metrics.f1.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Harmonic Mean (P, R)
                </div>
              </div>

              {/* TPR (Recall) */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  True Positive Rate
                </span>
                <div className="text-xl font-editorial font-bold text-emerald-700">
                  {formatPercent(currentRun.summary_metrics.tpr.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Wilson 95%: {formatCI(currentRun.summary_metrics.tpr.ci_lower, currentRun.summary_metrics.tpr.ci_upper)}
                </div>
              </div>

              {/* FPR (False Alarm) */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  False Positive Rate
                </span>
                <div className="text-xl font-editorial font-bold text-rose-700">
                  {formatPercent(currentRun.summary_metrics.fpr.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Wilson 95%: {formatCI(currentRun.summary_metrics.fpr.ci_lower, currentRun.summary_metrics.fpr.ci_upper)}
                </div>
              </div>

              {/* Precision */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  Precision (PPV)
                </span>
                <div className="text-xl font-editorial font-bold text-[#1C1917]">
                  {formatPercent(currentRun.summary_metrics.precision.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Wilson 95%: {formatCI(currentRun.summary_metrics.precision.ci_lower, currentRun.summary_metrics.precision.ci_upper)}
                </div>
              </div>

              {/* Specificity */}
              <div className="p-3.5 rounded-xl border border-[#E7E5E4] bg-white shadow-sm space-y-1">
                <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                  Specificity (TNR)
                </span>
                <div className="text-xl font-editorial font-bold text-[#1C1917]">
                  {formatPercent(currentRun.summary_metrics.specificity.value)}
                </div>
                <div className="text-[10px] font-mono text-[#78716C]">
                  Wilson 95%: {formatCI(currentRun.summary_metrics.specificity.ci_lower, currentRun.summary_metrics.specificity.ci_upper)}
                </div>
              </div>
            </div>
          )}

          {/* Navigation Tabs */}
          <div className="border-b border-[#E7E5E4] flex items-center gap-6">
            <button
              onClick={() => setActiveTab('overview')}
              className={`pb-3 text-xs font-mono font-medium transition-colors border-b-2 flex items-center gap-2 ${
                activeTab === 'overview'
                  ? 'border-[#B8860B] text-[#1C1917]'
                  : 'border-transparent text-[#78716C] hover:text-[#1C1917]'
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              Evaluation Overview & Metrics
            </button>
            <button
              onClick={() => setActiveTab('calibration')}
              className={`pb-3 text-xs font-mono font-medium transition-colors border-b-2 flex items-center gap-2 ${
                activeTab === 'calibration'
                  ? 'border-[#B8860B] text-[#1C1917]'
                  : 'border-transparent text-[#78716C] hover:text-[#1C1917]'
              }`}
            >
              <Sliders className="w-3.5 h-3.5" />
              Threshold Calibration Lab
            </button>
            <button
              onClick={() => setActiveTab('datasets')}
              className={`pb-3 text-xs font-mono font-medium transition-colors border-b-2 flex items-center gap-2 ${
                activeTab === 'datasets'
                  ? 'border-[#B8860B] text-[#1C1917]'
                  : 'border-transparent text-[#78716C] hover:text-[#1C1917]'
              }`}
            >
              <Database className="w-3.5 h-3.5" />
              Benchmark Datasets ({datasets.length})
            </button>
          </div>

          {/* Tab 1: Overview */}
          {activeTab === 'overview' && currentRun && (
            <div className="space-y-6">
              {/* Row: Confusion Matrix + Run Metadata */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  {currentRun.summary_metrics && (
                    <ConfusionMatrixCard matrix={currentRun.summary_metrics.confusion_matrix} />
                  )}
                </div>

                {/* Metadata Card */}
                <div className="p-5 rounded-2xl border border-[#E7E5E4] bg-white shadow-sm space-y-4">
                  <h3 className="font-editorial text-lg text-[#1C1917] border-b border-[#E7E5E4] pb-2">
                    Evaluation Metadata
                  </h3>
                  <div className="space-y-2.5 text-xs font-mono">
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Run ID:</span>
                      <span className="text-[#1C1917]">{currentRun.id.substring(0, 12)}...</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Engine Version:</span>
                      <span className="text-[#1C1917] font-semibold">{currentRun.engine_version}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Evidence Threshold:</span>
                      <span className="text-[#B8860B] font-semibold">
                        {currentRun.threshold_config.evidence_threshold || 'medium'}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Sample Size:</span>
                      <span className="text-[#1C1917]">
                        {currentRun.summary_metrics?.sample_size || 0} records
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Execution Time:</span>
                      <span className="text-[#1C1917]">{currentRun.execution_time_ms} ms</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#78716C]">Completed At:</span>
                      <span className="text-[#1C1917]">
                        {currentRun.completed_at
                          ? new Date(currentRun.completed_at).toLocaleTimeString()
                          : 'In progress'}
                      </span>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-[#E7E5E4]">
                    <div className="p-3 rounded-lg bg-[#FAF8F5] border border-[#E7E5E4] text-[11px] text-[#78716C] leading-relaxed">
                      <strong>Invariance Notice:</strong> All metrics represent empirical results on
                      the labeled benchmark dataset and do not imply automated worker guilt or
                      real-world performance certainty.
                    </div>
                  </div>
                </div>
              </div>

              {/* Per Detector Breakdown */}
              {currentRun.per_detector_metrics && (
                <PerDetectorBreakdown detectorMetrics={currentRun.per_detector_metrics} />
              )}

              {/* Failure Samples Drill-down */}
              {currentRun.failure_samples && currentRun.failure_samples.length > 0 && (
                <div className="rounded-2xl border border-[#E7E5E4] bg-white p-6 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-editorial text-xl text-[#1C1917]">
                        Failure Samples & Boundary Cases ({currentRun.failure_samples.length})
                      </h3>
                      <p className="text-xs text-[#78716C] mt-0.5">
                        Transparent inspection of false positives and false negatives to evaluate detector boundaries.
                      </p>
                    </div>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs font-mono border border-[#E7E5E4] rounded-lg">
                      <thead className="bg-[#FAF8F5] text-[#78716C] uppercase text-[10px] border-b border-[#E7E5E4]">
                        <tr>
                          <th className="py-2.5 px-3">Type</th>
                          <th className="py-2.5 px-3">Ground Truth</th>
                          <th className="py-2.5 px-3">Prediction</th>
                          <th className="py-2.5 px-3">Contributing Checks</th>
                          <th className="py-2.5 px-3">Answer Snippet</th>
                          <th className="py-2.5 px-3">Explanation</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E7E5E4]">
                        {currentRun.failure_samples.map((fs: FailureSample, idx: number) => (
                          <tr key={idx} className="hover:bg-[#FAF8F5]">
                            <td className="py-2.5 px-3 font-semibold">
                              {fs.error_type === 'false_positive' ? (
                                <span className="text-rose-700 bg-rose-50 px-2 py-0.5 rounded">
                                  False Positive
                                </span>
                              ) : (
                                <span className="text-amber-700 bg-amber-50 px-2 py-0.5 rounded">
                                  False Negative
                                </span>
                              )}
                            </td>
                            <td className="py-2.5 px-3 text-[#1C1917]">{fs.ground_truth_label}</td>
                            <td className="py-2.5 px-3">
                              {fs.predicted_flag ? 'Flagged' : 'Clean'} ({fs.predicted_confidence || 'none'})
                            </td>
                            <td className="py-2.5 px-3 text-[#78716C]">
                              {fs.contributing_checks.length > 0
                                ? fs.contributing_checks.join(', ')
                                : 'None'}
                            </td>
                            <td className="py-2.5 px-3 max-w-xs truncate text-[#44403C]" title={fs.answer_snippet}>
                              {fs.answer_snippet}
                            </td>
                            <td className="py-2.5 px-3 text-[#78716C] max-w-xs truncate" title={fs.explanation}>
                              {fs.explanation}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Tab 2: Calibration Lab */}
          {activeTab === 'calibration' && currentRun && currentRun.calibration_results && (
            <CalibrationLabView
              calibration={currentRun.calibration_results}
              currentThreshold={currentRun.threshold_config.evidence_threshold || 'medium'}
            />
          )}

          {/* Tab 3: Datasets */}
          {activeTab === 'datasets' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {datasets.map((d) => (
                  <div
                    key={d.id}
                    className="p-5 rounded-2xl border border-[#E7E5E4] bg-white shadow-sm space-y-3"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-editorial text-lg text-[#1C1917]">{d.name}</h4>
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-[#FAF8F5] text-[#78716C] border border-[#E7E5E4]">
                            v{d.version}
                          </span>
                        </div>
                        <span className="text-[10px] font-mono text-[#78716C] uppercase">
                          Source: {d.source_type} • {d.sample_size} records
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <a
                          href={apiUrl(`/api/v1/benchmarks/datasets/${d.id}/export?format=csv`)}
                          target="_blank"
                          rel="noreferrer"
                          className="p-1.5 rounded border border-[#E7E5E4] text-[#78716C] hover:text-[#1C1917] hover:bg-[#FAF8F5] transition-colors"
                          title="Download CSV"
                        >
                          <FileSpreadsheet className="w-3.5 h-3.5" />
                        </a>
                        <a
                          href={apiUrl(`/api/v1/benchmarks/datasets/${d.id}/export?format=jsonl`)}
                          target="_blank"
                          rel="noreferrer"
                          className="p-1.5 rounded border border-[#E7E5E4] text-[#78716C] hover:text-[#1C1917] hover:bg-[#FAF8F5] transition-colors"
                          title="Download JSONL"
                        >
                          <FileCode className="w-3.5 h-3.5" />
                        </a>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <span className="text-[10px] font-mono uppercase text-[#78716C] font-semibold">
                        Ground-Truth Category Distribution
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {Object.entries(d.category_distribution || {}).map(([cat, cnt]) => (
                          <span
                            key={cat}
                            className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#FAF8F5] border border-[#E7E5E4] text-[#44403C]"
                          >
                            {cat}: {cnt}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="text-[10px] font-mono text-[#78716C] flex justify-between border-t border-[#E7E5E4] pt-2">
                      <span>Hash: {d.content_hash.substring(0, 16)}...</span>
                      <span>Created: {new Date(d.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Create Modal */}
      <CreateBenchmarkModal
        isOpen={showCreateModal}
        suiteId={selectedSuiteId}
        onClose={() => setShowCreateModal(false)}
        onSuccess={async () => {
          setShowCreateModal(false);
          await fetchSuites();
          if (selectedSuiteId) {
            await loadSuiteDetails(selectedSuiteId);
          }
        }}
      />

      {/* Compare Modal */}
      {currentRun && (
        <RunComparisonModal
          isOpen={showCompareModal}
          runA={currentRun}
          runBId={comparisonRunBId || runs.find((r) => r.id !== currentRun.id)?.id || ''}
          allRuns={runs}
          onClose={() => setShowCompareModal(false)}
          onSelectRunB={(id) => setComparisonRunBId(id)}
        />
      )}
    </div>
  );
};
