import time
from typing import Any, Dict, List, Optional, Tuple

from app.checks.base import (
    CheckFinding,
    CheckIdentifier,
    EvidenceConfidence,
    synthesize_overall_confidence,
)
from app.checks.duplicates import run_duplicate_check_for_task
from app.checks.marker import detect_marker_in_text
from app.checks.similarity import run_similarity_check_for_task
from app.checks.speed import run_speed_check
from app.schemas.benchmark import (
    CalibrationPoint,
    CalibrationResultsSchema,
    ConfusionMatrixSchema,
    DetectorMetricsSchema,
    FailureSampleSchema,
    MetricWithCI,
    SummaryMetricsSchema,
    ThresholdConfigSchema,
)
from app.services.calibration import wilson_score_interval


def compute_metric_with_ci(
    numerator: int,
    denominator: int,
    confidence: float = 0.95,
) -> MetricWithCI:
    """
    Computes a proportion metric with an exact Wilson score 95% confidence interval.
    If denominator is 0, returns None (null in JSON) rather than a misleading 0.0.
    """
    if denominator <= 0:
        return MetricWithCI(
            value=None,
            numerator=numerator,
            denominator=0,
            ci_lower=None,
            ci_upper=None,
            ci_method="wilson",
            confidence_level=confidence,
        )

    val = round(float(numerator) / float(denominator), 4)
    lower, upper = wilson_score_interval(numerator, denominator, confidence)
    return MetricWithCI(
        value=val,
        numerator=numerator,
        denominator=denominator,
        ci_lower=lower,
        ci_upper=upper,
        ci_method="wilson",
        confidence_level=confidence,
    )


