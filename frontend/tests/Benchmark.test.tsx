import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { App } from '../src/App';
import { ConfusionMatrixCard } from '../src/components/benchmark/ConfusionMatrixCard';
import { PerDetectorBreakdown } from '../src/components/benchmark/PerDetectorBreakdown';
import { CalibrationLabView } from '../src/components/benchmark/CalibrationLabView';
import { CreateBenchmarkModal } from '../src/components/benchmark/CreateBenchmarkModal';
import { RunComparisonModal } from '../src/components/benchmark/RunComparisonModal';
import {
  ConfusionMatrix,
  DetectorMetrics,
  CalibrationResults,
  BenchmarkRun,
} from '../src/types/benchmark';

describe('Benchmark Laboratory Components & Workspaces', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('ConfusionMatrixCard', () => {
    const mockMatrix: ConfusionMatrix = {
      true_positives: 28,
      false_positives: 2,
      true_negatives: 38,
      false_negatives: 2,
      total_positives: 30,
      total_negatives: 40,
      total_samples: 70,
    };

    it('renders 2x2 contingency matrix with correct counts and rates', () => {
      render(<ConfusionMatrixCard matrix={mockMatrix} />);

      expect(screen.getByText(/Ground-Truth Confusion Matrix/i)).toBeInTheDocument();
      expect(screen.getByText(/28/)).toBeInTheDocument(); // TP
      expect(screen.getByText(/38/)).toBeInTheDocument(); // TN

      // Check footer totals
      expect(screen.getByText(/Actual Positives: 30/i)).toBeInTheDocument();
      expect(screen.getByText(/Actual Negatives: 40/i)).toBeInTheDocument();
    });
  });

  describe('PerDetectorBreakdown', () => {
    const mockDetectors: Record<string, DetectorMetrics> = {
      hidden_markers: {
        detector: 'hidden_markers',
        applicable_samples: 70,
        confusion_matrix: {
          true_positives: 10,
          false_positives: 0,
          true_negatives: 60,
          false_negatives: 0,
          total_positives: 10,
          total_negatives: 60,
          total_samples: 70,
        },
        tpr: {
          value: 1.0,
          numerator: 10,
          denominator: 10,
          ci_lower: 0.722,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        fpr: {
          value: 0.0,
          numerator: 0,
          denominator: 60,
          ci_lower: 0.0,
          ci_upper: 0.06,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        precision: {
          value: 1.0,
          numerator: 10,
          denominator: 10,
          ci_lower: 0.722,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        recall: {
          value: 1.0,
          numerator: 10,
          denominator: 10,
          ci_lower: 0.722,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        specificity: {
          value: 1.0,
          numerator: 60,
          denominator: 60,
          ci_lower: 0.94,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        f1: {
          value: 1.0,
          numerator: null,
          denominator: null,
          ci_lower: null,
          ci_upper: null,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        accuracy: {
          value: 1.0,
          numerator: 70,
          denominator: 70,
          ci_lower: 0.948,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        npv: {
          value: 1.0,
          numerator: 60,
          denominator: 60,
          ci_lower: 0.94,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        notes: 'Detects invisible unicode markers and typo-tolerant variations.',
      },
      cross_worker_duplicates: {
        detector: 'cross_worker_duplicates',
        applicable_samples: 50,
        confusion_matrix: {
          true_positives: 5,
          false_positives: 0,
          true_negatives: 45,
          false_negatives: 0,
          total_positives: 5,
          total_negatives: 45,
          total_samples: 50,
        },
        tpr: {
          value: 1.0,
          numerator: 5,
          denominator: 5,
          ci_lower: 0.565,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        fpr: {
          value: 0.0,
          numerator: 0,
          denominator: 45,
          ci_lower: 0.0,
          ci_upper: 0.079,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        precision: {
          value: 1.0,
          numerator: 5,
          denominator: 5,
          ci_lower: 0.565,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        recall: {
          value: 1.0,
          numerator: 5,
          denominator: 5,
          ci_lower: 0.565,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        specificity: {
          value: 1.0,
          numerator: 45,
          denominator: 45,
          ci_lower: 0.921,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        f1: {
          value: 1.0,
          numerator: null,
          denominator: null,
          ci_lower: null,
          ci_upper: null,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        accuracy: {
          value: 1.0,
          numerator: 50,
          denominator: 50,
          ci_lower: 0.929,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        npv: {
          value: 1.0,
          numerator: 45,
          denominator: 45,
          ci_lower: 0.921,
          ci_upper: 1.0,
          ci_method: 'wilson',
          confidence_level: 0.95,
        },
        notes: 'Clusters identical and near-duplicate text submissions across workers.',
      },
    };

    it('renders independent detector evaluation table with Wilson CIs', () => {
      render(<PerDetectorBreakdown detectorMetrics={mockDetectors} />);

      expect(screen.getByText(/Independent Per-Detector Evaluation/i)).toBeInTheDocument();
      expect(screen.getByText(/Hidden Canary Marker Detection/i)).toBeInTheDocument();
      expect(screen.getByText(/Cross-Worker Duplicate Clustering/i)).toBeInTheDocument();
      expect(screen.getByText(/Applicable Denominator Rule/i)).toBeInTheDocument();
    });
  });

  describe('CalibrationLabView', () => {
    const mockCalibration: CalibrationResults = {
      roc_points: [
        { threshold: 'high', fpr: 0.0, tpr: 0.8 },
        { threshold: 'medium', fpr: 0.025, tpr: 0.933 },
        { threshold: 'low', fpr: 0.05, tpr: 1.0 },
      ],
      pr_points: [
        { threshold: 'high', recall: 0.8, precision: 1.0 },
        { threshold: 'medium', recall: 0.933, precision: 0.966 },
        { threshold: 'low', recall: 1.0, precision: 0.938 },
      ],
      threshold_table: [
        {
          threshold_name: 'high',
          threshold_value: 'high',
          confusion_matrix: {
            true_positives: 24,
            false_positives: 0,
            true_negatives: 40,
            false_negatives: 6,
            total_positives: 30,
            total_negatives: 40,
            total_samples: 70,
          },
          tpr: { value: 0.8, ci_lower: 0.627, ci_upper: 0.905, ci_method: 'wilson', confidence_level: 0.95 },
          fpr: { value: 0.0, ci_lower: 0.0, ci_upper: 0.088, ci_method: 'wilson', confidence_level: 0.95 },
          precision: { value: 1.0, ci_lower: 0.862, ci_upper: 1.0, ci_method: 'wilson', confidence_level: 0.95 },
          recall: { value: 0.8, ci_lower: 0.627, ci_upper: 0.905, ci_method: 'wilson', confidence_level: 0.95 },
          specificity: { value: 1.0, ci_lower: 0.912, ci_upper: 1.0, ci_method: 'wilson', confidence_level: 0.95 },
          f1: { value: 0.889, ci_lower: null, ci_upper: null, ci_method: 'wilson', confidence_level: 0.95 },
        },
        {
          threshold_name: 'medium',
          threshold_value: 'medium',
          confusion_matrix: {
            true_positives: 28,
            false_positives: 1,
            true_negatives: 39,
            false_negatives: 2,
            total_positives: 30,
            total_negatives: 40,
            total_samples: 70,
          },
          tpr: { value: 0.933, ci_lower: 0.787, ci_upper: 0.982, ci_method: 'wilson', confidence_level: 0.95 },
          fpr: { value: 0.025, ci_lower: 0.004, ci_upper: 0.129, ci_method: 'wilson', confidence_level: 0.95 },
          precision: { value: 0.966, ci_lower: 0.828, ci_upper: 0.994, ci_method: 'wilson', confidence_level: 0.95 },
          recall: { value: 0.933, ci_lower: 0.787, ci_upper: 0.982, ci_method: 'wilson', confidence_level: 0.95 },
          specificity: { value: 0.975, ci_lower: 0.871, ci_upper: 0.996, ci_method: 'wilson', confidence_level: 0.95 },
          f1: { value: 0.949, ci_lower: null, ci_upper: null, ci_method: 'wilson', confidence_level: 0.95 },
        },
      ],
      advisory_recommendation: {
        recommended_threshold: 'medium',
        rationale: 'Balanced operating point maximizing F1 score while limiting false positives.',
        expected_metrics: { f1: 0.949, tpr: 0.933, fpr: 0.025 },
      },
      notice: 'Advisory only. Production thresholds are not modified automatically.',
    };

    it('renders calibration charts, table, and advisory recommendation banner', () => {
      render(<CalibrationLabView calibration={mockCalibration} />);

      expect(screen.getByText(/Detection Threshold Calibration/i)).toBeInTheDocument();
      expect(screen.getByText(/ROC Operating Curve/i)).toBeInTheDocument();
      expect(screen.getByText(/Precision-Recall Curve/i)).toBeInTheDocument();
      expect(screen.getByText(/Advisory Recommendation:/i)).toBeInTheDocument();
      expect(screen.getByText(/Balanced operating point maximizing F1 score/i)).toBeInTheDocument();
    });
  });

  describe('CreateBenchmarkModal', () => {
    it('switches between Synthetic Generation and Custom Upload tabs', () => {
      render(
        <CreateBenchmarkModal
          isOpen={true}
          onClose={vi.fn()}
          onSuccess={vi.fn()}
        />
      );

      expect(screen.getByText(/Create Ground-Truth Benchmark Dataset/i)).toBeInTheDocument();
      expect(screen.getByText(/Deterministic Synthetic Generator/i)).toBeInTheDocument();
      expect(screen.getByText(/Upload Labeled CSV \/ JSONL/i)).toBeInTheDocument();

      // Click Upload tab
      fireEvent.click(screen.getByText(/Upload Labeled CSV \/ JSONL/i));
      expect(screen.getByText(/Drag and drop benchmark file, or browse/i)).toBeInTheDocument();
      expect(screen.getByText(/Validate & Upload/i)).toBeInTheDocument();

      // Click Synthetic tab back
      fireEvent.click(screen.getByText(/Deterministic Synthetic Generator/i));
      expect(screen.getByText(/Random Seed/i)).toBeInTheDocument();
      expect(screen.getByText(/Scenarios & Negative Controls Included/i)).toBeInTheDocument();
    });
  });

  describe('RunComparisonModal', () => {
    const mockRuns: BenchmarkRun[] = [
      {
        id: 'run-1',
        suite_id: 'suite-1',
        dataset_id: 'ds-1',
        name: 'Baseline Run v1',
        engine_version: '2.0.0',
        status: 'completed',
        threshold_config: { evidence_threshold: 'medium' },
        execution_time_ms: 120,
        created_at: new Date().toISOString(),
      },
      {
        id: 'run-2',
        suite_id: 'suite-1',
        dataset_id: 'ds-1',
        name: 'Optimized Run v2',
        engine_version: '2.0.0',
        status: 'completed',
        threshold_config: { evidence_threshold: 'high' },
        execution_time_ms: 95,
        created_at: new Date().toISOString(),
      },
    ];

    it('renders run selector and comparison interface', () => {
      render(
        <RunComparisonModal
          isOpen={true}
          runA={mockRuns[0]}
          runBId={mockRuns[1].id}
          allRuns={mockRuns}
          onClose={vi.fn()}
          onSelectRunB={vi.fn()}
        />
      );

      expect(screen.getByText(/Benchmark Run Comparison/i)).toBeInTheDocument();
      expect(screen.getByText(/Compare \[/i)).toBeInTheDocument();
      expect(screen.getByText(/Side-by-side performance delta evaluation/i)).toBeInTheDocument();
    });
  });

  describe('App Navigation Route', () => {
    it('renders Benchmark Laboratory page at /benchmarks', async () => {
      vi.spyOn(global, 'fetch').mockImplementation((url: any) => {
        if (url.includes('/api/v1/benchmarks/suites')) {
          return Promise.resolve({
            ok: true,
            json: async () => [],
          } as Response);
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({}),
        } as Response);
      });

      render(
        <MemoryRouter initialEntries={['/benchmarks']}>
          <App />
        </MemoryRouter>
      );

      await waitFor(() => {
        expect(
          screen.getByRole('heading', { name: /Benchmark Laboratory & Calibration/i })
        ).toBeInTheDocument();
      });
    });
  });
});
