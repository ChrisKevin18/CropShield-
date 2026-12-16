import numpy as np
from PIL import Image
import pytest

from config.io import write_json


@pytest.mark.ml
def test_model_builders_and_tflite_parity(tmp_path, monkeypatch):
    pytest.importorskip("tensorflow")
    from config.config import configure_tensorflow
    from src.training import export
    from src.training.model_builder import BACKBONES, build_model
    from hashlib import sha256

    tf = configure_tensorflow()
    tf.keras.utils.set_random_seed(7)
    from src.training.model_builder import unfreeze

    for backbone in BACKBONES:
        tf.keras.backend.clear_session()
        model = build_model(tf, backbone, 2, weights=None)
        assert model(np.zeros((1, 224, 224, 3)), training=False).shape == (1, 2)
        unfreeze(tf, model)
        assert model.trainable_weights
    tf.keras.backend.clear_session()
    rng = np.random.default_rng(91)
    (tmp_path / "images").mkdir()
    for label in ("a", "b"):
        test_input = rng.integers(15, 210, (224, 224, 3), dtype=np.uint8)
        Image.fromarray(test_input).save(tmp_path / "images" / f"{label}.png")
    manifest = tmp_path / "manifest.json"
    labels = ["a", "b"]
    write_json(manifest, {"architecture": "unified", "classes": {"a": {}, "b": {}}, "records": [
        {"split": "validation", "label": label, "image": f"images/{label}.png"} for label in labels
    ]})
    bundle = tmp_path / "versions" / "fixture"
    bundle.mkdir(parents=True)
    model = build_model(tf, "MobileNetV2", 2, weights=None)
    model.get_layer("logits").bias.assign([1.0, -1.0])
    model.save(bundle / "classifier.keras")
    calibration = {"temperature": 1.0, "high": 1.01, "very_low": 0.35, "min_margin": 0.15,
                   "centroids": [[0.0] * 1280, [0.0] * 1280], "distance_limits": [.1, .1]}
    write_json(bundle / "model.json", {"scope": "unified", "labels": labels, "calibration": calibration,
               "manifest_sha256": sha256(manifest.read_bytes()).hexdigest()})
    write_json(bundle / "labels.json", labels)
    monkeypatch.setattr(export, "VERSIONS", bundle.parent)
    monkeypatch.setattr(export, "MODELS", tmp_path)
    parity = export.export_tflite(manifest, "fixture")
    assert parity["samples"] == 2
    assert parity["all_top_classes_and_acceptance_match"]
    mobile = tmp_path / "tensorflow_lite" / "fixture"
    assert (mobile / "predict_tflite.py").is_file()
    assert (mobile / "src" / "prediction" / "confidence_handler.py").is_file()


@pytest.mark.ml
def test_fit_stages_checkpoint_and_completed_phase_restore(tmp_path):
    pytest.importorskip("tensorflow")
    from config.config import configure_tensorflow
    from src.training.train import run_phase

    tf = configure_tensorflow()
    keras = tf.keras
    inputs = keras.Input((2,))
    outputs = keras.layers.Dense(2)(inputs)
    model = keras.Model(inputs, outputs)
    examples = np.eye(2, dtype=np.float32)
    batch = tf.data.Dataset.from_tensor_slices((examples, np.array([0, 1]))).batch(2)
    trained, history = run_phase(tf, model, tmp_path, batch, batch, {0: 1, 1: 1}, 1, .001)
    assert len(history["accuracy"]) == 1
    assert (tmp_path / "best.keras").is_file()
    reloaded, restored = run_phase(tf, trained, tmp_path, batch, batch, {0: 1, 1: 1}, 1, .001)
    assert restored == history
    assert np.allclose(trained(examples).numpy(), reloaded(examples).numpy())
