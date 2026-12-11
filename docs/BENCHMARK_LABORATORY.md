# Canary SRS 2.0 — Benchmark Laboratory & Detection Calibration

This document details the architecture, statistical methodology, evaluation metrics, calibration workflows, and scientific limitations of the Canary SRS Benchmark Laboratory.

---

## 1. Core Philosophical Invariants

1. **Evidence, Not Verdict**: Canary never claims a benchmark finding proves AI authorship, fraud, or cheating. Benchmark metrics quantify the operational characteristics of deterministic heuristic detectors against labeled datasets.
2. **Deterministic Offline Capability**: Synthetic benchmark generation, ground-truth validation, and statistical evaluations run 100% offline without external AI services or cloud connectivity.
3. **Strict Ground-Truth Isolation**: Ground-truth labels (`is_contaminated`, `ground_truth_label`) are strictly isolated from the detection engine during evaluation. The detector processes only the raw fields (`task_id`, `worker_id`, `prompt`, `answer`, `submitted_at`, `seconds_spent`), eliminating data leakage.
4. **Transparent Statistical Representation**: Undefined metrics resulting from zero denominators are represented as `null` or `N/A`, never fabricated as `0.0%`. Sample counts, numerators, and denominators are displayed alongside percentage metrics.
5. **Advisory Calibration**: Threshold sweeps and operating recommendations are strictly advisory for human dataset stewards. Production thresholds are never modified automatically.

---

## 2. Statistical Metrics & Mathematical Methodology

### 2.1 Confusion Matrix

For a binary classification task evaluating whether an answer exhibits evidence of contamination:

| | Ground Truth: Contaminated ($P$) | Ground Truth: Clean ($N$) |
|---|---|---|
| **Predicted: Flagged ($\hat{P}$)** | **True Positive ($TP$)** | **False Positive ($FP$)** |
| **Predicted: Unflagged ($\hat{N}$)** | **False Negative ($FN$)** | **True Negative ($TN$)** |

- Total Actual Positives: $P = TP + FN$
- Total Actual Negatives: $N = FP + TN$
- Total Samples: $S = TP + FP + TN + FN$

### 2.2 Calculated Metrics

- **Accuracy**: $(TP + TN) / S$
- **Precision (Positive Predictive Value, PPV)**: $TP / (TP + FP)$ (or `null` if $TP + FP = 0$)
- **Recall (True Positive Rate, TPR / Sensitivity)**: $TP / (TP + FN)$ (or `null` if $P = 0$)
- **Specificity (True Negative Rate, TNR)**: $TN / (TN + FP)$ (or `null` if $N = 0$)
- **False Positive Rate (FPR / Fall-out)**: $FP / (FP + TN)$ (or `null` if $N = 0$)
- **Negative Predictive Value (NPV)**: $TN / (TN + FN)$ (or `null` if $TN + FN = 0$)
- **F1 Score**: $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ (or `null` if $\text{Precision} + \text{Recall} = 0$)

### 2.3 Wilson Score 95% Confidence Intervals

For any observed proportion $\hat{p} = \frac{x}{n}$ across sample denominator $n$, standard normal approximations fail significantly near boundary probabilities ($\hat{p} \approx 0$ or $\hat{p} \approx 1$) or with small sample sizes ($n < 30$). Canary employs the exact asymmetric Wilson score interval with critical value $z \approx 1.959963984540054$ for 95% confidence level:

$$\text{Center} = \frac{\hat{p} + \frac{z^2}{2n}}{1 + \frac{z^2}{n}}$$

$$\text{Half-Width} = \frac{z}{1 + \frac{z^2}{n}} \sqrt{\frac{\hat{p}(1 - \hat{p})}{n} + \frac{z^2}{4n^2}}$$

$$\text{CI} = \left[ \max\left(0, \text{Center} - \text{Half-Width}\right), \; \min\left(1, \text{Center} + \text{Half-Width}\right) \right]$$

#### Statistical Denominator Rule for False Positive Rate:
The Wilson interval for False Positive Rate is strictly computed over actual ground-truth negatives ($n = FP + TN$), not the total dataset size ($S$). Dividing false positives by the total dataset size produces an uncalibrated, artificially deflated interval that misrepresents classifier fall-out.

---

## 3. Independent Per-Detector Evaluation & Applicability Denominators

Canary evaluates each of its four detection checks independently, enforcing strict applicability criteria to prevent false negatives from unapplicable scenarios:

| Detector Check | Detection Principle | Applicability Denominator Rule |
|---|---|---|
| **Hidden Canary Marker Detection** | Identifies exact canary tokens, zero-width spaces, and bounded Levenshtein typo markers. | Evaluates records with associated canary markers or marker task definitions. |
| **AI Reference & Peer Similarity** | Evaluates TF-IDF lexical similarity against pre-computed AI baselines and peer distributions. | Evaluates tasks with available reference answers and peer group size $n \ge 5$. |
| **Cross-Worker Duplicate Clustering** | Clusters identical and near-duplicate text submissions across different worker IDs. | Evaluates tasks with submissions from at least 2 distinct workers ($n \ge 2$). |
| **Typing Velocity Plausibility** | Analyzes reading/typing speeds based on character length and `seconds_spent`. | Strictly evaluates records with recorded positive duration (`seconds_spent > 0`). Records without timestamps are excluded from the velocity denominator. |

