import numpy as np
import pytest

from src.training.evaluate import calibration_metrics


def test_calibration_metrics_report_reliability_and_probability_scores():
    logits = np.log(np.array([[0.8, 0.2], [0.2, 0.8]]))
    metrics = calibration_metrics(logits, np.array([0, 1]), temperature=1)
    assert metrics["expected_calibration_error"] == pytest.approx(0.2)
    assert metrics["brier_score"] == pytest.approx(0.08)
    assert metrics["negative_log_likelihood"] == pytest.approx(-np.log(0.8))
    assert metrics["samples"] == 2


def test_calibration_metrics_flag_confident_mistakes():
    logits = np.log(np.array([[0.9, 0.1], [0.1, 0.9]]))
    metrics = calibration_metrics(logits, np.array([1, 0]), temperature=1)
    assert metrics["expected_calibration_error"] == pytest.approx(0.9)
    assert metrics["brier_score"] == pytest.approx(1.62)
    with pytest.raises(ValueError, match="matching, non-empty"):
        calibration_metrics(np.array([[1.0, 0.0]]), np.array([0, 1]), temperature=1)
