import shutil
import tempfile
from hashlib import sha256
from itertools import zip_longest
from pathlib import Path

import numpy as np

from config.config import MODELS, RECOMMENDATIONS, VERSIONS, configure_tensorflow
from config.io import read_json, safe_id, write_json
from src.prediction.confidence_handler import assess
from src.prediction.mobile_predict import lite_interpreter
from src.training.data import dataset, records_for
from src.training.model_builder import inference_model


def export_tflite(manifest_path, version, samples=32):
    if samples < 1:
        raise ValueError("Provide at least one parity sample.")
    version = safe_id(version)
    bundle = VERSIONS / version
    metadata = read_json(bundle / "model.json")
    if sha256(Path(manifest_path).read_bytes()).hexdigest() != metadata["manifest_sha256"]:
        raise ValueError("Export requires the model's original dataset manifest.")
    labels, rows = records_for(read_json(manifest_path), "validation", metadata["scope"])
    groups = [[row for row in rows if row["label"] == label] for label in labels]
    balanced = [row for group in zip_longest(*groups) for row in group if row is not None]
    tf = configure_tensorflow()
    model = inference_model(tf, tf.keras.models.load_model(bundle / "classifier.keras", compile=False))

    def serve(rgb):
        logits, embedding = model(rgb, training=False)
        return {"logits": logits, "embedding": embedding}

    archive = tf.keras.export.ExportArchive()
    archive.track(model)
    archive.add_endpoint("serving_default", serve,
                         input_signature=[tf.TensorSpec([1, 224, 224, 3], tf.float32, name="rgb")])
    with tempfile.TemporaryDirectory() as directory:
        archive.write_out(directory, verbose=False)
        converter = tf.lite.TFLiteConverter.from_saved_model(directory)
        mobile = converter.convert()
    interpreter = lite_interpreter(tf, model_content=mobile)
    runner = interpreter.get_signature_runner("serving_default")
    max_logit_error, max_embedding_error, count = 0.0, 0.0, 0
    for values, _ in dataset(tf, manifest_path, balanced[:samples], metadata["labels"], 1):
        logits, embedding = model(values, training=False)
        lite = runner(rgb=values.numpy())
        logits, embedding = logits.numpy()[0], embedding.numpy()[0]
        lite_logits, lite_embedding = lite["logits"][0], lite["embedding"][0]
        max_logit_error = max(max_logit_error, float(np.max(np.abs(logits - lite_logits))))
        max_embedding_error = max(max_embedding_error, float(np.max(np.abs(embedding - lite_embedding))))
        keras_result = assess(logits, embedding, metadata["calibration"])
        lite_result = assess(lite_logits, lite_embedding, metadata["calibration"])
        if (keras_result[0] != lite_result[0] or bool(keras_result[3]) != bool(lite_result[3])
                or not np.allclose(logits, lite_logits, atol=0.002, rtol=0.001)
                or not np.allclose(embedding, lite_embedding, atol=0.002, rtol=0.001)):
            raise RuntimeError("TensorFlow Lite parity failed.")
        count += 1
    output = MODELS / "tensorflow_lite" / version
    output.mkdir(parents=True, exist_ok=True)
    (output / "classifier.tflite").write_bytes(mobile)
    from config.config import REPORTS, ROOT

    for name in ("model.json", "labels.json", "evaluation.json"):
        if (bundle / name).is_file():
            shutil.copyfile(bundle / name, output / name)
    history = REPORTS / "runs" / version
    for name in ("training_history.json", "candidate_scores.json", "learning_curves.png", "confusion_matrix.png"):
        if (history / name).is_file():
            shutil.copyfile(history / name, output / name)
    shutil.copyfile(RECOMMENDATIONS, output / "disease_recommendations.json")
    shutil.copyfile(ROOT / "src" / "prediction" / "mobile_predict.py", output / "predict_tflite.py")
    for relative in ("config/config.py", "config/images.py", "src/dataset/duplicates.py",
                     "src/prediction/confidence_handler.py", "src/severity/severity_estimator.py",
                     "requirements-mobile.txt"):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    summary = {"version": version, "samples": count, "max_logit_error": max_logit_error,
               "max_embedding_error": max_embedding_error, "all_top_classes_and_acceptance_match": True,
               "mobile_sha256": sha256(mobile).hexdigest(),
               "model_sha256": sha256((bundle / "classifier.keras").read_bytes()).hexdigest()}
    write_json(output / "parity.json", summary)
    return summary