---

## 4. Deterministic Synthetic Benchmark Generator

The synthetic benchmark engine (`SyntheticBenchmarkGenerator`) produces reproducible evaluation datasets across diverse domains (astronomy, biochemistry, distributed systems, constitutional law) using deterministic random seeds (`random.Random(seed)`).

### Contamination & Negative Control Scenarios

1. **Clean Human Baseline**: Coherent, domain-accurate text without markers, duplicates, or timing anomalies.
2. **Exact Canary Marker Contamination**: Text embedded with exact alphanumeric canary strings (`CANARY_MARKER_*`).
3. **Partially Removed Markers**: Partial token remnants resulting from incomplete worker editing.
4. **Typo / Zero-Width Markers**: Markers containing bounded character typos (Levenshtein distance $\le 2$) or invisible zero-width unicode spaces (`\u200b`, `\u200c`, `\u200d`, `\ufeff`).
5. **Cross-Worker Exact Duplicates**: Identical answers submitted by multiple distinct worker IDs on the same task.
6. **Near-Duplicate Submissions**: Near-identical answers featuring cosmetic edits, reworded adjectives, or reordered sentences.
7. **High Lexical Similarity**: Answers sharing significant n-gram overlap with AI reference baselines.
8. **Shared Domain Terminology (Hard Negative Control)**: Clean answers utilizing dense technical vocabulary (e.g. *mitochondrial oxidative phosphorylation*, *Byzantine fault tolerance*) that must NOT trigger false positive contamination alerts.
9. **Typing Velocity Anomalies**: Realistic answers submitted in impossibly brief durations (e.g. 500 characters in 2 seconds, equivalent to >1500 WPM).
10. **Missing Timestamp Scenarios**: Submissions with `seconds_spent = null` to verify graceful detector skip behavior.
11. **Mixed Evidence Scenarios**: Complex records exhibiting multiple concurrent evidence signals (e.g. near-duplicate text with high velocity).

---

## 5. Ground-Truth Dataset Schema & Upload Validation

Custom benchmark datasets can be uploaded in either CSV or JSONL format.

### Supported Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `record_id` | string | No | Unique record identifier (auto-generated if omitted). |
| `task_id` | string | **Yes** | Identifier grouping submissions for the same prompt. |
| `worker_id` | string | **Yes** | Anonymized identifier for the contributing worker. |
| `prompt` | string | **Yes** | The question or task instruction presented to the worker. |
| `answer` | string | **Yes** | The response text submitted by the worker. |
| `is_contaminated` | boolean / int | **Yes** | Ground-truth flag (`true`, `false`, `1`, `0`). |
| `ground_truth_label` | string | No | Categorical label (`clean`, `marker_contamination`, `duplicate_contamination`, `similarity_contamination`, `velocity_anomaly`, `mixed_evidence`). |
| `expected_marker` | string | No | Expected canary marker token, if seeded for this task. |
| `reference_answer`| string | No | Canonical reference response for similarity evaluation. |
| `submitted_at` | string (ISO-8601)| No | Timestamp when the answer was submitted. |
| `seconds_spent` | float / int | No | Time taken by worker in seconds. |

### Validation & Security Defenses

- **Row-Level Error Reporting**: Detailed error diagnostics reporting row index, offending field, and expected format.
- **CSV Formula Injection Mitigation**: All exported CSV files escape risky leading characters (`=`, `+`, `-`, `@`, `\t`, `\r`) with single quotes (`'`) to neutralize DDE / formula execution vulnerabilities in spreadsheet processors.
- **Max Upload Limit**: 10 MB per file, maximum 10,000 records.

---

## 6. Threshold Calibration Laboratory

Reviewers can interactively simulate and calibrate detection sensitivity across operating points:

- **High Evidence Threshold**: Conservative operating point requiring strong evidence (e.g. multiple concurrent checks or exact marker hits). Prioritizes near-zero false positive rates.
- **Medium Evidence Threshold**: Balanced standard operating point maximizing F1 score while limiting false alarms on shared domain text.
- **Low Evidence Threshold**: High-sensitivity screening operating point capturing borderline and near-duplicate variations at the cost of elevated false positive rates.

### Visualizations & Curves

- **ROC Curve (Receiver Operating Characteristic)**: Plots True Positive Rate (Sensitivity) vs. False Positive Rate across threshold configurations.
- **Precision-Recall (PR) Curve**: Plots Precision (PPV) vs. Recall (Sensitivity), illuminating classifier behavior under class imbalance.
- **Advisory Recommendation**: Automatically identifies the optimal F1 operating point while explicitly stating that production thresholds remain under human control.

---

## 7. Known Limitations & Scientific Disclaimers

1. **Synthetic Benchmarks vs. Real-World Performance**: High performance on synthetic test suites demonstrates algorithmic correctness against controlled variations, but does not guarantee identical accuracy on unconstrained human datasets where workers employ novel obfuscation techniques.
2. **Non-Calibrated Probabilities**: Canary evidence scores represent deterministic heuristic aggregations, not calibrated posterior probabilities of AI generation. Canary never generates a pseudo-scientific "94% probability of AI" claim.
3. **Domain Terminology Sensitivity**: High-density technical jargon can increase lexical similarity metrics. Reviewers should always consult the independent per-detector breakdown rather than relying solely on combined scores.
