import logging
from pathlib import Path
from threading import RLock

import numpy as np

from config.config import ACTIVE, IMAGE_SIZE, VERSIONS, configure_tensorflow
from config.images import image_quality
from config.io import read_json, safe_id
from src.prediction.confidence_handler import FOLLOW_UP, PHOTO_SUGGESTIONS, UNKNOWN_MESSAGE, assess
from src.recommendations.recommendation_engine import RecommendationEngine
from src.severity.severity_estimator import analyze_severity


LOGGER = logging.getLogger(__name__)


def unknown(quality, reasons, confidence=None, band="unavailable", versions=None):
    return {"status": "unknown", "classification": None, "confidence": confidence,
            "confidence_band": band, "message": UNKNOWN_MESSAGE, "follow_up_fields": FOLLOW_UP,
            "photo_suggestions": PHOTO_SUGGESTIONS, "reasons": reasons, "quality": quality,
            "model_versions": versions or {}, "symptoms": [], "recommendation": None,
            "next_steps": ["Provide the crop and symptom details for review."]}


class Predictor:
    def __init__(self, active=ACTIVE, versions=VERSIONS, recommendations=None):
        self.active = Path(active)
        self.versions = Path(versions)
        self.recommendations = recommendations or RecommendationEngine()
        self.cache = {}
        self.lock = RLock()

    def registry(self):
        return read_json(self.active) if self.active.is_file() else {}

    def load_model(self, version):
        from src.training.model_builder import inference_model

        with self.lock:
            if version not in self.cache:
                tf = configure_tensorflow()
                directory = self.versions / safe_id(version)
                metadata = read_json(directory / "model.json")
                model = tf.keras.models.load_model(directory / "classifier.keras", compile=False)
                self.cache[version] = (metadata, inference_model(tf, model))
                if len(self.cache) > 12:
                    self.cache.pop(next(iter(self.cache)))
            return self.cache[version]

    def predict(self, image, crop=None):
        quality = image_quality(image)
        try:
            registry = self.registry()
        except (OSError, ValueError):
            LOGGER.exception("Production registry could not be read.")
            return unknown(quality, ["model_not_available"]), {}
        versions, diagnostics = {}, {}
        if quality["issues"]:
            return unknown(quality, quality["issues"]), diagnostics
        if not registry:
            return unknown(quality, ["model_not_available"]), diagnostics
        crop = crop.strip().casefold() if crop else None
        scope_versions = registry["models"]
        architecture = registry["architecture"]
        supported = set(registry["crops"])
        automatic = crop in (None, "auto") and registry.get("selector")
        if crop and not automatic and crop not in supported:
            return unknown(quality, ["unsupported_crop"]), diagnostics
        leaf = analyze_severity(image)
        if leaf["status"] != "estimated" and leaf.get("reason") == "leaf_region_unreliable":
            return unknown(quality, ["leaf_presence_uncertain"]), diagnostics
        values = np.asarray(image.resize(IMAGE_SIZE), dtype=np.float32)[None, ...]

        def predict_scope(scope):
            version = registry["selector"] if automatic and scope == "router" else scope_versions[scope]
            metadata, model = self.load_model(version)
            logits, embedding = model(values, training=False)
            top, score, band, reasons, candidates = assess(logits.numpy()[0], embedding.numpy()[0], metadata["calibration"])
            diagnostics[scope] = [{"label": metadata["labels"][entry["index"]], "confidence": entry["confidence"]}
                                  for entry in candidates]
            versions[scope] = version
            return metadata, metadata["labels"][top], score, band, reasons

        if architecture == "crop_specific" and not crop and not automatic:
            return unknown(quality, ["crop_required"]), diagnostics
        try:
            crop_info = {}
            if automatic:
                _, routed, score, band, reasons = predict_scope("router")
                if reasons or routed not in supported:
                    return {**unknown(quality, ["crop_uncertain"], versions=versions),
                            "crop_confidence": score}, diagnostics
                crop = routed
                crop_info = {"detected_crop": crop, "crop_confidence": score}
            elif architecture == "hierarchical":
                _, routed, score, band, reasons = predict_scope("router")
                if reasons or (crop and crop != routed):
                    return unknown(quality, reasons or ["crop_mismatch"], score,
                                   band if reasons else "low", versions), diagnostics
                crop = routed
            scope = "unified" if architecture == "unified" else crop
            metadata, label, score, band, reasons = predict_scope(scope)
            entry = metadata["classes"][label]
        except (OSError, ValueError, ModuleNotFoundError, RuntimeError, KeyError):
            LOGGER.exception("A configured inference bundle could not be used.")
            return unknown(quality, ["model_not_available"], versions=versions), diagnostics
        if crop and entry["crop"].casefold() != crop:
            reasons.append("crop_mismatch")
        if reasons:
            return {**unknown(quality, reasons, score, band if band != "high" else "low", versions), **crop_info}, diagnostics
        rec = self.recommendations.lookup(entry["crop"], entry["condition"])
        return {**crop_info, "status": "identified", "classification": {"label": label, **entry},
                "confidence": score, "confidence_band": band, "model_versions": versions, "quality": quality,
                "recommendation": rec, "symptoms": rec["symptoms"] if rec else [],
                "next_steps": rec["management"] if rec else ["Continue regular crop monitoring."]}, diagnostics
