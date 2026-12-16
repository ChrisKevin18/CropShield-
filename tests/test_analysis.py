from copy import deepcopy
from io import BytesIO

import numpy as np
import pytest
from PIL import Image
from config.images import image_quality

from config.images import decode_image
from src.monitoring.crop_monitor import compare_observations
from src.prediction.confidence_handler import assess, calibrate
from src.recommendations.recommendation_engine import RecommendationEngine
from src.severity.severity_estimator import analyze_severity, severity_category


def test_severity_and_quality(photo):
    image, _ = decode_image(photo)
    result = analyze_severity(image)
    assert result["experimental"] is True
    assert result["status"] == "estimated"
    assert 0 < result["affected_area_percent"] < 50
    assert result["affected_pixels"] < result["leaf_pixels"]
    assert severity_category(0) == "Healthy"
    assert severity_category(10.1) == "Low"
    assert severity_category(75.1) == "Severe"
    assert analyze_severity(Image.new("RGB", (200, 200)))["status"] == "unavailable"


def test_jpeg_draft_preserves_original_reported_dimensions():
    buffer = BytesIO()
    Image.new("RGB", (2400, 1200), "green").save(buffer, format="JPEG")
    decoded, fmt = decode_image(buffer.getvalue())
    assert fmt == "JPEG"
    assert decoded.width < 2400
    assert image_quality(decoded)["dimensions"] == [2400, 1200]


def test_mpo_dataset_decodes_primary_frame_without_accepting_upload_mpo():
    primary = Image.new("RGB", (120, 90), "green")
    secondary = Image.new("RGB", (120, 90), "red")
    buffer = BytesIO()
    primary.save(buffer, format="MPO", save_all=True, append_images=[secondary])
    with pytest.raises(ValueError, match="multiple frames"):
        decode_image(buffer.getvalue())
    image, fmt = decode_image(buffer.getvalue(), dataset=True)
    red, green, _ = image.getpixel((60, 45))
    assert fmt == "MPO"
    assert green > red


def test_bright_backdrop_does_not_mark_a_well_exposed_leaf_as_overexposed():
    rgb = np.full((224, 224, 3), 255, dtype=np.uint8)
    rgb[28:193, 98:127] = (62, 150, 43)
    quality = image_quality(Image.fromarray(rgb))
    assert quality["bright_fraction"] > .80
    assert "poor_lighting" not in quality["issues"]
    assert "poor_lighting" in image_quality(Image.new("RGB", (224, 224), "white"))["issues"]


def test_monitoring_uses_capture_and_diagnostic_agreement(photo):
    severity = analyze_severity(decode_image(photo)[0])
    baseline = {"id": "a", "capture": {"leaf_tag": "1", "view": "face_on", "leaf_side": "upper",
                                      "lighting": "indirect_daylight", "distance_cm": 30},
                "prediction": {"status": "identified", "classification": {"label": "example"}, "model_versions": {}},
                "severity": severity}
    later = deepcopy(baseline)
    later["id"] = "b"
    assert compare_observations(baseline, later)["status"] == "Stable"
    later["severity"]["affected_area_percent"] += 10
    assert compare_observations(baseline, later)["status"] == "Worsening"
    later["capture"]["view"] = "oblique"
    assert compare_observations(baseline, later)["status"] == "Not comparable"
    later["capture"]["view"] = "face_on"
    later["prediction"]["status"] = "unknown"
    assert compare_observations(baseline, later)["status"] == "Not comparable"


def test_ood_distance_blocks_high_confidence():
    features = np.repeat(np.eye(2), 8, axis=0)
    labels = np.repeat([0, 1], 8)
    logits = features * 10
    config = calibrate(features, labels, logits, features, labels)
    assert assess([10, 0], [1, 0], config)[2] == "high"
    index, confidence, band, reasons, _ = assess([10, 0], [0, 1], config)
    assert index == 0 and confidence > 0.99 and band == "low"
    assert "out_of_distribution" in reasons
    assert calibrate(features, labels, logits, features, labels, min_samples=100)["high"] > 1


def test_validation_boundary_and_independent_ood_scores():
    from src.prediction.confidence_handler import probabilities
    features = np.repeat(np.eye(2), 8, axis=0)
    labels = np.repeat([0, 1], 8)
    logits = features * 0.6
    config = calibrate(features, labels, logits, features, labels, ood_images=["outside"],
                       embed_images=lambda paths: (np.array([[0.5, 0]]), np.array([[1, 0]])))
    outside, inside = probabilities([[0.5, 0], [0.6, 0]], config["temperature"])[:, 0]
    assert outside < config["high"] < inside
    assert config["validation_accepted"] == 16
    assert assess([0.5, 0], [1, 0], config)[3]


def test_recalibration_preserves_version(tmp_path, monkeypatch):
    from src.training import recalibration
    monkeypatch.setattr(recalibration, "VERSIONS", tmp_path)
    (tmp_path / "existing").mkdir()
    import pytest
    with pytest.raises(ValueError, match="unused destination"):
        recalibration.recalibrate_model(tmp_path / "manifest.json", "old", "existing")


def test_reference_recommendations():
    catalog = RecommendationEngine()
    assert catalog.lookup("Wheat", "Leaf Rust")["sources"]
    assert catalog.lookup("Maize", "Leaf Rust") is None
