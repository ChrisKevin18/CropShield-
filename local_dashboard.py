"""Run the explicitly selected offline benchmark on loopback only."""
import os
from hashlib import sha256

from config.config import MODELS, RUNTIME, VERSIONS
from config.io import read_json, write_json
from database.database import initialize, session_factory
from src.training.registry import register_model


def prepare(refit=False):
    crops = ("rice", "maize", "wheat")

    def bundle_available(version):
        model = VERSIONS / version
        mobile = MODELS / "tensorflow_lite" / version
        return all((model / name).is_file() for name in ("model.json", "classifier.keras", "evaluation.json")) and all(
            (mobile / name).is_file() for name in ("parity.json", "model.json", "classifier.tflite")
        )

    versions = {}
    for crop in crops:
        candidate = crop + ("-refit-002" if refit or crop in {"rice", "wheat"} else "-cpu-001")
        if not refit and candidate.endswith("-refit-002") and not bundle_available(candidate):
            candidate = crop + "-cpu-001"
        versions[crop] = candidate
    factory = session_factory()
    initialize(factory)
    manifests = set()
    with factory() as session:
        for crop, version in versions.items():
            meta, report = register_model(session, version)
            manifests.add(meta["manifest_sha256"])
            mobile = MODELS / "tensorflow_lite" / version
            parity = read_json(mobile / "parity.json")
            if (meta["scope"] != crop or meta["architecture"] != "crop_specific"
                    or not parity["all_top_classes_and_acceptance_match"] or parity["samples"] < 1
                    or parity["model_sha256"] != report["model_sha256"]
                    or read_json(mobile / "model.json") != meta
                    or sha256((mobile / "classifier.tflite").read_bytes()).hexdigest() != parity["mobile_sha256"]):
                raise ValueError(f"Invalid local bundle for {crop}")
        if len(manifests) != 1:
            raise ValueError("Inconsistent datasets")
        if not refit:
            session.commit()
    path = RUNTIME / ("refit-candidates.json" if refit else "local-candidates.json")
    router = VERSIONS / "crop-router-001"
    router_available = (router / "model.json").exists() and (router / "classifier.keras").exists()
    if router_available and read_json(router / "model.json")["manifest_sha256"] not in manifests:
        raise ValueError("Mismatched router dataset")
    healthy_review = {}
    if not refit:
        healthy_review = {
            crop: crop + "-refit-002"
            for crop, version in versions.items()
            if version != crop + "-refit-002"
            and (VERSIONS / (crop + "-refit-002") / "evaluation.json").is_file()
        }
    write_json(path, {"architecture": "crop_specific", "models": versions,
                      "healthy_review": healthy_review,
                      "selector": router.name if router_available else None,
                      "crops": list(versions), "local_preview": True})
    return path


if __name__ == "__main__":
    import uvicorn
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--refit",action="store_true",help="Preview validation-selected experimental heads")
    args=parser.parse_args()
    os.environ["CROPSHIELD_ACTIVE_REGISTRY"] = str(prepare(args.refit))
    # The configuration module has already loaded. Inject the isolated registry explicitly.
    from src.api.main import create_app
    from src.prediction.predict import Predictor
    predictor = Predictor(active=os.environ["CROPSHIELD_ACTIVE_REGISTRY"])
    uvicorn.run(create_app(predictor=predictor, local_dashboard=True),
                host="127.0.0.1", port=8000, proxy_headers=False)
