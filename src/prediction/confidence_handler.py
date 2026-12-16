from pathlib import Path

import numpy as np

from config.images import decode_image, hashes, image_quality
from config.config import IMAGE_SIZE, NEAR_DISTANCE
from src.dataset.duplicates import HashIndex

UNKNOWN_MESSAGE = ("Sorry, CropShield AI could not confidently identify this crop condition. "
                   "Please capture a clearer image or submit it for expert review.")
FOLLOW_UP = ["crop_type", "symptoms", "duration_days", "spreading", "other_leaves_affected",
             "previous_treatment", "observations", "additional_photograph"]
PHOTO_SUGGESTIONS = ["Capture photographs in natural lighting.", "Avoid blurry images.",
                     "Capture the entire leaf.", "Photograph both sides of the leaf.",
                     "Keep the leaf clearly visible.", "Upload multiple affected leaf photographs."]


def probabilities(logits, temperature):
    values = np.asarray(logits, dtype=np.float64) / temperature
    weights = np.exp(values - values.max(axis=-1, keepdims=True))
    return weights / weights.sum(axis=-1, keepdims=True)


def unit_vectors(values):
    vectors = np.asarray(values, dtype=np.float64)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def calibrate(train_embeddings, train_y, validation_logits, validation_embeddings, validation_y,
              min_precision=0.9, min_samples=8, min_confidence=0.55, ood_images=(), embed_images=None):
    if not 0 < min_precision <= 1 or min_samples < 1 or not 0 < min_confidence <= 1:
        raise ValueError("Invalid calibration settings.")
    train_embeddings, train_y = np.asarray(train_embeddings), np.asarray(train_y)
    validation_y = np.asarray(validation_y)
    classes = validation_logits.shape[1]
    centers = unit_vectors(np.stack([unit_vectors(train_embeddings[train_y == i]).mean(axis=0)
                                    for i in range(classes)]))
    candidates = np.geomspace(0.25, 5, 61)
    temperature = min(candidates, key=lambda t: -np.log(np.maximum(
        probabilities(validation_logits, t)[np.arange(len(validation_y)), validation_y], 1e-12)).mean())
    scores = probabilities(validation_logits, temperature)
    predicted = scores.argmax(axis=1)
    best = scores.max(axis=1)
    margins = best - np.sort(scores, axis=1)[:, -2]
    distance = 1 - np.sum(unit_vectors(validation_embeddings) * centers[predicted], axis=1)
    correct = predicted == validation_y
    limits = []
    for i in range(classes):
        support = distance[(predicted == i) & correct]
        limits.append(float(max(0.005, np.quantile(support, 0.90))) if len(support) >= 3 else -1.0)
    ood_size = 0
    ood_conf = ood_margins = ood_distance = ood_pred = np.array([])
    if ood_images:
        if embed_images is None:
            raise ValueError("OOD calibration requires inference.")
        raw, vectors = embed_images(ood_images)
        ood_scores = probabilities(raw, temperature)
        ood_pred = ood_scores.argmax(axis=1)
        ood_conf = ood_scores.max(axis=1)
        ood_margins = ood_conf - np.sort(ood_scores, axis=1)[:, -2]
        ood_distance = 1 - np.sum(unit_vectors(vectors) * centers[ood_pred], axis=1)
        ood_size = len(ood_images)
    accepted = []
    # Use the midpoint of each interval between validation confidence values.
    # Selecting an observed value itself puts the boundary on a sample, making
    # harmless float32/Keras vs TFLite rounding flip its accept/abstain result.
    observed = np.concatenate((best, ood_conf))
    distinct = np.unique(observed[observed >= min_confidence])
    thresholds = [min_confidence]
    thresholds.extend(float((left + right) / 2) for left, right in zip(distinct[:-1], distinct[1:]))
    for threshold in sorted(set(thresholds)):
        flags = (best >= threshold) & (margins >= 0.15) & (distance <= np.asarray(limits)[predicted])
        outside = ((ood_conf >= threshold) & (ood_margins >= 0.15)
                   & (ood_distance <= np.asarray(limits)[ood_pred.astype(int)]))
        if flags.sum() >= min_samples and correct[flags].mean() >= min_precision and outside.sum() == 0:
            accepted.append((int(flags.sum()), float(threshold), float(correct[flags].mean())))
    coverage_count, high, precision = max(accepted, default=(0, 1.01, None))
    return {"temperature": float(temperature), "high": high, "very_low": 0.35, "min_margin": 0.15,
            "centroids": centers.tolist(), "distance_limits": limits,
            "validation_support": len(validation_y), "validation_accepted": coverage_count,
            "validation_accepted_precision": precision, "ood_calibration_support": ood_size,
            "ood_calibration_accepted": 0 if ood_size else None}


def inspect_ood(folder):
    if folder is None:
        return []
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"OOD image directory is unavailable: {folder}")
    files = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
            image, _ = decode_image(path)
            if not image_quality(image)["issues"]:
                files.append(path)
    return files


def validate_ood_separation(paths, reference, radius=NEAR_DISTANCE):
    index = HashIndex()
    seen = set()
    for item in reference:
        if item["sha256"] not in seen:
            index.add(int(item["phash"], 16), item["sha256"])
            seen.add(item["sha256"])
    samples = []
    for path in paths:
        exact, phash = hashes(path, decode_image(path)[0])
        value = int(phash, 16)
        if exact in seen or next(index.find(value, radius), None) is not None:
            raise ValueError(f"OOD image duplicates a dataset, calibration or test image: {path.name}")
        seen.add(exact)
        index.add(value, exact)
        samples.append({"sha256": exact, "phash": phash})
    return samples


def image_batch(files):
    return np.stack([np.asarray(decode_image(path)[0].resize(IMAGE_SIZE), dtype=np.float32) for path in files])


def assess(logits, embedding, calibration):
    scores = probabilities(logits, calibration["temperature"])
    ranking = np.argsort(scores)[::-1]
    top, runner_up = map(int, ranking[:2])
    confidence = float(scores[top])
    centroid = np.asarray(calibration["centroids"][top])
    distance = float(1 - unit_vectors(embedding) @ centroid)
    reasons = []
    if confidence < calibration["high"]:
        reasons.append("insufficient_confidence")
    if confidence - scores[runner_up] < calibration["min_margin"]:
        reasons.append("small_class_margin")
    if distance > calibration["distance_limits"][top]:
        reasons.append("out_of_distribution")
    band = "high" if not reasons else ("very_low" if confidence < calibration["very_low"] else "low")
    return top, confidence, band, reasons, [{"index": int(i), "confidence": float(scores[i])}
                                           for i in ranking[:3]]
