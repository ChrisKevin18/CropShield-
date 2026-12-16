"""Second opinion for healthy results and thin leaves, sharing frozen features."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import io
import zipfile
import numpy as np
from config.io import read_json
from src.prediction.confidence_handler import assess


@lru_cache(maxsize=3)
def _head(versions, version):
    import h5py

    bundle = Path(versions) / version
    meta = read_json(bundle / "model.json")
    report = read_json(bundle / "evaluation.json")
    file = bundle / "classifier.keras"
    if sha256(file.read_bytes()).hexdigest() != report["model_sha256"]:
        raise ValueError("Confirmation model has changed")
    # The audited Keras 3 bundles have exactly one Dense layer above global pooling.
    with zipfile.ZipFile(file) as archive:
        with h5py.File(io.BytesIO(archive.read("model.weights.h5"))) as f:
            weights = f["layers/dense/vars/0"][:]
            bias = f["layers/dense/vars/1"][:]
    return meta, weights, bias


def confirmed(versions, version, primary, embedding, label):
    meta, weights, bias = _head(versions, version)
    if (meta["source_version"] != primary["version"] or meta["labels"] != primary["labels"]
            or meta["manifest_sha256"] != primary["manifest_sha256"]):
        raise ValueError("Incompatible confirmation head")
    logits = np.asarray(embedding) @ weights + bias
    top, _, _, reasons, _ = assess(logits, embedding, meta["calibration"])
    return not reasons and meta["labels"][top] == label
