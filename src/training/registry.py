from hashlib import sha256
from pathlib import Path

from config.config import ACTIVE, MODELS, ROOT, VERSIONS
from config.io import read_json, safe_id, write_json
from database.models import ModelVersion, utc_now
from src.recommendations.recommendation_engine import RecommendationEngine

POLICY = ROOT / "config" / "promotion_policy.json"


def verify_evaluation(report, calibration, policy, previous=None):
    def demand(condition, description):
        if not condition:
            raise ValueError(f"Promotion failed: {description}")

    metrics = report["classification_report"]
    demand(metrics["macro avg"]["f1-score"] >= policy["min_test_macro_f1"], "test macro F1")
    demand(report["accepted_accuracy"] is not None and report["accepted_accuracy"] >= policy["min_accepted_accuracy"],
           "accuracy after abstention")
    demand(report["accepted_coverage"] >= policy["min_accepted_coverage"], "coverage after abstention")
    demand(calibration["ood_calibration_support"] >= policy["min_ood_calibration_samples"], "OOD calibration support")
    demand(report["ood_test_samples"] >= policy["min_ood_test_samples"]
           and report["ood_test_false_acceptance"] is not None
           and report["ood_test_false_acceptance"] <= policy["max_ood_false_acceptance"], "independent OOD false acceptance")
    for label in report["labels"]:
        demand(metrics[label]["support"] >= policy["min_test_class_samples"], f"test support for {label}")
        demand(metrics[label]["recall"] >= policy["min_test_class_recall"], f"test recall for {label}")
    if previous is None:
        return
    for fingerprint in ("test_fingerprint", "ood_test_fingerprint"):
        demand(report[fingerprint] == previous[fingerprint], f"comparable previous {fingerprint}")
    previous_metrics = previous["classification_report"]
    demand(set(report["labels"]) == set(previous["labels"]), "comparable processed class taxonomy")
    demand(metrics["macro avg"]["f1-score"] >= previous_metrics["macro avg"]["f1-score"] - policy["max_macro_f1_regression"],
           "macro F1 regression")
    for label in report["labels"]:
        demand(metrics[label]["recall"] >= previous_metrics[label]["recall"] - policy["max_class_recall_regression"],
               f"recall regression for {label}")
    for field in ("accepted_accuracy", "accepted_coverage"):
        demand(report[field] >= previous[field] - policy[f"max_{field}_regression"], f"{field} regression")
    demand(report["ood_test_false_acceptance"] <= previous["ood_test_false_acceptance"]
           + policy["max_ood_false_acceptance_regression"], "OOD false acceptance regression")


def register_model(session, version, versions=VERSIONS):
    directory = versions / safe_id(version)
    metadata = read_json(directory / "model.json")
    report = read_json(directory / "evaluation.json")
    if (report["version"] != version or metadata["version"] != version or report["labels"] != metadata["labels"]
            or report["scope"] != metadata["scope"] or report["manifest_sha256"] != metadata["manifest_sha256"]):
        raise ValueError("Mismatched evaluation or model metadata.")
    if sha256((directory / "classifier.keras").read_bytes()).hexdigest() != report["model_sha256"]:
        raise ValueError("The evaluated Keras model has changed.")
    existing = session.get(ModelVersion, version)
    if existing is None:
        session.add(ModelVersion(id=version, dataset_version=metadata["dataset_version"], scope=metadata["scope"],
                                 backbone=metadata["backbone"], evaluation=report))
    elif existing.evaluation != report:
        raise ValueError("A registered version is immutable. Choose a new model version.")
    return metadata, report


def promote(session, model_ids, policy_path=POLICY, active=ACTIVE, versions=VERSIONS,
            mobile_dir=MODELS / "tensorflow_lite", recommendations=None):
    policy = read_json(policy_path)
    for key, value in policy.items():
        if not isinstance(value, (float, int)) or value < 0 or (not key.endswith("samples") and value > 1):
            raise ValueError(f"Invalid promotion policy value for {key}.")
    active = Path(active)
    active.parent.mkdir(parents=True, exist_ok=True)
    lock = active.with_suffix(".lock")
    try:
        handle = lock.open("x")
    except FileExistsError as exc:
        raise ValueError("Another promotion is running or a stale promotion lock needs review.") from exc
    try:
        with handle:
            handle.write(utc_now())
        return _promote_locked(session, model_ids, policy, active, versions, mobile_dir,
                               recommendations or RecommendationEngine())
    finally:
        lock.unlink()


def _promote_locked(session, model_ids, policy, active, versions, mobile_dir, recommendations):
    current = read_json(active) if active.is_file() else {}
    scopes, crops, architectures, fingerprints = {}, set(), set(), set()
    bundles = {}
    for version in model_ids:
        metadata, report = register_model(session, version, versions)
        scope = metadata["scope"]
        if scope in scopes:
            raise ValueError(f"More than one candidate for scope {scope}.")
        previous_version = current.get("models", {}).get(scope)
        previous = read_json(versions / previous_version / "evaluation.json") if previous_version else None
        verify_evaluation(report, metadata["calibration"], policy, previous)
        mobile = mobile_dir / version
        parity = read_json(mobile / "parity.json")
        if (not parity["all_top_classes_and_acceptance_match"] or parity["samples"] < 1
                or parity["model_sha256"] != report["model_sha256"]
                or sha256((mobile / "classifier.tflite").read_bytes()).hexdigest() != parity["mobile_sha256"]):
            raise ValueError("Mobile parity or artifact integrity check failed.")
        missing = recommendations.missing(metadata["classes"])
        if missing:
            raise ValueError("Missing sourced recommendations: " + ", ".join(missing))
        crops.update(item["crop"].casefold() for item in metadata["classes"].values())
        scopes[scope] = version
        bundles[scope] = metadata
        architectures.add(metadata["architecture"])
        fingerprints.add(metadata["manifest_sha256"])
    if any(set(metadata["expected_crops"]) != crops for metadata in bundles.values()):
        raise ValueError("The release does not include all crops in the training manifest.")
    if len(architectures) != 1 or len(fingerprints) != 1:
        raise ValueError("Promote one complete set trained on the same dataset manifest.")
    architecture = architectures.pop()
    expected = {"unified"} if architecture == "unified" else set(crops)
    if architecture == "hierarchical":
        expected.add("router")
        if set(bundles.get("router", {}).get("labels", [])) != crops:
            raise ValueError("The router must cover every crop scope.")
    if set(scopes) != expected or not crops:
        raise ValueError("The release must include every required scope.")
    if current and (set(current["models"]) != set(scopes) or current["architecture"] != architecture):
        raise ValueError("Architecture changes require a separately benchmarked initial release registry.")
    registry = {"architecture": architecture, "models": scopes, "crops": sorted(crops),
                "promoted_at": utc_now()}
    session.commit()
    write_json(active, registry)
    return registry
