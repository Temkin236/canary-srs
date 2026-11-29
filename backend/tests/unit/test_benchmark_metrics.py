import pytest

from app.services.benchmark_evaluator import (
    compute_confusion_matrix_metrics,
)
from app.services.calibration import wilson_score_interval


class TestWilsonScoreInterval:
    def test_known_wilson_bounds_perfect_positives(self):
        """Tests Wilson 95% interval for 30/30 successes (reported baseline)."""
        lower, upper = wilson_score_interval(30, 30, confidence=0.95)
        # Expected Wilson interval for 30/30 is approximately [0.8865, 1.0000]
        assert upper == 1.0
        assert 0.88 <= lower <= 0.89
        assert lower == pytest.approx(0.8865, abs=0.002)

    def test_known_wilson_bounds_zero_positives(self):
        """Tests Wilson 95% interval for 0/40 successes (reported baseline FPR)."""
        lower, upper = wilson_score_interval(0, 40, confidence=0.95)
        # Expected Wilson interval for 0/40 is approximately [0.0000, 0.0876]
        assert lower == 0.0
        assert 0.08 <= upper <= 0.09
        assert upper == pytest.approx(0.0876, abs=0.002)

    def test_asymmetric_bounds_near_boundaries(self):
        """Verifies asymmetric Wilson interval near bounds instead of symmetric Wald interval."""
        lower, upper = wilson_score_interval(1, 100, confidence=0.95)
        assert lower > 0.0
        assert upper < 0.10
        # Wilson center is shifted slightly above sample proportion 0.01
        p_hat = 1.0 / 100.0
        assert (lower + upper) / 2.0 > p_hat

    def test_empty_denominator(self):
        """Verifies safe handling of 0 sample size."""
        lower, upper = wilson_score_interval(0, 0, confidence=0.95)
        assert lower == 0.0
        assert upper == 1.0


class TestConfusionMatrixAndMetrics:
    def test_complete_metrics_calculation(self):
        """
        Independently calculated confusion matrix:
        TP=20, FP=5, TN=25, FN=10
        N = 60
        Positives = 30, Negatives = 30
        Accuracy = (20 + 25) / 60 = 45 / 60 = 0.75
        TPR / Recall = 20 / 30 = 0.6667
        FPR = 5 / 30 = 0.1667
        Precision = 20 / 25 = 0.8000
        Specificity = 25 / 30 = 0.8333
        NPV = 25 / 35 = 0.7143
        F1 = 2 * (0.8000 * 0.6667) / (0.8000 + 0.6667) = 0.7273
        """
        metrics = compute_confusion_matrix_metrics(tp=20, fp=5, tn=25, fn=10)

        matrix = metrics["confusion_matrix"]
        assert matrix.true_positives == 20
        assert matrix.false_positives == 5
        assert matrix.true_negatives == 25
        assert matrix.false_negatives == 10
        assert matrix.total_positives == 30
        assert matrix.total_negatives == 30
        assert matrix.total_samples == 60

        assert metrics["accuracy"].value == pytest.approx(0.7500, abs=0.001)
        assert metrics["tpr"].value == pytest.approx(0.6667, abs=0.001)
        assert metrics["recall"].value == pytest.approx(0.6667, abs=0.001)
        assert metrics["fpr"].value == pytest.approx(0.1667, abs=0.001)
        assert metrics["precision"].value == pytest.approx(0.8000, abs=0.001)
        assert metrics["specificity"].value == pytest.approx(0.8333, abs=0.001)
        assert metrics["npv"].value == pytest.approx(0.7143, abs=0.001)
        assert metrics["f1"].value == pytest.approx(0.7273, abs=0.001)

        # Confirm Wilson intervals are populated
        assert metrics["tpr"].ci_lower is not None
        assert metrics["tpr"].ci_upper is not None
        assert metrics["fpr"].ci_lower is not None
        assert metrics["fpr"].ci_upper is not None
        assert metrics["tpr"].ci_lower < metrics["tpr"].value < metrics["tpr"].ci_upper

    def test_undefined_metrics_zero_denominators(self):
        """
        Tests when denominators are zero (e.g. all negatives, zero predicted positives).
        TP=0, FP=0, TN=50, FN=0
        Total positives = 0 -> TPR, Recall, NPV undefined
        Predicted positives = 0 -> Precision undefined
        Must return None (null) and not 0.0 or raise ZeroDivisionError!
        """
        metrics = compute_confusion_matrix_metrics(tp=0, fp=0, tn=50, fn=0)

        assert metrics["accuracy"].value == 1.0
        assert metrics["specificity"].value == 1.0
        assert metrics["fpr"].value == 0.0

        # Undefined metrics represented as None
        assert metrics["tpr"].value is None
        assert metrics["precision"].value is None
        assert metrics["recall"].value is None
        assert metrics["f1"].value is None

        # Verify numerator/denominator are preserved
        assert metrics["precision"].denominator == 0
        assert metrics["tpr"].denominator == 0

    def test_all_positives_dataset(self):
        """
        TP=40, FP=0, TN=0, FN=0
        Total negatives = 0 -> FPR and Specificity are undefined (denominator = 0).
        """
        metrics = compute_confusion_matrix_metrics(tp=40, fp=0, tn=0, fn=0)

        assert metrics["accuracy"].value == 1.0
        assert metrics["tpr"].value == 1.0
        assert metrics["precision"].value == 1.0
        assert metrics["recall"].value == 1.0

        # FPR and Specificity undefined
        assert metrics["fpr"].value is None
        assert metrics["specificity"].value is None
        assert metrics["fpr"].denominator == 0

    def test_empty_dataset_handling(self):
        """All zero counts return safe null representation."""
        metrics = compute_confusion_matrix_metrics(tp=0, fp=0, tn=0, fn=0)
        assert metrics["accuracy"].value is None
        assert metrics["confusion_matrix"].total_samples == 0
