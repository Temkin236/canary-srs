import React from 'react';
import { DetectorMetrics } from '../../types/benchmark';

interface Props {
  metrics?: Record<string, DetectorMetrics>;
  detectorMetrics?: Record<string, DetectorMetrics>;
}

const DETECTOR_NAMES: Record<string, { title: string; defaultNote: string }> = {
  hidden_markers: {
    title: 'Hidden Canary Marker Detection',
    defaultNote: 'Detects invisible unicode markers and typo-tolerant variations.',
  },
  marker: {
    title: 'Hidden Canary Marker Detection',
    defaultNote: 'Detects invisible unicode markers and typo-tolerant variations.',
  },
  reference_similarity: {
    title: 'AI Reference and Peer Similarity',
    defaultNote: 'High TF-IDF / lexical similarity against known AI baseline responses.',
  },
  similarity: {
    title: 'AI Reference and Peer Similarity',
    defaultNote: 'High TF-IDF / lexical similarity against known AI baseline responses.',
  },
  cross_worker_duplicates: {
    title: 'Cross-Worker Duplicate Clustering',
    defaultNote: 'Clusters identical and near-duplicate text submissions across workers.',
  },
  duplicates: {
    title: 'Cross-Worker Duplicate Clustering',
    defaultNote: 'Clusters identical and near-duplicate text submissions across workers.',
  },
  typing_velocity: {
    title: 'Typing Velocity Plausibility',
    defaultNote: 'Flags superhuman keystroke / reading speeds (>150 WPM equivalent).',
  },
  speed: {
    title: 'Typing Velocity Plausibility',
    defaultNote: 'Flags superhuman keystroke / reading speeds (>150 WPM equivalent).',
  },
};

export const PerDetectorBreakdown: React.FC<Props> = ({ metrics, detectorMetrics }) => {
  const activeMetrics = detectorMetrics || metrics || {};
  const detectorKeys = Object.keys(activeMetrics);

  const formatPercent = (val: number | null | undefined) => {
    if (val === null || val === undefined) return 'N/A';
    return `${(val * 100).toFixed(1)}%`;
  };

  const formatCI = (lower: number | null | undefined, upper: number | null | undefined) => {
    if (lower === null || lower === undefined || upper === null || upper === undefined) return 'N/A';
    return `[${(lower * 100).toFixed(1)}% – ${(upper * 100).toFixed(1)}%]`;
  };

  return (
    <div className="canary-card p-6">
      <div className="border-b border-[#E8DEC8] pb-3 mb-4">
        <h3 className="text-xs font-semibold text-[#1C1917] uppercase tracking-wider font-mono">
          Independent Per-Detector Evaluation
        </h3>
        <p className="text-[11px] text-[#78716C] mt-0.5">
          Each check is evaluated strictly against its applicable sample denominator to prevent misleading false metrics.
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs font-mono">
          <thead>
            <tr className="border-b border-[#E8DEC8] text-[#78716C]">
              <th className="py-2.5 px-3">Detector Module</th>
              <th className="py-2.5 px-2">Applicable n</th>
              <th className="py-2.5 px-2">TP / FP</th>
              <th className="py-2.5 px-2">TN / FN</th>
              <th className="py-2.5 px-2">Recall (TPR)</th>
              <th className="py-2.5 px-2">FPR</th>
              <th className="py-2.5 px-2">Precision</th>
              <th className="py-2.5 px-2">F1 Score</th>
              <th className="py-2.5 px-3">Wilson 95% CI (TPR)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E8DEC8]/60 text-[#1C1917]">
            {detectorKeys.map((key) => {
              const det = activeMetrics[key];
              if (!det) return null;
              const cm = det.confusion_matrix;
              const meta = DETECTOR_NAMES[key] || {
                title: det.detector || key,
                defaultNote: det.notes || 'Detector check',
              };

              return (
                <tr key={key} className="hover:bg-[#FAF7F2]/60 transition-colors">
                  <td className="py-3 px-3 font-medium">
                    <div className="text-sm text-[#1C1917]">{meta.title}</div>
                    <div className="text-[10px] text-[#78716C]">{det.notes || meta.defaultNote}</div>
                  </td>
                  <td className="py-3 px-2 font-bold text-[#1C1917]">{det.applicable_samples}</td>
                  <td className="py-3 px-2">
                    <span className="text-[#1F451B] font-semibold">{cm.true_positives}</span>
                    <span className="text-[#78716C] mx-1">/</span>
                    <span className={cm.false_positives > 0 ? 'text-[#8A1F1F] font-semibold' : 'text-[#78716C]'}>
                      {cm.false_positives}
                    </span>
                  </td>
                  <td className="py-3 px-2">
                    <span className="text-[#44403C]">{cm.true_negatives}</span>
                    <span className="text-[#78716C] mx-1">/</span>
                    <span className={cm.false_negatives > 0 ? 'text-[#944D00] font-semibold' : 'text-[#78716C]'}>
                      {cm.false_negatives}
                    </span>
                  </td>
                  <td className="py-3 px-2 font-semibold text-[#1C1917]">{formatPercent(det.tpr.value)}</td>
                  <td className="py-3 px-2">
                    <span className={det.fpr.value && det.fpr.value > 0 ? 'text-[#8A1F1F] font-semibold' : 'text-[#78716C]'}>
                      {formatPercent(det.fpr.value)}
                    </span>
                  </td>
                  <td className="py-3 px-2">{formatPercent(det.precision.value)}</td>
                  <td className="py-3 px-2 font-bold text-[#B8860B]">{formatPercent(det.f1.value)}</td>
                  <td className="py-3 px-3 text-[#78716C] text-[11px]">
                    {formatCI(det.tpr.ci_lower, det.tpr.ci_upper)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-4 pt-3 border-t border-[#E8DEC8] text-[11px] text-[#78716C]">
        <strong>Applicable Denominator Rule:</strong> Typing velocityplausibility only evaluates records
        with recorded non-zero duration; similarity only evaluates tasks with reference answers; duplicates
        only evaluates tasks with multi-worker submissions.
      </div>
    </div>
  );
};
