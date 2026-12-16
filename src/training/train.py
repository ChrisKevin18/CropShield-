from collections import Counter
from hashlib import sha256
from pathlib import Path
import os
import shutil

import numpy as np
from sklearn.metrics import f1_score

from config.config import MODELS, REPORTS, SEED, VERSIONS, configure_tensorflow
from config.io import read_json, safe_id, write_json
from src.prediction.confidence_handler import calibrate, image_batch, inspect_ood, validate_ood_separation
from src.training.data import dataset, records_for
from src.training.model_builder import BACKBONES, build_model, compile_model, inference_model, unfreeze


def run_phase(tf, model, folder, train, validation, weights, epochs, rate):
    folder.mkdir(parents=True, exist_ok=True)
    checkpoint = folder / "best.keras"
    summary = folder / "history.json"
    if summary.exists():
        return tf.keras.models.load_model(checkpoint), read_json(summary)
    compile_model(tf, model, rate)
    prior_best = None
    if checkpoint.exists():
        previous = tf.keras.models.load_model(checkpoint)
        prior_best = previous.evaluate(validation, verbose=0, return_dict=True)["loss"]
    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(str(checkpoint), monitor="val_loss", save_best_only=True,
                                           initial_value_threshold=prior_best),
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=5),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", patience=2, factor=0.3, min_lr=1e-7),
        tf.keras.callbacks.CSVLogger(str(folder / "epochs.csv"), append=True),
        tf.keras.callbacks.BackupAndRestore(str(folder / "resume"), delete_checkpoint=False),
    ]
    model.fit(train, validation_data=validation, epochs=epochs, class_weight=weights,
              callbacks=callbacks, shuffle=False, verbose=2)
    if not checkpoint.is_file():
        raise RuntimeError(f"Training did not produce a valid checkpoint in {folder}.")
    import pandas as pd

    history = pd.read_csv(folder / "epochs.csv").drop_duplicates("epoch", keep="last").sort_values("epoch")
    history = {key: [float(value) for value in history[key]] for key in ("accuracy", "loss", "val_accuracy", "val_loss")}
    write_json(summary, history)
    return tf.keras.models.load_model(checkpoint), history


def predict_batches(model, data):
    import tensorflow as tf

    @tf.function(reduce_retracing=True)
    def infer(images):
        return model(images, training=False)

    predictions, embeddings, targets = [], [], []
    for images, labels in data:
        logits, features = infer(images)
        predictions.append(logits.numpy())
        embeddings.append(features.numpy())
        targets.append(labels.numpy())
    return np.concatenate(predictions), np.concatenate(embeddings), np.concatenate(targets)


