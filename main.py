import argparse
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

from config.config import EXTRACTED, RAW, REPORTS, UPLOAD_FORMATS
from config.io import safe_id


def parser():
    cli = argparse.ArgumentParser(description="CropShield AI local dataset, training and service commands.")
    commands = cli.add_subparsers(dest="command", required=True)

    extract = commands.add_parser("extract", help="Extract independent ZIP datasets.")
    extract.add_argument("--archive", action="append", type=Path, default=[])
    extract.add_argument("--raw", type=Path, default=RAW)
    extract.add_argument("--output", type=Path, default=EXTRACTED)

    inventory = commands.add_parser("inventory", help="Inspect the ZIP indexes without extracting them.")
    inventory.add_argument("--raw", type=Path, default=RAW)
    inventory.add_argument("--output", type=Path, default=REPORTS / "dataset-intake.json")

    inspect = commands.add_parser("inspect", help="Audit image folders and generate reports.")
    inspect.add_argument("--extracted", type=Path, default=EXTRACTED)
    inspect.add_argument("--output", type=Path, default=REPORTS / "dataset")
    inspect.add_argument("--radius", type=int, choices=range(0, 17), default=5)
    inspect.add_argument("--reuse", action="store_true", help="Reuse decoded rows from unchanged extracted ZIPs.")

    prepare = commands.add_parser("preprocess", help="Build immutable normalized image splits.")
    prepare.add_argument("--inspection", type=Path, default=REPORTS / "dataset" / "inspection.json")
    prepare.add_argument("--mapping", type=Path, required=True)
    prepare.add_argument("--extracted", type=Path, default=EXTRACTED)
    prepare.add_argument("--version", required=True)

    for name in ("train", "evaluate", "export", "calibrate"):
        phase = commands.add_parser(name)
        phase.add_argument("--manifest", type=Path, required=True)
        phase.add_argument("--version", required=True)
        if name in ("train", "evaluate", "calibrate"):
            phase.add_argument("--batch", type=int, default=16)
        if name == "train":
            phase.add_argument("--scope", default="unified")
            phase.add_argument("--head-epochs", type=int, default=12)
            phase.add_argument("--fine-epochs", type=int, default=15)
            phase.add_argument("--ood-calibration", type=Path)
            phase.add_argument("--min-precision", type=float, default=0.90)
            phase.add_argument("--min-calibration-samples", type=int, default=8)
            phase.add_argument("--min-confidence", type=float, default=0.55)
        elif name == "evaluate":
            phase.add_argument("--ood-test", type=Path)
        elif name == "calibrate":
            phase.add_argument("--source-version", required=True)
            phase.add_argument("--ood-calibration", type=Path)
        else:
            phase.add_argument("--samples", type=int, default=32)

    predict = commands.add_parser("predict")
    predict.add_argument("image", type=Path)
    predict.add_argument("--crop")

    account = commands.add_parser("account", help="Provision or rotate a local API credential.")
    account.add_argument("role", choices=("farmer", "expert"))
    account.add_argument("handle")

    labels = commands.add_parser("register-labels")
    labels.add_argument("--manifest", type=Path, required=True)
    expand = commands.add_parser("expand", help="Build a train-only expansion of a frozen benchmark.")
    expand.add_argument("--manifest", type=Path, required=True)
    expand.add_argument("--version", required=True)
    register = commands.add_parser("register-model")
    register.add_argument("--version", required=True)
    promote = commands.add_parser("promote", help="Explicitly activate a complete evaluated release.")
    promote.add_argument("--version", required=True, action="append")
    promote.add_argument("--policy", type=Path)

    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    return cli


def dispatch(args):
    command = args.command
    if command == "extract":
        from src.dataset.extraction import extract_datasets
        return [str(path) for path in extract_datasets(args.raw, args.output, args.archive)]
    if command == "inventory":
        from src.dataset.archive_inventory import archive_inventory
        report = archive_inventory(args.raw, args.output)
        return {"report": str(args.output), "archives": [
            {key: entry[key] for key in ("archive", "status", "file_entries", "image_extension_entries",
                                         "image_directory_count", "error") if key in entry}
            for entry in report["archives"]]}
    if command == "inspect":
        from src.dataset.inspection import inspect_datasets
        report = inspect_datasets(args.extracted, args.output, args.radius, args.reuse)
        return {"report": str(args.output / "inspection.json"),
                "datasets": [{key: entry[key] for key in ("dataset", "files", "images", "formats",
                                                         "corrupt_or_unsupported_images", "quality_flags")}
                             for entry in report["datasets"]]}
    if command == "preprocess":
        from src.dataset.preprocessing import preprocess
        return {"manifest": str(preprocess(args.inspection, args.mapping, args.version, args.extracted))}
    if command == "train":
        from src.training.train import train_models
        return {"bundle": str(train_models(args.manifest, args.version, args.scope, args.batch, args.head_epochs,
                                          args.fine_epochs, args.ood_calibration, args.min_precision,
                                          args.min_calibration_samples, args.min_confidence))}
    if command == "evaluate":
        from src.training.evaluate import evaluate_model
        return evaluate_model(args.manifest, args.version, args.batch, args.ood_test)
    if command == "export":
        from src.training.export import export_tflite
        return export_tflite(args.manifest, args.version, args.samples)
    if command == "calibrate":
        from src.training.recalibration import recalibrate_model
        return recalibrate_model(args.manifest, args.source_version, args.version, args.batch, args.ood_calibration)
    if command == "predict":
        from config.images import decode_image
        from src.prediction.predict import Predictor
        from src.severity.severity_estimator import analyze_severity
        image, _ = decode_image(args.image, UPLOAD_FORMATS)
        outcome, _ = Predictor().predict(image, args.crop)
        return {"prediction": outcome, "severity": analyze_severity(image)}
    if command == "serve":
        import uvicorn
        uvicorn.run("src.api.main:app", host=args.host, port=args.port)
        return None

    from database.database import initialize, session_factory

    factory = session_factory()
    initialize(factory)
    with factory() as session:
        if command == "account":
            from src.api.auth import provision
            return {"role": args.role, "handle": args.handle, "token": provision(session, safe_id(args.handle), args.role)}
        if command == "register-labels":
            from src.unknown_disease.dataset_expansion import register_labels
            return {"registered": register_labels(session, args.manifest)}
        if command == "expand":
            from src.unknown_disease.dataset_expansion import expand_dataset
            return expand_dataset(session, args.manifest, args.version)
        if command == "register-model":
            from src.training.registry import register_model
            metadata, _ = register_model(session, args.version)
            session.commit()
            return {"registered": metadata["version"]}
        if command == "promote":
            from src.training.registry import POLICY, promote
            return promote(session, args.version, args.policy or POLICY)
    raise ValueError(f"Unknown command {command}")


def main():
    args = parser().parse_args()
    try:
        output = dispatch(args)
        if output is not None:
            print(json.dumps(output, indent=2, ensure_ascii=False))
    except (BadZipFile, OSError, ValueError, ModuleNotFoundError, RuntimeError) as error:
        print(f"CropShield AI: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
