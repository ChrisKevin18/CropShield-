"""Run a single exported CropShield model bundle."""

import argparse
import json
from pathlib import Path

import numpy as np

from config.config import IMAGE_SIZE, UPLOAD_FORMATS, configure_tensorflow
from config.images import decode_image, image_quality
from src.prediction.confidence_handler import UNKNOWN_MESSAGE, assess
from src.severity.severity_estimator import analyze_severity


def lite_interpreter(tf=None, **kwargs):
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:
        tf = tf or configure_tensorflow()
        Interpreter = getattr(tf.lite, 'Interpreter', None)
        if Interpreter is None:
            raise RuntimeError('Install the ai-edge-litert interpreter for this Python platform.') from None
    return Interpreter(**kwargs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    metadata = json.loads((args.bundle / "model.json").read_text(encoding="utf-8"))
    image, _ = decode_image(args.image, UPLOAD_FORMATS)
    quality = image_quality(image)
    if quality["issues"]:
        print(json.dumps({"status": "unknown", "message": UNKNOWN_MESSAGE, "reasons": quality["issues"]}))
        return
    if analyze_severity(image).get("reason") == "leaf_region_unreliable":
        print(json.dumps({"status": "unknown", "message": UNKNOWN_MESSAGE, "reasons": ["leaf_presence_uncertain"]}))
        return
    interpreter = lite_interpreter(model_path=str(args.bundle / "classifier.tflite"))
    rgb = np.asarray(image.resize(IMAGE_SIZE), dtype=np.float32)[None, ...]
    raw = interpreter.get_signature_runner("serving_default")(rgb=rgb)
    top, score, band, reasons, _ = assess(raw["logits"][0], raw["embedding"][0], metadata["calibration"])
    if reasons:
        result = {"status": "unknown", "message": UNKNOWN_MESSAGE, "confidence": score, "reasons": reasons}
    else:
        label = metadata["labels"][top]
        result = {"status": "identified", "confidence": score, "confidence_band": band,
                  "classification": metadata["classes"].get(label, {"crop": label})}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