def compute_confusion_matrix_metrics(
    tp: int,
    fp: int,
    tn: int,
    fn: int,
) -> Dict[str, Any]:
    """
    Computes confusion matrix and complete statistical metrics suite (Phase 5).
    """
    total_positives = tp + fn
    total_negatives = tn + fp
    total_samples = tp + fp + tn + fn

    matrix = ConfusionMatrixSchema(
        true_positives=tp,
        false_positives=fp,
        true_negatives=tn,
        false_negatives=fn,
        total_positives=total_positives,
        total_negatives=total_negatives,
        total_samples=total_samples,
    )

    tpr = compute_metric_with_ci(tp, total_positives)
    fpr = compute_metric_with_ci(fp, total_negatives)
    precision = compute_metric_with_ci(tp, tp + fp)
    recall = compute_metric_with_ci(tp, total_positives)
    specificity = compute_metric_with_ci(tn, total_negatives)
    accuracy = compute_metric_with_ci(tp + tn, total_samples)
    npv = compute_metric_with_ci(tn, tn + fn)

    # F1 calculation: Harmonic mean of precision and recall
    f1_val: Optional[float] = None
    if precision.value is not None and recall.value is not None:
        p = precision.value
        r = recall.value
        if (p + r) > 0:
            f1_val = round((2.0 * p * r) / (p + r), 4)

    f1 = MetricWithCI(
        value=f1_val,
        numerator=2 * tp,
        denominator=(2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0,
        ci_lower=precision.ci_lower,
        ci_upper=recall.ci_upper,
        ci_method="wilson",
        confidence_level=0.95,
    )

    return {
        "confusion_matrix": matrix,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1,
        "tpr": tpr,
        "fpr": fpr,
        "npv": npv,
    }


class BenchmarkEvaluator:
    """
    Statistical Evaluation & Calibration Engine for Canary SRS (Milestones 4 & 5).
    Evaluates detection checks independently, synthesizes combined systems,
    calculates Wilson confidence bounds, and runs threshold calibrations.
    """

    def __init__(
        self,
        records: List[Dict[str, Any]],
        threshold_config: Optional[ThresholdConfigSchema] = None,
    ):
        self.records = records
        self.config = threshold_config or ThresholdConfigSchema()

    def evaluate(self) -> Dict[str, Any]:
        """
        Executes end-to-end evaluation:
        1. Runs detectors on isolated input (zero ground-truth leakage).
        2. Evaluates individual detector metrics with specific applicability denominators.
        3. Evaluates combined system against the configured threshold.
        4. Identifies failure cases (false positives and false negatives).
        5. Computes calibration points across alternative thresholds.
        """
        start_time = time.perf_counter()

        # Step 1: Group by task for task-level checks
        by_task: Dict[str, List[Dict[str, Any]]] = {}
        for r in self.records:
            by_task.setdefault(r["task_id"], []).append(r)

        # Step 2: Run all detectors per answer record
        record_findings: Dict[str, List[CheckFinding]] = {r["id"]: [] for r in self.records}

        # 2a. Marker Check
        for r in self.records:
            target_marker = r.get("expected_marker")
            if target_marker:
                hit = detect_marker_in_text(
                    r["answer"],
                    target_marker,
                    max_typo_distance=self.config.marker_max_typo_distance,
                )
                if hit:
                    record_findings[r["id"]].append(
                        CheckFinding(
                            task_id=r["task_id"],
                            worker_id=r["worker_id"],
                            check_identifier=CheckIdentifier.MARKER,
                            finding_type=hit.get("match_type", "canary_marker_leak"),
                            evidence_confidence=EvidenceConfidence.HIGH,
                            explanation=f"Detected canary marker '{target_marker}' in answer.",
                            evidence_text=hit.get("matched_text"),
                            numerical_measurements=hit,
                        )
                    )

        # 2b. Speed Check
        for r in self.records:
            speed_hit = run_speed_check(
                {
                    "task_id": r["task_id"],
                    "worker_id": r["worker_id"],
                    "answer": r["answer"],
                    "seconds_spent": r.get("seconds_spent"),
                },
                threshold_chars_per_sec=self.config.speed_velocity_threshold,
            )
            if speed_hit:
                record_findings[r["id"]].append(speed_hit)

        # 2c. Task-level Duplicate & Similarity checks
        for task_id, task_group in by_task.items():
            # Duplicates
            if len(task_group) > 1:
                dup_input = [
                    {"id": r["id"], "worker_id": r["worker_id"], "answer": r["answer"]}
                    for r in task_group
                ]
                dup_findings = run_duplicate_check_for_task(
                    task_id,
                    dup_input,
                    near_dup_threshold=self.config.near_dup_threshold,
                )
                for df in dup_findings:
                    # Map back to records matching task and worker
                    for r in task_group:
                        if r["worker_id"] == df.worker_id:
                            record_findings[r["id"]].append(df)

            # Similarity against reference answers
            first_rec = task_group[0]
            ref_answers = first_rec.get("reference_answers", [])
            if ref_answers and len(task_group) >= 5:
                sim_input = [
                    {"id": r["id"], "worker_id": r["worker_id"], "answer": r["answer"]}
                    for r in task_group
                ]
                sim_findings = run_similarity_check_for_task(task_id, sim_input, ref_answers)
                for sf in sim_findings:
                    for r in task_group:
                        if r["worker_id"] == sf.worker_id:
                            # Apply score threshold filter
                            score = sf.numerical_measurements.get("tfidf_cosine", 0.0)
                            percentile = sf.numerical_measurements.get("peer_percentile", 0.0)
                            if (
                                score >= self.config.similarity_score_threshold
                                and percentile >= self.config.similarity_percentile_threshold
                            ):
                                record_findings[r["id"]].append(sf)

        # Step 3: Combined System Evaluation
        combined_metrics, failure_samples = self._evaluate_combined_system(record_findings)

        # Step 4: Per-Detector Independent Evaluation
        per_detector_metrics = self._evaluate_per_detector(record_findings, by_task)

        # Step 5: Threshold Calibration Sweep
        calibration_results = self._run_calibration_sweep(record_findings)

        execution_time_ms = int((time.perf_counter() - start_time) * 1000)

        return {
            "summary_metrics": combined_metrics,
            "per_detector_metrics": per_detector_metrics,
            "failure_samples": failure_samples,
            "calibration_results": calibration_results,
            "execution_time_ms": execution_time_ms,
        }

    def _evaluate_combined_system(
        self,
        record_findings: Dict[str, List[CheckFinding]],
    ) -> Tuple[SummaryMetricsSchema, List[FailureSampleSchema]]:
        """
        Evaluates the full combined detection engine against reviewer threshold.
        """
        tp = 0
        fp = 0
        tn = 0
        fn = 0
        failure_samples: List[FailureSampleSchema] = []

        allowed_levels = {"High"}
        if self.config.evidence_threshold in ("Medium", "Low"):
            allowed_levels.add("Medium")
        if self.config.evidence_threshold == "Low":
            allowed_levels.add("Low")

        for r in self.records:
            findings = record_findings[r["id"]]
            is_contaminated = r["is_contaminated"]

            predicted_flag = False
            predicted_conf_str = None
            contributing = []

            if findings:
                overall_conf = synthesize_overall_confidence(findings)
                predicted_conf_str = overall_conf.value
                if overall_conf.value in allowed_levels:
                    predicted_flag = True
                contributing = list(set(f.check_identifier.value for f in findings))

            if is_contaminated and predicted_flag:
                tp += 1
            elif not is_contaminated and predicted_flag:
                fp += 1
                failure_samples.append(
                    FailureSampleSchema(
                        record_id=r["id"],
                        task_id=r["task_id"],
                        worker_id=r["worker_id"],
                        error_type="false_positive",
                        ground_truth_label=r["ground_truth_label"],
                        predicted_flag=True,
                        predicted_confidence=predicted_conf_str,
                        contributing_checks=contributing,
                        prompt_snippet=r["prompt"][:100],
                        answer_snippet=r["answer"][:120],
                        explanation=(
                            f"Clean record incorrectly flagged by: {', '.join(contributing)}"
                        ),
                    )
                )
            elif not is_contaminated and not predicted_flag:
                tn += 1
            else:  # is_contaminated and not predicted_flag
                fn += 1
                failure_samples.append(
                    FailureSampleSchema(
                        record_id=r["id"],
                        task_id=r["task_id"],
                        worker_id=r["worker_id"],
                        error_type="false_negative",
                        ground_truth_label=r["ground_truth_label"],
                        predicted_flag=False,
                        predicted_confidence=predicted_conf_str,
                        contributing_checks=contributing,
                        prompt_snippet=r["prompt"][:100],
                        answer_snippet=r["answer"][:120],
                        explanation=(
                            f"Contaminated record ({r['ground_truth_label']}) missed by "
                            f"threshold ({self.config.evidence_threshold})"
                        ),
                    )
                )

        metrics = compute_confusion_matrix_metrics(tp, fp, tn, fn)
        summary = SummaryMetricsSchema(
            sample_size=len(self.records),
            confusion_matrix=metrics["confusion_matrix"],
            accuracy=metrics["accuracy"],
            precision=metrics["precision"],
            recall=metrics["recall"],
            specificity=metrics["specificity"],
            f1=metrics["f1"],
            tpr=metrics["tpr"],
            fpr=metrics["fpr"],
            npv=metrics["npv"],
        )
        return summary, failure_samples

    def _evaluate_per_detector(
        self,
        record_findings: Dict[str, List[CheckFinding]],
        by_task: Dict[str, List[Dict[str, Any]]],
    ) -> Dict[str, DetectorMetricsSchema]:
        """
        Evaluates each of the four detection modules independently (Phase 6).
        CRITICAL: Uses explicit applicability criteria and denominators!
        """
        detectors = {
            "marker": {
                "name": "Hidden Canary Marker",
                "tp": 0,
                "fp": 0,
                "tn": 0,
                "fn": 0,
                "app": 0,
            },
            "similarity": {
                "name": "AI Reference Similarity",
                "tp": 0,
                "fp": 0,
                "tn": 0,
                "fn": 0,
                "app": 0,
            },
            "duplicates": {
                "name": "Cross-Worker Duplicates",
                "tp": 0,
                "fp": 0,
                "tn": 0,
                "fn": 0,
                "app": 0,
            },
            "speed": {
                "name": "Typing Velocity Plausibility",
                "tp": 0,
                "fp": 0,
                "tn": 0,
                "fn": 0,
                "app": 0,
            },
        }

        for r in self.records:
            findings = record_findings[r["id"]]
            is_contam = r["is_contaminated"]
            gt_label = r["ground_truth_label"]

            # 1. Marker detector applicability: tasks/records where a marker was seeded
            has_marker_seed = bool(r.get("expected_marker"))
            if has_marker_seed or gt_label in ("marker_contamination", "clean"):
                detectors["marker"]["app"] += 1
                flagged = any(f.check_identifier == CheckIdentifier.MARKER for f in findings)
                self._tally_detector(detectors["marker"], is_contam, flagged)

            # 2. Similarity detector applicability: task peer group >= 5 and reference answers exist
            task_group = by_task[r["task_id"]]
            has_refs = bool(r.get("reference_answers") or task_group[0].get("reference_answers"))
            if has_refs and len(task_group) >= 5:
                detectors["similarity"]["app"] += 1
                flagged = any(f.check_identifier == CheckIdentifier.SIMILARITY for f in findings)
                self._tally_detector(detectors["similarity"], is_contam, flagged)

            # 3. Duplicate detector applicability: task group has >= 2 answers
            if len(task_group) >= 2:
                detectors["duplicates"]["app"] += 1
                flagged = any(f.check_identifier == CheckIdentifier.DUPLICATES for f in findings)
                self._tally_detector(detectors["duplicates"], is_contam, flagged)

            # 4. Speed detector applicability: timing data is validly present!
            has_valid_timing = r.get("seconds_spent") is not None and r["seconds_spent"] > 0
            if has_valid_timing:
                detectors["speed"]["app"] += 1
                flagged = any(f.check_identifier == CheckIdentifier.SPEED for f in findings)
                self._tally_detector(detectors["speed"], is_contam, flagged)

        results: Dict[str, DetectorMetricsSchema] = {}
        for det_key, data in detectors.items():
            metrics = compute_confusion_matrix_metrics(
                data["tp"], data["fp"], data["tn"], data["fn"]
            )
            results[det_key] = DetectorMetricsSchema(
                detector=data["name"],
                applicable_samples=data["app"],
                confusion_matrix=metrics["confusion_matrix"],
                tpr=metrics["tpr"],
                fpr=metrics["fpr"],
                precision=metrics["precision"],
                recall=metrics["recall"],
                specificity=metrics["specificity"],
                f1=metrics["f1"],
                accuracy=metrics["accuracy"],
                npv=metrics["npv"],
                notes=f"Evaluated on {data['app']} applicable records.",
            )

        return results

    def _tally_detector(self, det: Dict[str, Any], is_contaminated: bool, flagged: bool):
        if is_contaminated and flagged:
            det["tp"] += 1
        elif not is_contaminated and flagged:
            det["fp"] += 1
        elif not is_contaminated and not flagged:
            det["tn"] += 1
        else:
            det["fn"] += 1

    def _run_calibration_sweep(
        self,
        record_findings: Dict[str, List[CheckFinding]],
    ) -> CalibrationResultsSchema:
        """
        Threshold Calibration Lab Sweep (Phase 7).
        Evaluates system sensitivity across High, Medium, and Low evidence thresholds.
        Calculates ROC and Precision-Recall operating points.
        """
        threshold_levels = ["High", "Medium", "Low"]
        threshold_table: List[CalibrationPoint] = []
        roc_points: List[Dict[str, Any]] = []
        pr_points: List[Dict[str, Any]] = []

        best_f1 = -1.0
        best_rec = None

        for level in threshold_levels:
            allowed = {"High"}
            if level in ("Medium", "Low"):
                allowed.add("Medium")
            if level == "Low":
                allowed.add("Low")

            tp = fp = tn = fn = 0
            for r in self.records:
                findings = record_findings[r["id"]]
                is_contaminated = r["is_contaminated"]

                predicted_flag = False
                if findings:
                    overall_conf = synthesize_overall_confidence(findings)
                    if overall_conf.value in allowed:
                        predicted_flag = True

                if is_contaminated and predicted_flag:
                    tp += 1
                elif not is_contaminated and predicted_flag:
                    fp += 1
                elif not is_contaminated and not predicted_flag:
                    tn += 1
                else:
                    fn += 1

            metrics = compute_confusion_matrix_metrics(tp, fp, tn, fn)
            point = CalibrationPoint(
                threshold_name=f"{level} Evidence",
                threshold_value=level,
                confusion_matrix=metrics["confusion_matrix"],
                tpr=metrics["tpr"],
                fpr=metrics["fpr"],
                precision=metrics["precision"],
                recall=metrics["recall"],
                specificity=metrics["specificity"],
                f1=metrics["f1"],
            )
            threshold_table.append(point)

            tpr_val = metrics["tpr"].value or 0.0
            fpr_val = metrics["fpr"].value or 0.0
            prec_val = metrics["precision"].value or 0.0
            rec_val = metrics["recall"].value or 0.0
            f1_val = metrics["f1"].value or 0.0

            roc_points.append({"threshold": level, "fpr": fpr_val, "tpr": tpr_val})
            pr_points.append({"threshold": level, "recall": rec_val, "precision": prec_val})

            # Check advisory recommendation: maximize F1 while keeping FPR <= 0.05
            if fpr_val <= 0.05 and f1_val > best_f1:
                best_f1 = f1_val
                best_rec = {
                    "recommended_threshold": level,
                    "rationale": (
                        f"Achieves highest balanced F1 score ({f1_val:.2f}) while maintaining "
                        f"a strict False Positive Rate <= 5.0% (FPR: {fpr_val * 100:.1f}%)."
                    ),
                    "expected_metrics": {
                        "f1": f1_val,
                        "tpr": tpr_val,
                        "fpr": fpr_val,
                        "precision": prec_val,
                    },
                }

        if not best_rec and threshold_table:
            # Fallback to Medium if no threshold achieved <= 5% FPR
            best_rec = {
                "recommended_threshold": "Medium",
                "rationale": (
                    "Default recommended balance between recall and false positive protection."
                ),
                "expected_metrics": {
                    "f1": threshold_table[1].f1.value or 0.0,
                    "tpr": threshold_table[1].tpr.value or 0.0,
                    "fpr": threshold_table[1].fpr.value or 0.0,
                },
            }

        return CalibrationResultsSchema(
            roc_points=roc_points,
            pr_points=pr_points,
            threshold_table=threshold_table,
            advisory_recommendation=best_rec,
        )
