import React from 'react';
import { ConfusionMatrix } from '../../types/benchmark';

interface Props {
  matrix: ConfusionMatrix;
}

export const ConfusionMatrixCard: React.FC<Props> = ({ matrix }) => {
  return (
    <div className="canary-card p-6">
      <div className="flex items-center justify-between border-b border-[#E8DEC8] pb-3 mb-4">
        <div>
          <h3 className="text-xs font-semibold text-[#1C1917] uppercase tracking-wider font-mono">
            Ground-Truth Confusion Matrix
          </h3>
          <p className="text-[11px] text-[#78716C] mt-0.5">
            Empirical contingency table comparing actual contamination status to detector predictions.
          </p>
        </div>
        <span className="text-xs font-mono font-medium text-[#1C1917] bg-[#F4EFEA] px-2.5 py-1 rounded border border-[#E8DEC8]">
          n = {matrix.total_samples} samples
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:gap-4 font-mono">
        {/* True Positives */}
        <div className="p-4 bg-[#F2F7F2] rounded-lg border border-[#CDE3CD] flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#2D5A27] uppercase">True Positive (TP)</span>
            <span className="text-[10px] text-[#4A7C43]">Contaminated & Flagged</span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-[#1F451B]">{matrix.true_positives}</span>
            <span className="text-xs text-[#4A7C43]">
              / {matrix.total_positives} positives ({matrix.total_positives > 0 ? ((matrix.true_positives / matrix.total_positives) * 100).toFixed(1) : 0}%)
            </span>
          </div>
        </div>

        {/* False Positives */}
        <div className="p-4 bg-[#FDF4F4] rounded-lg border border-[#F5CACA] flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#A82828] uppercase">False Positive (FP)</span>
            <span className="text-[10px] text-[#A82828]">Clean & Falsely Flagged</span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-[#8A1F1F]">{matrix.false_positives}</span>
            <span className="text-xs text-[#A82828]">
              / {matrix.total_negatives} negatives ({matrix.total_negatives > 0 ? ((matrix.false_positives / matrix.total_negatives) * 100).toFixed(1) : 0}%)
            </span>
          </div>
        </div>

        {/* False Negatives */}
        <div className="p-4 bg-[#FFF9F2] rounded-lg border border-[#FBE0C2] flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#B86200] uppercase">False Negative (FN)</span>
            <span className="text-[10px] text-[#B86200]">Contaminated & Missed</span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-[#944D00]">{matrix.false_negatives}</span>
            <span className="text-xs text-[#B86200]">
              / {matrix.total_positives} positives ({matrix.total_positives > 0 ? ((matrix.false_negatives / matrix.total_positives) * 100).toFixed(1) : 0}%)
            </span>
          </div>
        </div>

        {/* True Negatives */}
        <div className="p-4 bg-[#FAF7F2] rounded-lg border border-[#E8DEC8] flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#44403C] uppercase">True Negative (TN)</span>
            <span className="text-[10px] text-[#78716C]">Clean & Not Flagged</span>
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-[#1C1917]">{matrix.true_negatives}</span>
            <span className="text-xs text-[#78716C]">
              / {matrix.total_negatives} negatives ({matrix.total_negatives > 0 ? ((matrix.true_negatives / matrix.total_negatives) * 100).toFixed(1) : 0}%)
            </span>
          </div>
        </div>
      </div>

      <div className="mt-4 pt-3 border-t border-[#E8DEC8]/60 flex flex-wrap items-center justify-between text-xs text-[#78716C] font-mono">
        <span>Actual Positives: {matrix.total_positives}</span>
        <span>Actual Negatives: {matrix.total_negatives}</span>
        <span>Total Predictions: {matrix.true_positives + matrix.false_positives} flagged / {matrix.true_negatives + matrix.false_negatives} unflagged</span>
      </div>
    </div>
  );
};
