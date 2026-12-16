from hashlib import sha256
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score

from config.config import REPORTS, VERSIONS, configure_tensorflow
from config.io import read_json, safe_id, write_json
from src.prediction.confidence_handler import assess, image_batch, inspect_ood, probabilities, validate_ood_separation
from src.training.data import dataset, records_for
from src.training.model_builder import inference_model
from src.training.train import predict_batches


def calibration_metrics(logits, truth, temperature, bins=10):
    if bins < 1 or not np.isfinite(temperature) or temperature <= 0:
        raise ValueError("Calibration metric bins and temperature must be positive.")
    logits = np.asarray(logits, dtype=np.float64)
    truth = np.asarray(truth, dtype=int)
    if logits.ndim != 2 or len(logits) != len(truth) or not len(truth):
        raise ValueError("Calibration metrics require matching, non-empty logits and labels.")
    scores = probabilities(logits, temperature)
    if np.any(truth < 0) or np.any(truth >= scores.shape[1]):
        raise ValueError("Calibration labels fall outside the logit classes.")
    confidence = scores.max(axis=1)
    correct = scores.argmax(axis=1) == truth
    assignments = np.minimum((confidence * bins).astype(int), bins - 1)
    ece = 0.0
    for index in range(bins):
        selected = assignments == index
        if selected.any():
            ece += float(selected.mean()) * abs(float(correct[selected].mean() - confidence[selected].mean()))
    targets = np.eye(scores.shape[1])[truth]
    brier = float(np.mean(np.square(scores - targets).sum(axis=1)))
    nll = float(-np.log(np.maximum(scores[np.arange(len(truth)), truth], 1e-12)).mean())
    return {
        "temperature": float(temperature),
        "expected_calibration_error": float(ece),
        "brier_score": brier,
        "negative_log_likelihood": nll,
        "bins": bins,
        "samples": len(truth),
    }


def evaluate_model(manifest_path, version, batch=16, ood_test=None):
    version = safe_id(version)
    output = VERSIONS / version
    metadata = read_json(output / "model.json")
    if sha256(Path(manifest_path).read_bytes()).hexdigest() != metadata["manifest_sha256"]:
        raise ValueError("Evaluation requires the same immutable dataset manifest used for training.")
    manifest = read_json(manifest_path)
    labels, records = records_for(manifest, "test", metadata["scope"])
    if labels != metadata["labels"]:
        raise ValueError("Test classes do not match model classes.")
    tf = configure_tensorflow()
    inference = inference_model(tf, tf.keras.models.load_model(output / "classifier.keras", compile=False))
    from time import perf_counter
    batches = dataset(tf, manifest_path, records, labels, batch)
    inference(next(iter(batches))[0], training=False)
    start = perf_counter()
    logits, embeddings, truth = predict_batches(inference, batches)
    milliseconds = 1000*(perf_counter()-start)/len(records)
    predicted = logits.argmax(axis=1)
    indexes = list(range(len(labels)))
    report = classification_report(truth, predicted, labels=indexes, target_names=labels,
                                   output_dict=True, zero_division=0)
    matrix = confusion_matrix(truth, predicted, labels=indexes)
    assessments = [assess(logit, embedding, metadata["calibration"]) for logit, embedding in zip(logits, embeddings)]
    accepted = np.array([not result[3] for result in assessments])
    test_keys = sorted((row["sha256"], row.get("processed_sha256"), row["label"]) for row in records)
    paths = inspect_ood(ood_test)
    if ood_test and not paths:
        raise ValueError("The OOD test directory has no quality-passing images.")
    ood_hashes = sorted(sha256(path.read_bytes()).hexdigest() for path in paths)
    reference = [*manifest["duplicate_reference"], *manifest["records"],
                 *metadata["training_settings"]["ood_signatures"]]
    validate_ood_separation(paths, reference, manifest["duplicate_radius"])
    ood_accepts = 0
    for offset in range(0, len(paths), batch):
        raw, feature = inference(image_batch(paths[offset:offset + batch]), training=False)
        ood_accepts += sum(not assess(x, y, metadata["calibration"])[3] for x, y in zip(raw.numpy(), feature.numpy()))
    per_class = {label: {"total": int((truth == i).sum()), "accepted": int(((truth == i) & accepted).sum()),
                         "correct_accepted": int(((truth == i) & (predicted == i) & accepted).sum())}
                 for i, label in enumerate(labels)}
    summary = {"version": version, "scope": metadata["scope"], "labels": labels,
               "per_class_abstention": per_class,
               "test_fingerprint": sha256(repr(test_keys).encode()).hexdigest(),
               "manifest_sha256": metadata["manifest_sha256"], "observations": len(records),
               "model_sha256": sha256((output / "classifier.keras").read_bytes()).hexdigest(),
               "accuracy": float(accuracy_score(truth, predicted)), "classification_report": report,
               "macro_f1": float(f1_score(truth, predicted, average="macro", zero_division=0)),
               "balanced_accuracy": float(balanced_accuracy_score(truth, predicted)),
               "confidence_calibration": calibration_metrics(
                   logits, truth, metadata["calibration"]["temperature"]),
               "confusion_matrix": matrix.tolist(), "accepted": int(accepted.sum()),
               "accepted_coverage": float(accepted.mean()),
               "accepted_accuracy": float((truth[accepted] == predicted[accepted]).mean()) if accepted.any() else None,
               "ood_test_fingerprint": sha256(repr(ood_hashes).encode()).hexdigest() if paths else None,
               "ood_test_samples": len(paths), "ood_test_false_acceptance": ood_accepts / len(paths) if paths else None}
    summary.update(batch_ms_per_image=milliseconds, batch=batch,
                   bytes=(output/"classifier.keras").stat().st_size, rejection=float(1-accepted.mean()))
    for i,label in enumerate(labels):
        if label.endswith("::healthy"):
            for key,mask in [("false_healthy",(truth!=i)&(predicted==i)),
                             ("false_disease",(truth==i)&(predicted!=i))]:
                summary[key]=int(mask.sum())
                summary["accepted_"+key]=int((mask&accepted).sum())
    report_folder = REPORTS / "runs" / version
    write_json(report_folder / "evaluation.json", summary)
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay

    size = max(6, min(25, len(labels) * 0.8))
    figure, axis = plt.subplots(figsize=(size, size))
    ConfusionMatrixDisplay(matrix, display_labels=labels).plot(ax=axis, xticks_rotation=90, colorbar=False)
    figure.tight_layout()
    figure.savefig(report_folder / "confusion_matrix.png")
    plt.close(figure)
    write_json(output / "evaluation.json", summary)
    return summary
