import React from 'react';
import { CalibrationResults } from '../../types/benchmark';
import { Sliders, CheckCircle2, TrendingUp } from 'lucide-react';

interface Props {
  calibration: CalibrationResults;
  currentThreshold?: string;
  onSelectThreshold?: (threshold: string) => void;
}

export const CalibrationLabView: React.FC<Props> = ({
  calibration,
  currentThreshold = 'medium',
  onSelectThreshold,
}) => {
  const table = calibration.threshold_table || [];
  const roc = calibration.roc_points || [];
  const pr = calibration.pr_points || [];
  const rec = calibration.advisory_recommendation;

  return (
    <div className="space-y-6">
      {/* Advisory Banner */}
      <div className="p-4 rounded-lg bg-[#FAF7F2] border border-[#E8DEC8] flex items-start gap-3">
        <Sliders className="w-5 h-5 text-[#B8860B] shrink-0 mt-0.5" />
        <div className="text-xs">
          <div className="font-semibold text-[#1C1917] font-mono uppercase tracking-wider">
            Detection Threshold Calibration & Sensitivity Tuning
          </div>
          <p className="text-[#78716C] mt-1 leading-relaxed">
            {calibration.notice} Reviewers can explore the mathematical trade-offs between sensitivity (Recall/TPR)
            and conservative false-positive suppression across threshold configurations.
          </p>
          {rec && (
            <div className="mt-3 p-3 bg-white rounded border border-[#E8DEC8] flex items-center justify-between">
              <div>
                <span className="text-[10px] font-mono uppercase font-bold text-[#2D5A27] bg-[#F2F7F2] px-2 py-0.5 rounded border border-[#CDE3CD]">
                  Advisory Recommendation: {rec.recommended_threshold} Threshold
                </span>
                <p className="text-[#44403C] mt-1 text-[11px]">{rec.rationale}</p>
              </div>
              {onSelectThreshold && (
                <button
                  type="button"
                  onClick={() => onSelectThreshold(rec.recommended_threshold)}
                  className="px-3 py-1 bg-[#1C1917] text-[#FAF8F5] text-xs font-mono font-medium rounded hover:bg-[#292524] transition-colors"
                >
                  Apply to Run
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Visual Curves: ROC and PR */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* ROC Curve */}
        <div className="canary-card p-6">
          <div className="flex items-center justify-between border-b border-[#E8DEC8] pb-3 mb-4">
            <div>
              <h4 className="text-xs font-semibold text-[#1C1917] uppercase tracking-wider font-mono">
                ROC Operating Curve (TPR vs. FPR)
              </h4>
              <p className="text-[10px] text-[#78716C] mt-0.5">Points closer to top-left corner indicate superior discrimination.</p>
            </div>
            <TrendingUp className="w-4 h-4 text-[#78716C]" />
          </div>

          <div className="relative w-full aspect-video bg-[#FAF7F2] rounded border border-[#E8DEC8] flex items-center justify-center p-4">
            <svg viewBox="0 0 100 100" className="w-full h-full overflow-visible">
              {/* Axes and Grid */}
              <line x1="10" y1="90" x2="90" y2="90" stroke="#D6D3D1" strokeWidth="1" />
              <line x1="10" y1="90" x2="10" y2="10" stroke="#D6D3D1" strokeWidth="1" />
              <line x1="10" y1="90" x2="90" y2="10" stroke="#E7E5E4" strokeWidth="1" strokeDasharray="2,2" />

              {/* Labels */}
              <text x="50" y="98" textAnchor="middle" fontSize="4" fill="#78716C" fontFamily="monospace">
                False Positive Rate (FPR)
              </text>
              <text x="4" y="50" textAnchor="middle" fontSize="4" fill="#78716C" fontFamily="monospace" transform="rotate(-90 4 50)">
                Recall (TPR)
              </text>

              {/* Plot ROC Points */}
              {roc.map((pt, idx) => {
                const cx = 10 + pt.fpr * 80;
                const cy = 90 - pt.tpr * 80;
                const isCurrent = pt.threshold === currentThreshold;
                return (
                  <g key={idx} className="cursor-pointer group">
                    <circle
                      cx={cx}
                      cy={cy}
                      r={isCurrent ? "4" : "3"}
                      fill={isCurrent ? "#B8860B" : "#1C1917"}
                      stroke="#FAF8F5"
                      strokeWidth="1"
                    />
                    <text
                      x={cx}
                      y={cy - 5}
                      textAnchor="middle"
                      fontSize="3.5"
                      fontFamily="monospace"
                      fontWeight="bold"
                      fill={isCurrent ? "#B8860B" : "#1C1917"}
                    >
                      {pt.threshold}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </div>

        {/* PR Curve */}
        <div className="canary-card p-6">
          <div className="flex items-center justify-between border-b border-[#E8DEC8] pb-3 mb-4">
            <div>
              <h4 className="text-xs font-semibold text-[#1C1917] uppercase tracking-wider font-mono">
                Precision-Recall Curve
              </h4>
              <p className="text-[10px] text-[#78716C] mt-0.5">Trade-off between positive identification accuracy and recall.</p>
            </div>
            <TrendingUp className="w-4 h-4 text-[#78716C]" />
          </div>

          <div className="relative w-full aspect-video bg-[#FAF7F2] rounded border border-[#E8DEC8] flex items-center justify-center p-4">
            <svg viewBox="0 0 100 100" className="w-full h-full overflow-visible">
              {/* Axes */}
              <line x1="10" y1="90" x2="90" y2="90" stroke="#D6D3D1" strokeWidth="1" />
              <line x1="10" y1="90" x2="10" y2="10" stroke="#D6D3D1" strokeWidth="1" />

              {/* Labels */}
              <text x="50" y="98" textAnchor="middle" fontSize="4" fill="#78716C" fontFamily="monospace">
                Recall (Sensitivity)
              </text>
              <text x="4" y="50" textAnchor="middle" fontSize="4" fill="#78716C" fontFamily="monospace" transform="rotate(-90 4 50)">
                Precision (PPV)
              </text>

              {/* Plot PR Points */}
              {pr.map((pt, idx) => {
                const cx = 10 + pt.recall * 80;
                const cy = 90 - pt.precision * 80;
                const isCurrent = pt.threshold === currentThreshold;
                return (
                  <g key={idx} className="cursor-pointer group">
                    <circle
                      cx={cx}
                      cy={cy}
                      r={isCurrent ? "4" : "3"}
                      fill={isCurrent ? "#B8860B" : "#1C1917"}
                      stroke="#FAF8F5"
                      strokeWidth="1"
                    />
                    <text
                      x={cx}
                      y={cy - 5}
                      textAnchor="middle"
                      fontSize="3.5"
                      fontFamily="monospace"
                      fontWeight="bold"
                      fill={isCurrent ? "#B8860B" : "#1C1917"}
                    >
                      {pt.threshold}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </div>
      </div>

      {/* Threshold Comparison Matrix Table */}
      <div className="canary-card p-6">
        <h4 className="text-xs font-semibold text-[#1C1917] uppercase tracking-wider font-mono border-b border-[#E8DEC8] pb-3 mb-4">
          Threshold Comparison Matrix (Fixed Benchmark Baseline)
        </h4>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-[#E8DEC8] text-[#78716C]">
                <th className="py-2.5 px-3">Configuration</th>
                <th className="py-2.5 px-2">TP / FP</th>
                <th className="py-2.5 px-2">TN / FN</th>
                <th className="py-2.5 px-2">Recall (TPR)</th>
                <th className="py-2.5 px-2">FPR</th>
                <th className="py-2.5 px-2">Precision</th>
                <th className="py-2.5 px-2">Specificity</th>
                <th className="py-2.5 px-2">F1 Score</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E8DEC8]/60 text-[#1C1917]">
              {table.map((row, idx) => {
                const cm = row.confusion_matrix;
                const isCurrent = row.threshold_value === currentThreshold;
                return (
                  <tr
                    key={idx}
                    className={`transition-colors ${
                      isCurrent ? 'bg-[#FAF7F2] font-semibold' : 'hover:bg-[#FAF7F2]/40'
                    }`}
                  >
                    <td className="py-3 px-3">
                      <div className="flex items-center gap-2">
                        {isCurrent && <CheckCircle2 className="w-3.5 h-3.5 text-[#B8860B]" />}
                        <span>{row.threshold_name}</span>
                      </div>
                    </td>
                    <td className="py-3 px-2">
                      <span className="text-[#1F451B] font-semibold">{cm.true_positives}</span>
                      <span className="text-[#78716C] mx-1">/</span>
                      <span className={cm.false_positives > 0 ? 'text-[#8A1F1F] font-semibold' : 'text-[#78716C]'}>
                        {cm.false_positives}
                      </span>
                    </td>
                    <td className="py-3 px-2">
                      <span>{cm.true_negatives}</span>
                      <span className="text-[#78716C] mx-1">/</span>
                      <span className={cm.false_negatives > 0 ? 'text-[#944D00] font-semibold' : 'text-[#78716C]'}>
                        {cm.false_negatives}
                      </span>
                    </td>
                    <td className="py-3 px-2">
                      {row.tpr.value !== null ? `${(row.tpr.value * 100).toFixed(1)}%` : 'N/A'}
                    </td>
                    <td className="py-3 px-2">
                      <span className={row.fpr.value && row.fpr.value > 0 ? 'text-[#8A1F1F]' : 'text-[#78716C]'}>
                        {row.fpr.value !== null ? `${(row.fpr.value * 100).toFixed(1)}%` : 'N/A'}
                      </span>
                    </td>
                    <td className="py-3 px-2">
                      {row.precision.value !== null ? `${(row.precision.value * 100).toFixed(1)}%` : 'N/A'}
                    </td>
                    <td className="py-3 px-2">
                      {row.specificity.value !== null ? `${(row.specificity.value * 100).toFixed(1)}%` : 'N/A'}
                    </td>
                    <td className="py-3 px-2 font-bold text-[#B8860B]">
                      {row.f1.value !== null ? `${(row.f1.value * 100).toFixed(1)}%` : 'N/A'}
                    </td>
                    <td className="py-3 px-3">
                      {isCurrent ? (
                        <span className="px-2 py-0.5 rounded text-[10px] bg-[#B8860B]/10 text-[#B8860B] border border-[#B8860B]/20">
                          Active Setting
                        </span>
                      ) : onSelectThreshold ? (
                        <button
                          type="button"
                          onClick={() => onSelectThreshold(String(row.threshold_value))}
                          className="px-2 py-0.5 text-[10px] text-[#78716C] hover:text-[#1C1917] underline"
                        >
                          Select
                        </button>
                      ) : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
