from copy import deepcopy

import pytest

from config.io import read_json
from src.training.registry import POLICY, verify_evaluation


def test_release_gate_checks_ood_holdout_and_regressions():
    policy = read_json(POLICY)
    label = "fixture label"
    report = {"classification_report": {"macro avg": {"f1-score": .85}, label: {"recall": .85, "support": 18}},
              "accepted_accuracy": .95, "accepted_coverage": .70, "ood_test_samples": 30,
              "ood_test_false_acceptance": 0.03, "labels": [label],
              "test_fingerprint": "in-domain", "ood_test_fingerprint": "other"}
    calibration = {"ood_calibration_support": 25}
    verify_evaluation(report, calibration, policy)
    candidate = deepcopy(report)
    candidate["ood_test_fingerprint"] = "different"
    with pytest.raises(ValueError, match="comparable previous"):
        verify_evaluation(candidate, calibration, policy, report)
    candidate = deepcopy(report)
    candidate["classification_report"][label]["recall"] = .65
    with pytest.raises(ValueError, match="recall regression"):
        verify_evaluation(candidate, calibration, policy, report)
    candidate["ood_test_false_acceptance"] = .99
    with pytest.raises(ValueError, match="OOD false acceptance"):
        verify_evaluation(candidate, calibration, policy)
