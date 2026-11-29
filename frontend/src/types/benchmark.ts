export interface MetricWithCI {
  value: number | null;
  numerator?: number | null;
  denominator?: number | null;
  ci_lower: number | null;
  ci_upper: number | null;
  ci_method: string;
  confidence_level: number;
}

export interface ConfusionMatrix {
  true_positives: number;
  false_positives: number;
  true_negatives: number;
  false_negatives: number;
  total_positives: number;
  total_negatives: number;
  total_samples: number;
}

export interface DetectorMetrics {
  detector: string;
  applicable_samples: number;
  confusion_matrix: ConfusionMatrix;
  tpr: MetricWithCI;
  fpr: MetricWithCI;
  precision: MetricWithCI;
  recall: MetricWithCI;
  specificity: MetricWithCI;
  f1: MetricWithCI;
  accuracy: MetricWithCI;
  npv: MetricWithCI;
  notes?: string;
}

export interface SummaryMetrics {
  sample_size: number;
  confusion_matrix: ConfusionMatrix;
  accuracy: MetricWithCI;
  precision: MetricWithCI;
  recall: MetricWithCI;
  specificity: MetricWithCI;
  f1: MetricWithCI;
  tpr: MetricWithCI;
  fpr: MetricWithCI;
  npv: MetricWithCI;
}

export interface FailureSample {
  record_id: string;
  task_id: string;
  worker_id: string;
  error_type: 'false_positive' | 'false_negative';
  ground_truth_label: string;
  predicted_flag: boolean;
  predicted_confidence?: string | null;
  contributing_checks: string[];
  prompt_snippet: string;
  answer_snippet: string;
  explanation: string;
}

export interface CalibrationPoint {
  threshold_name: string;
  threshold_value: string | number;
  confusion_matrix: ConfusionMatrix;
  tpr: MetricWithCI;
  fpr: MetricWithCI;
  precision: MetricWithCI;
  recall: MetricWithCI;
  specificity: MetricWithCI;
  f1: MetricWithCI;
}

export interface CalibrationResults {
  roc_points: Array<{ threshold: string; fpr: number; tpr: number }>;
  pr_points: Array<{ threshold: string; recall: number; precision: number }>;
  threshold_table: CalibrationPoint[];
  advisory_recommendation?: {
    recommended_threshold: string;
    rationale: string;
    expected_metrics: Record<string, number>;
  };
  notice: string;
}

export interface BenchmarkRun {
  id: string;
  suite_id: string;
  dataset_id: string;
  name: string;
  engine_version: string;
  status: string;
  threshold_config: {
    evidence_threshold?: string;
    near_dup_threshold?: number;
    speed_velocity_threshold?: number;
    similarity_score_threshold?: number;
    similarity_percentile_threshold?: number;
    marker_max_typo_distance?: number;
  };
  summary_metrics?: SummaryMetrics;
  per_detector_metrics?: Record<string, DetectorMetrics>;
  failure_samples?: FailureSample[];
  calibration_results?: CalibrationResults;
  execution_time_ms: number;
  created_at: string;
  completed_at?: string;
  error_message?: string;
}

export interface BenchmarkDataset {
  id: string;
  suite_id: string;
  name: string;
  version: string;
  source_type: 'synthetic' | 'custom_upload';
  content_hash: string;
  sample_size: number;
  category_distribution: Record<string, number>;
  generator_config?: Record<string, any>;
  created_at: string;
}

export interface BenchmarkSuite {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  dataset_count: number;
  run_count: number;
  latest_run?: {
    id: string;
    name: string;
    status: string;
    engine_version: string;
    created_at: string;
    f1?: number | null;
    tpr?: number | null;
    fpr?: number | null;
  };
}

export interface BenchmarkRunComparison {
  run_a: BenchmarkRun;
  run_b: BenchmarkRun;
  is_same_dataset: boolean;
  is_statistically_comparable: boolean;
  comparison_notes: string[];
  metric_differences: Record<
    string,
    {
      run_a_value: number | null;
      run_b_value: number | null;
      delta: number | null;
    }
  >;
}