def save_curves(history, path):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figure, axes = plt.subplots(1, 2, figsize=(11, 4))
    for axis, metric in zip(axes, ("accuracy", "loss")):
        for backbone, stages in history.items():
            for part, line_style in (("", "-"), ("val_", "--")):
                values = [point for stage in stages for point in stage[part + metric]]
                axis.plot(range(1, len(values) + 1), values, line_style,
                          label=f"{backbone} {'validation' if part else 'train'}")
        axis.set(xlabel="Epoch", ylabel=metric.capitalize())
        axis.legend(fontsize=7)
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def train_models(manifest_path, version, scope="unified", batch=16, head_epochs=12, fine_epochs=15,
                 ood_folder=None, min_precision=0.9, min_calibration_samples=8, min_confidence=0.55,
                 group_sampling=False):
    if min(batch, head_epochs, fine_epochs) < 1:
        raise ValueError("Batch size and epoch counts must be positive.")
    version = safe_id(version)
    scope = scope.casefold()
    manifest_path = Path(manifest_path).resolve()
    manifest = read_json(manifest_path)
    labels, training = records_for(manifest, "train", scope)
    _, validation = records_for(manifest, "validation", scope)
    from src.unknown_disease.dataset_expansion import require_current_training_consent

    require_current_training_consent(training)
    # One seeded representative per capture group avoids weighting bursts as independent plants.
    if group_sampling:
        shuffled = np.random.default_rng(SEED).permutation(len(training))
        training = list({training[i]["group"]: training[i] for i in shuffled}.values())
    ood_paths = inspect_ood(ood_folder)
    if ood_folder and not ood_paths:
        raise ValueError("The OOD calibration directory has no quality-passing images.")
    reference = [*manifest["duplicate_reference"], *manifest["records"]]
    ood_signatures = validate_ood_separation(ood_paths, reference, manifest["duplicate_radius"])
    fingerprint = sha256(manifest_path.read_bytes()).hexdigest()
    run = MODELS / "checkpoints" / version
    settings = {"manifest_sha256": fingerprint, "scope": scope, "batch": batch,
                "training_count":len(training),"augmentation_version":3, "group_sampling":group_sampling,
                "head_epochs": head_epochs, "fine_epochs": fine_epochs, "seed": SEED,
                "min_precision": min_precision, "min_calibration_samples": min_calibration_samples,
                "min_confidence": min_confidence,
                "ood_signatures": ood_signatures,
                "ood_images": [sha256(path.read_bytes()).hexdigest() for path in ood_paths]}
    if (run / "settings.json").exists() and read_json(run / "settings.json") != settings:
        raise ValueError("Checkpoint settings changed. Use a new model version.")
    output = VERSIONS / version
    if (output / "model.json").exists():
        raise ValueError("The model version already exists.")
    write_json(run / "settings.json", settings)
    keras_cache = Path(os.environ.setdefault("KERAS_HOME", str(MODELS / ".keras-cache")))
    keras_cache.mkdir(parents=True, exist_ok=True)
    tf = configure_tensorflow()
    tf.keras.utils.set_random_seed(SEED)
    train = dataset(tf, manifest_path, training, labels, batch, shuffle=True)
    scoring_batch = min(batch, 4)
    train_plain = dataset(tf, manifest_path, training, labels, scoring_batch)
    valid = dataset(tf, manifest_path, validation, labels, batch)
    score_valid = dataset(tf, manifest_path, validation, labels, scoring_batch)
    counts = Counter(row["label"] for row in training)
    weights = {i: len(training) / (len(labels) * counts[label]) for i, label in enumerate(labels)}
    scores, histories = {}, {}
    winner = (-1.0, float("-inf"))
    best_checkpoint = None
    history_folder = REPORTS / "runs" / version
    history_folder.mkdir(exist_ok=True, parents=True)
    for name in BACKBONES:
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(SEED)
        folder = run / name
        head_folder, fine_folder = folder / "head", folder / "fine"
        if (head_folder / "history.json").is_file():
            head_history = read_json(head_folder / "history.json")
        else:
            model = build_model(tf, name, len(labels))
            head, head_history = run_phase(tf, model, head_folder, train, valid, weights, head_epochs, 1e-3)
            del model, head
        tf.keras.backend.clear_session()
        if (fine_folder / "history.json").is_file():
            fine_history = read_json(fine_folder / "history.json")
        else:
            head = tf.keras.models.load_model(head_folder / "best.keras", compile=False)
            fine, fine_history = run_phase(tf, unfreeze(tf, head), fine_folder, train, valid, weights, fine_epochs, 1e-5)
            del head, fine
        tf.keras.backend.clear_session()
        stage_scores = {}
        for stage in ("head", "fine"):
            checkpoint = folder / stage / "best.keras"
            candidate = tf.keras.models.load_model(checkpoint, compile=False)
            logits, _, truth = predict_batches(inference_model(tf, candidate), score_valid)
            macro_f1 = float(f1_score(truth, logits.argmax(axis=1), average="macro", zero_division=0))
            losses = tf.nn.sparse_softmax_cross_entropy_with_logits(labels=truth, logits=logits)
            loss = float(tf.reduce_mean(losses))
            stage_scores[stage] = {"validation_macro_f1": macro_f1, "validation_loss": loss,
                                   "parameters": candidate.count_params()}
            if (macro_f1, -loss) > winner:
                winner = macro_f1, -loss
                best_checkpoint = checkpoint
            del candidate
            tf.keras.backend.clear_session()
        scores[name] = stage_scores
        histories[name] = [head_history, fine_history]
        write_json(history_folder / "candidate_scores.json", scores)
        write_json(history_folder / "training_history.json", histories)
    save_curves(histories, history_folder / "learning_curves.png")
    model = tf.keras.models.load_model(best_checkpoint, compile=False)
    inference = inference_model(tf, model)
    _, training_embeddings, training_y = predict_batches(inference, train_plain)
    logits, validation_embeddings, validation_y = predict_batches(inference, score_valid)

    def embed_ood(paths):
        results = [inference(image_batch(paths[start:start + scoring_batch]), training=False)
                   for start in range(0, len(paths), scoring_batch)]
        return tuple(np.concatenate([item[i].numpy() for item in results]) for i in range(2))

    calibration = calibrate(training_embeddings, training_y, logits, validation_embeddings, validation_y,
                            min_precision, min_calibration_samples, min_confidence, ood_paths, embed_ood)
    output.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(best_checkpoint, output / "classifier.keras")
    metadata = {"version": version, "dataset_version": manifest["version"], "architecture": manifest["architecture"],
                "scope": scope, "backbone": best_checkpoint.parent.parent.name, "stage": best_checkpoint.parent.name,
                "expected_crops": sorted({entry["crop"].casefold() for entry in manifest["classes"].values()}),
                "manifest_sha256": fingerprint, "input_size": [224, 224], "input_range": [0, 255],
                "weights": "imagenet", "labels": labels,
                "classes": {key: manifest["classes"][key] for key in labels if key in manifest["classes"]},
                "calibration": calibration, "training_settings": settings, "selection": scores}
    write_json(output / "labels.json", metadata["labels"])
    write_json(output / "model.json", metadata)
    return output
