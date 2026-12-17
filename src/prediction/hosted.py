from collections import OrderedDict
from hashlib import sha256
import json
import re
from threading import RLock

from config.io import safe_id
from src.prediction.predict import Predictor

MAX_MODEL_BYTES = 110 * 1024 * 1024


class Output:
    def __init__(self, value):
        self.value = value

    def numpy(self):
        return self.value


class HostedPredictor(Predictor):
    """Same CropShield gates and TensorFlow model exports, executed with LiteRT."""

    def __init__(self, objects, release):
        super().__init__()
        self.objects = objects
        self.release = release
        self.manifest = None
        self.cache = OrderedDict()
        self.lock = RLock()

    def registry(self):
        with self.lock:
            if self.manifest is None:
                if not re.fullmatch(r"[a-f0-9]{64}", self.release or ""):
                    raise ValueError("A pinned model release is required.")
                raw = self.objects.get(f"releases/{self.release}/release.json", 2 * 1024 * 1024)
                if sha256(raw).hexdigest() != self.release:
                    raise ValueError("Release checksum mismatch.")
                d = json.loads(raw)
                models = d["models"]
                if (set(models) != {"rice","maize","wheat"} or set(d["crops"]) != set(models)
                        or d["architecture"] != "crop_specific" or not d["selector"]
                        or d.get("local_preview") or d.get("healthy_review")):
                    raise ValueError("Invalid hosted registry.")
                versions = set(models.values()) | {d["selector"]}
                for version in versions:
                    entry = d["artifacts"][safe_id(version)]
                    if not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"]) or entry["metadata"]["version"] != version:
                        raise ValueError("Invalid model metadata.")
                self.manifest = d
            return self.manifest

    def artifact_key(self, version):
        return f"releases/{self.release}/{safe_id(version)}.tflite"

    def check_assets(self):
        d = self.registry()
        for version in set(d["models"].values()) | {d["selector"]}:
            if self.objects.size(self.artifact_key(version)) != d["artifacts"][version]["bytes"]:
                raise OSError("Model asset missing or unexpected size.")
        return d

    def load_model(self, version):
        with self.lock:
            if version not in self.cache:
                from ai_edge_litert.interpreter import Interpreter
                item = self.registry()["artifacts"][version]
                data = self.objects.get(self.artifact_key(version), MAX_MODEL_BYTES)
                if len(data) != item["bytes"] or sha256(data).hexdigest() != item["sha256"]:
                    raise ValueError("Model checksum mismatch.")
                # At most two interpreters and their backing bytes are kept warm.
                if len(self.cache) >= 2:
                    self.cache.popitem(last=False)
                interpreter = Interpreter(model_content=data, num_threads=1)
                runner = interpreter.get_signature_runner("serving_default")
                def run(values, training=False):
                    with self.lock:
                        raw = runner(rgb=values)
                        return Output(raw["logits"].copy()), Output(raw["embedding"].copy())
                self.cache[version] = (item["metadata"],run)
            self.cache.move_to_end(version)
            return self.cache[version]

    def predict(self, image, crop=None):
        # Keep the router and crop interpreters from interleaving across requests.
        with self.lock:
            return super().predict(image,crop)
