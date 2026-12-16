import numpy as np

from config.images import decode_image
from config.io import write_json
from src.prediction.predict import Predictor


class FixtureOutput:
    def __init__(self, values):
        self.values = np.array([values], dtype=float)

    def numpy(self):
        return self.values


def test_routing_and_public_abstention(tmp_path, photo, monkeypatch):
    registry = tmp_path / "active.json"
    write_json(registry, {"architecture": "crop_specific", "crops": ["wheat"], "models": {"wheat": "fixture"}})
    predictor = Predictor(active=registry)
    image = decode_image(photo)[0]
    assert predictor.predict(image)[0]["reasons"] == ["crop_required"]
    assert predictor.predict(image, crop="Maize")[0]["reasons"] == ["unsupported_crop"]
    metadata = {"labels": ["wheat::leaf rust", "wheat::healthy"],
                "classes": {"wheat::leaf rust": {"crop": "Wheat", "condition": "Leaf Rust", "category": "disease"}},
                "calibration": {"temperature": 1, "min_margin": .15, "high": .8, "very_low": .35,
                                "centroids": [[1, 0], [0, 1]], "distance_limits": [.1, .1]}}
    embedding = [0, 1]

    def fixture_model(values, training):
        assert values.shape == (1, 224, 224, 3)
        return FixtureOutput([12, 0]), FixtureOutput(embedding)

    monkeypatch.setattr(predictor, "load_model", lambda version: (metadata, fixture_model))
    outcome, private = predictor.predict(image, crop="Wheat")
    assert outcome["confidence"] > .9
    assert outcome["classification"] is None and outcome["recommendation"] is None
    assert outcome["reasons"] == ["out_of_distribution"]
    assert private["wheat"][0]["label"] == "wheat::leaf rust"
    embedding[:] = [1, 0]
    outcome, _ = predictor.predict(image, crop="Wheat")
    assert outcome["classification"]["label"] == "wheat::leaf rust"
    assert outcome["recommendation"]["sources"]
