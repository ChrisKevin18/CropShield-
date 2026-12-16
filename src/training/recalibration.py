"""Recompute a bundle's confidence policy from its original train and validation splits."""
from hashlib import sha256
from pathlib import Path
import shutil

from config.config import VERSIONS, configure_tensorflow
from config.io import read_json, safe_id, write_json
from src.prediction.confidence_handler import calibrate, image_batch, inspect_ood, validate_ood_separation
from src.training.data import dataset, records_for
from src.training.model_builder import inference_model
from src.training.train import predict_batches
from src.unknown_disease.dataset_expansion import require_current_training_consent


def recalibrate_model(manifest_path, source_version, version, batch=4, ood_calibration=None):
    version = safe_id(version)
    destination = VERSIONS / version
    if destination.exists():
        raise ValueError("Choose an unused destination version.")
    bundle = VERSIONS / safe_id(source_version)
    metadata = read_json(bundle / "model.json")
    manifest_path = Path(manifest_path)
    if sha256(manifest_path.read_bytes()).hexdigest() != metadata["manifest_sha256"]:
        raise ValueError("Recalibration requires the model's original immutable manifest.")
    manifest = read_json(manifest_path)
    labels, training_rows = records_for(manifest, "train", metadata["scope"])
    validation_labels, validation_rows = records_for(manifest, "validation", metadata["scope"])
    if labels != metadata["labels"] or validation_labels != labels:
        raise ValueError("Recalibration data labels differ from the trained model.")
    require_current_training_consent(training_rows)
    tf = configure_tensorflow()
    model = inference_model(tf, tf.keras.models.load_model(bundle / "classifier.keras", compile=False))
    _, training_embeddings, training_y = predict_batches(
        model, dataset(tf, manifest_path, training_rows, labels, batch))
    validation_logits, validation_embeddings, validation_y = predict_batches(
        model, dataset(tf, manifest_path, validation_rows, labels, batch))
    ood_paths = inspect_ood(ood_calibration)
    if ood_calibration is not None and not ood_paths:
        raise ValueError("OOD calibration directory has no quality-passing images.")
    reference = [*manifest["duplicate_reference"], *manifest["records"]]
    settings = metadata["training_settings"]
    settings["ood_signatures"] = validate_ood_separation(ood_paths, reference, manifest["duplicate_radius"])
    settings["ood_images"] = [sha256(path.read_bytes()).hexdigest() for path in ood_paths]

    def embed_ood(paths):
        import numpy as np
        raw, embeddings = [], []
        for path in paths:
            logits, feature = model(image_batch([path]), training=False)
            raw.append(logits.numpy()[0])
            embeddings.append(feature.numpy()[0])
        return np.asarray(raw), np.asarray(embeddings)

    prior = metadata["calibration"]
    updated = calibrate(training_embeddings, training_y, validation_logits, validation_embeddings,
                        validation_y, metadata.get("training_settings", {}).get("min_precision", 0.9),
                        metadata.get("training_settings", {}).get("min_calibration_samples", 8),
                        metadata.get("training_settings", {}).get("min_confidence", 0.55), ood_paths,
                        embed_ood if ood_paths else None)
    metadata["calibration"] = updated
    metadata["calibration_revision"] = int(metadata.get("calibration_revision", 0)) + 1
    metadata["calibration_source"] = "original_train_and_validation_splits"
    metadata["version"] = version
    metadata["source_version"] = source_version
    destination.mkdir()
    for name in ("classifier.keras", "labels.json"):
        shutil.copyfile(bundle / name, destination / name)
    write_json(destination / "model.json", metadata)
    return {"version": version, "prior_threshold": prior["high"], "updated_threshold": updated["high"],
            "validation_accepted": updated["validation_accepted"],
            "validation_precision": updated["validation_accepted_precision"],
            "ood_calibration_support": updated["ood_calibration_support"]}
