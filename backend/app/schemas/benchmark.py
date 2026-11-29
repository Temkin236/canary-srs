from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BenchmarkRecordSchema(BaseModel):
    id: str = Field(..., description="Unique record identifier")
    task_id: str = Field(..., description="Task identifier")
    worker_id: str = Field(..., description="Worker identifier")
    prompt: str = Field(..., description="Prompt or task instructions")
    answer: str = Field(..., description="Worker response text")
    seconds_spent: Optional[float] = Field(None, description="Time spent in seconds")
    submitted_at: Optional[str] = Field(None, description="ISO timestamp of submission")
    expected_marker: Optional[str] = Field(
        None, description="Seeded canary marker token for task, if any"
    )
    reference_answers: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list, description="AI or reference answers for task"
    )
    # Ground truth (strictly isolated from detection prediction)
    ground_truth_label: str = Field(
        ...,
        description=(
            "One of: clean, marker_contamination, duplicate_contamination, "
            "similarity_contamination, velocity_anomaly, mixed_evidence"
        ),
    )
    is_contaminated: bool = Field(
        ..., description="True if positive (contaminated), False if negative (clean)"
    )
    scenario_category: Optional[str] = Field(
        None, description="Detailed category (e.g. shared_domain_negative, typo_marker)"
    )
    applicable_checks: Optional[List[str]] = Field(
        default_factory=lambda: ["marker", "similarity", "duplicates", "speed"],
        description="List of checks applicable to this sample",
    )
    notes: Optional[str] = None


class SyntheticGenerateRequest(BaseModel):
    suite_id: Optional[str] = Field(None, description="Suite ID to attach generated dataset to")
    dataset_name: str = Field("Canary Standard Benchmark", max_length=128)
    version: str = Field("v1.0", max_length=32)
    random_seed: int = Field(42, description="Deterministic random seed")
    total_samples: int = Field(
        100, ge=10, le=5000, description="Total number of benchmark records to generate"
    )
    clean_ratio: float = Field(
        0.5, ge=0.1, le=0.9, description="Proportion of clean negative records"
    )
    include_shared_domain_negatives: bool = Field(
        True, description="Include difficult negative controls with technical jargon"
    )
    include_typo_markers: bool = Field(
        True, description="Include partial/typo canary marker positives"
    )
    include_near_duplicates: bool = Field(True, description="Include near-duplicate variations")
    include_velocity_anomalies: bool = Field(True, description="Include typing velocity outliers")
    include_missing_timestamps: bool = Field(
        True, description="Include records without timing metadata"
    )
    save_to_suite: bool = Field(
        False, description="If True and suite_id is set, persists dataset to DB"
    )


class SyntheticGenerateResponse(BaseModel):
    dataset_id: Optional[str] = None
    name: str
    version: str
    random_seed: int
    sample_size: int
    content_hash: str
    category_distribution: Dict[str, int]
    ground_truth_distribution: Dict[str, int]
    preview_samples: List[BenchmarkRecordSchema]


class BenchmarkSuiteCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    description: Optional[str] = None


class BenchmarkSuiteResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    created_at: datetime
    dataset_count: int = 0
    run_count: int = 0
    latest_run: Optional[Dict[str, Any]] = None


class BenchmarkDatasetResponse(BaseModel):
    id: str
    suite_id: str
    name: str
    version: str
    source_type: str
    content_hash: str
    sample_size: int
    category_distribution: Dict[str, int]
    generator_config: Dict[str, Any]
    created_at: datetime


class MetricWithCI(BaseModel):
    value: Optional[float] = None
    numerator: Optional[int] = None
    denominator: Optional[int] = None
    ci_lower: Optional[float] = None
    ci_upper: Optional[float] = None
    ci_method: str = "wilson"
    confidence_level: float = 0.95


class ConfusionMatrixSchema(BaseModel):
    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    total_positives: int
    total_negatives: int
    total_samples: int


class DetectorMetricsSchema(BaseModel):
    detector: str
    applicable_samples: int
    confusion_matrix: ConfusionMatrixSchema
    tpr: MetricWithCI
    fpr: MetricWithCI
    precision: MetricWithCI
    recall: MetricWithCI
    specificity: MetricWithCI
    f1: MetricWithCI
    accuracy: MetricWithCI
    npv: MetricWithCI
    notes: Optional[str] = None


class SummaryMetricsSchema(BaseModel):
    sample_size: int
    confusion_matrix: ConfusionMatrixSchema
    accuracy: MetricWithCI
    precision: MetricWithCI
    recall: MetricWithCI
    specificity: MetricWithCI
    f1: MetricWithCI
    tpr: MetricWithCI
    fpr: MetricWithCI
    npv: MetricWithCI


class FailureSampleSchema(BaseModel):
    record_id: str
    task_id: str
    worker_id: str
    error_type: str  # "false_positive" or "false_negative"
    ground_truth_label: str
    predicted_flag: bool
    predicted_confidence: Optional[str] = None
    contributing_checks: List[str] = Field(default_factory=list)
    prompt_snippet: str
    answer_snippet: str
    explanation: str


class ThresholdConfigSchema(BaseModel):
    evidence_threshold: str = Field(
        "Medium", description="Minimum evidence confidence to flag: High, Medium, or Low"
    )
    near_dup_threshold: float = Field(0.80, ge=0.5, le=1.0)
    speed_velocity_threshold: float = Field(15.0, ge=5.0, le=50.0)
    similarity_percentile_threshold: float = Field(95.0, ge=80.0, le=100.0)
    similarity_score_threshold: float = Field(0.65, ge=0.3, le=0.99)
    marker_max_typo_distance: int = Field(1, ge=0, le=3)


class CalibrationPoint(BaseModel):
    threshold_name: str
    threshold_value: Any
    confusion_matrix: ConfusionMatrixSchema
    tpr: MetricWithCI
    fpr: MetricWithCI
    precision: MetricWithCI
    recall: MetricWithCI
    specificity: MetricWithCI
    f1: MetricWithCI


class CalibrationResultsSchema(BaseModel):
    roc_points: List[Dict[str, Any]]
    pr_points: List[Dict[str, Any]]
    threshold_table: List[CalibrationPoint]
    advisory_recommendation: Optional[Dict[str, Any]] = None
    notice: str = (
        "Threshold recommendations are advisory only; "
        "production detection rules are never automatically modified."
    )


class BenchmarkRunCreate(BaseModel):
    dataset_id: str
    name: Optional[str] = None
    threshold_config: Optional[ThresholdConfigSchema] = None


class BenchmarkRunResponse(BaseModel):
    id: str
    suite_id: str
    dataset_id: str
    name: str
    engine_version: str
    status: str
    threshold_config: Dict[str, Any]
    summary_metrics: Optional[SummaryMetricsSchema] = None
    per_detector_metrics: Optional[Dict[str, DetectorMetricsSchema]] = None
    failure_samples: Optional[List[FailureSampleSchema]] = None
    calibration_results: Optional[CalibrationResultsSchema] = None
    execution_time_ms: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class BenchmarkRunComparisonResponse(BaseModel):
    run_a: BenchmarkRunResponse
    run_b: BenchmarkRunResponse
    is_same_dataset: bool
    is_statistically_comparable: bool
    comparison_notes: List[str]
    metric_differences: Dict[str, Dict[str, Any]]
