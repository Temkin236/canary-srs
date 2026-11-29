import React, { useEffect, useState } from 'react';
import { X, GitCompare, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { apiUrl } from '../../services/api';
import { BenchmarkRun, BenchmarkRunComparison } from '../../types/benchmark';

interface Props {
  runA: BenchmarkRun;
  runBId: string;
  allRuns: BenchmarkRun[];
  isOpen: boolean;
  onClose: () => void;
  onSelectRunB: (runId: string) => void;
}

export const RunComparisonModal: React.FC<Props> = ({
  runA,
  runBId,
  allRuns,
  isOpen,
  onClose,
  onSelectRunB,
}) => {
  const [comparison, setComparison] = useState<BenchmarkRunComparison | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen || !runBId || runBId === runA.id) return;
    setLoading(true);
    setError(null);

    fetch(apiUrl(`/api/v1/benchmarks/runs/compare?run_id_a=${runA.id}&run_id_b=${runBId}`))
      .then((res) => {
        if (!res.ok) throw new Error('Failed to fetch run comparison.');
        return res.json();
      })
      .then((data) => {
        setComparison(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [isOpen, runA.id, runBId]);

  if (!isOpen) return null;

  const otherRuns = allRuns.filter((r) => r.id !== runA.id);

  return (
    <div className="fixed inset-0 z-50 bg-[#1C1917]/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[#FAF8F5] border border-[#E8DEC8] rounded-xl max-w-3xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-[#E8DEC8] flex items-center justify-between bg-white">
          <div className="flex items-center gap-2.5">
            <GitCompare className="w-5 h-5 text-[#B8860B]" />
            <div>
              <h2 className="text-base font-semibold text-[#1C1917] font-editorial">
                Benchmark Run Comparison (Version & Threshold Deltas)
              </h2>
              <p className="text-xs text-[#78716C]">
                Side-by-side performance delta evaluation across detection configurations.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded text-[#78716C] hover:text-[#1C1917] hover:bg-[#F4EFEA]"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Selector for Run B */}
        <div className="p-4 bg-[#FAF7F2] border-b border-[#E8DEC8] flex items-center gap-4 text-xs font-mono">
          <span className="text-[#78716C]">Compare [{runA.name}] against:</span>
          <select
            value={runBId}
            onChange={(e) => onSelectRunB(e.target.value)}
            className="p-1.5 border border-[#E8DEC8] rounded bg-white text-[#1C1917] focus:outline-none"
          >
            <option value="">Select a comparison run...</option>
            {otherRuns.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name} ({r.threshold_config.evidence_threshold || 'Default'}) - {new Date(r.created_at).toLocaleDateString()}
              </option>
            ))}
          </select>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-4">
          {loading ? (
            <div className="py-12 text-center text-xs text-[#78716C] font-mono">
              Computing statistical deltas...
            </div>
          ) : error ? (
            <div className="p-3 bg-[#FDF4F4] text-xs text-[#8A1F1F] rounded border border-[#F5CACA]">
              {error}
            </div>
          ) : comparison ? (
            <div className="space-y-4">
              {/* Statistically Comparable Notice */}
              <div
                className={`p-3 rounded border text-xs flex items-start gap-2.5 ${
                  comparison.is_statistically_comparable
                    ? 'bg-[#F2F7F2] border-[#CDE3CD] text-[#1F451B]'
                    : 'bg-[#FFF9F2] border-[#FBE0C2] text-[#944D00]'
                }`}
              >
                {comparison.is_statistically_comparable ? (
                  <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-[#2D5A27]" />
                ) : (
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#B86200]" />
                )}
                <div>
                  <div className="font-semibold font-mono">
                    {comparison.is_statistically_comparable
                      ? 'Statistically Comparable Run Pair'
                      : 'Non-Identical Dataset Warning'}
                  </div>
                  <ul className="list-disc pl-4 mt-1 space-y-0.5 text-[11px]">
                    {comparison.comparison_notes.map((note, i) => (
                      <li key={i}>{note}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Metric Delta Table */}
              <div className="border border-[#E8DEC8] rounded-lg overflow-hidden bg-white">
                <table className="w-full text-left text-xs font-mono">
                  <thead>
                    <tr className="bg-[#FAF7F2] border-b border-[#E8DEC8] text-[#78716C]">
                      <th className="py-2.5 px-3">Metric</th>
                      <th className="py-2.5 px-2">Run A ({comparison.run_a.name.slice(0, 20)})</th>
                      <th className="py-2.5 px-2">Run B ({comparison.run_b.name.slice(0, 20)})</th>
                      <th className="py-2.5 px-3 text-right">Delta (B − A)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E8DEC8]/60 text-[#1C1917]">
                    {Object.entries(comparison.metric_differences).map(([metricKey, d]) => {
                      const delta = d.delta;
                      const isPositive = delta !== null && delta > 0;
                      const isNegative = delta !== null && delta < 0;
                      // For FPR, lower is better. For TPR, F1, etc., higher is better.
                      const isFPR = metricKey === 'fpr';
                      const isImprovement = isFPR ? isNegative : isPositive;
                      const isRegression = isFPR ? isPositive : isNegative;

                      return (
                        <tr key={metricKey} className="hover:bg-[#FAF7F2]/40">
                          <td className="py-2.5 px-3 uppercase font-medium">{metricKey}</td>
                          <td className="py-2.5 px-2">
                            {d.run_a_value !== null ? `${(d.run_a_value * 100).toFixed(1)}%` : 'N/A'}
                          </td>
                          <td className="py-2.5 px-2">
                            {d.run_b_value !== null ? `${(d.run_b_value * 100).toFixed(1)}%` : 'N/A'}
                          </td>
                          <td className="py-2.5 px-3 text-right font-bold">
                            {delta !== null ? (
                              <span
                                className={
                                  isImprovement
                                    ? 'text-[#2D5A27]'
                                    : isRegression
                                    ? 'text-[#A82828]'
                                    : 'text-[#78716C]'
                                }
                              >
                                {delta > 0 ? `+${(delta * 100).toFixed(1)}%` : `${(delta * 100).toFixed(1)}%`}
                              </span>
                            ) : (
                              '—'
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-[#78716C] font-mono">
              Select a second benchmark run above to see the comparison.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
