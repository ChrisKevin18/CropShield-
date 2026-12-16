from hashlib import sha256
from pathlib import Path
import shutil

from sqlalchemy import select

from config.config import IMAGE_SIZE, PROCESSED, RUNTIME, UPLOAD_FORMATS, VERIFIED
from config.images import decode_image, hashes, image_quality
from config.io import read_json, safe_id, write_json
from database.database import session_factory
from database.models import TrainingLabel, UnknownDiseaseCase, UploadedImage, VerifiedTrainingImage
from src.api.storage import original_path
from src.dataset.duplicates import duplicate_groups
from src.unknown_disease.expert_review import VERIFIED as VERIFIED_STATUS


def expand_dataset(session, base_path, version, upload_dir=RUNTIME / "uploads",
                   processed=PROCESSED, verified=VERIFIED):
    base_path = Path(base_path).resolve()
    version = safe_id(version)
    manifest = read_json(base_path)
    source_version = manifest["version"]
    inherited, withdrawn = [], []
    for row in manifest["records"]:
        if row.get("source") == "verified":
            case = session.get(UnknownDiseaseCase, row["case_id"], with_for_update=True)
            if not eligible_case(case, row["label"]):
                withdrawn.append({"case_id": row["case_id"], "reason": "training consent or verification unavailable"})
                manifest["split_counts"][row["label"]]["train"] -= 1
                continue
        inherited.append(row)
    output = Path(processed).resolve() / version
    original_dir = Path(verified).resolve() / version
    if output.exists() or original_dir.exists() or version == source_version:
        raise ValueError("Choose a fresh dataset version.")
    radius = manifest["duplicate_radius"]
    reference = {row["sha256"]: {"sha256": row["sha256"], "phash": row["phash"]}
                 for row in [*manifest["duplicate_reference"], *manifest["records"]]}
    candidates = session.scalars(select(UnknownDiseaseCase).where(
        UnknownDiseaseCase.status == VERIFIED_STATUS, UnknownDiseaseCase.consent_for_training.is_(True),
        UnknownDiseaseCase.consent_at.is_not(None), UnknownDiseaseCase.training_suitable.is_(True)
    ).order_by(UnknownDiseaseCase.uploaded_at, UnknownDiseaseCase.id).with_for_update())
    by_label = manifest["classes"]
    eligible, excluded = [], []
    for case in candidates:
        destination_label = case.verified_label_id
        if destination_label not in by_label:
            excluded.append({"case_id": case.id, "reason": "label needs an independently curated evaluation split"})
            continue
        row = session.get(UploadedImage, case.image_id)
        try:
            data = original_path(upload_dir, row.path).read_bytes()
            if sha256(data).hexdigest() != row.sha256:
                raise ValueError("Original image integrity check failed.")
            image, fmt = decode_image(data, UPLOAD_FORMATS)
        except (OSError, ValueError) as exc:
            excluded.append({"case_id": case.id, "reason": str(exc)})
            continue
        quality = image_quality(image)
        pixel_hash, phash = hashes(data, image)
        if quality["issues"]:
            excluded.append({"case_id": case.id, "reason": quality["issues"]})
            continue
        eligible.append((case, row.path, row.sha256, {"label": destination_label, "source": "verified",
                         "case_id": case.id, "sha256": pixel_hash, "phash": phash, "quality": quality,
                         "format": fmt, "image": f"images/{pixel_hash}.png", "split": "train"}))
    rows = [candidate[3] for candidate in eligible]
    duplicate_groups([*reference.values(), *rows], radius)
    old_groups = {row["group"] for row in reference.values()}
    group_labels = {}
    for row in rows:
        group_labels.setdefault(row["group"], set()).add(row["label"])
    selected = []
    for candidate in eligible:
        row = candidate[3]
        group = row["group"]
        if group in old_groups:
            excluded.append({"case_id": row["case_id"], "reason": ["duplicate_or_near_duplicate"]})
        elif len(group_labels[group]) > 1:
            excluded.append({"case_id": row["case_id"], "reason": ["duplicate_group_has_conflicting_labels"]})
        else:
            selected.append(candidate)
            old_groups.add(group)
    if not selected and not withdrawn:
        return {"version": None, "added": 0, "skipped": excluded}
    manifest["records"] = inherited
    manifest["duplicate_reference"] = [{"sha256": row["sha256"], "phash": row["phash"]}
                                       for row in [*reference.values(), *rows]]
    output.mkdir(parents=True)
    owns_original_dir = False
    try:
        original_dir.mkdir(parents=True)
        owns_original_dir = True
        (output / "images").mkdir()
        for row in manifest["records"]:
            shutil.copyfile(base_path.parent / row["image"], output / row["image"])
        for case, stored_path, original_hash, row in selected:
            data = original_path(upload_dir, stored_path).read_bytes()
            if sha256(data).hexdigest() != original_hash:
                raise ValueError(f"Case image changed during expansion: {case.id}")
            image, _ = decode_image(data, UPLOAD_FORMATS)
            name = f"{case.id}.{row['format'].lower()}"
            (original_dir / name).write_bytes(data)
            image.resize(IMAGE_SIZE).save(output / row["image"])
            row["processed_sha256"] = sha256((output / row["image"]).read_bytes()).hexdigest()
            manifest["records"].append(row)
            manifest["split_counts"][row["label"]]["train"] += 1
            session.add(VerifiedTrainingImage(case_id=case.id, label_id=row["label"],
                                              dataset_version=version, sha256=row["sha256"],
                                              original_copy=f"{version}/{name}"))
        manifest["version"] = version
        manifest["parent_version"] = source_version
        manifest["expansion_skipped"] = excluded
        manifest["withdrawn"] = withdrawn
        write_json(output / "manifest.json", manifest)
        session.commit()
    except Exception:
        session.rollback()
        shutil.rmtree(output)
        if owns_original_dir:
            shutil.rmtree(original_dir)
        raise
    return {"version": version, "added": len(selected), "skipped": excluded, "withdrawn": withdrawn,
            "manifest": str(output / "manifest.json")}


def eligible_case(case, label):
    return (case is not None and case.consent_for_training and bool(case.consent_at)
            and case.status == VERIFIED_STATUS and case.training_suitable and case.verified_label_id == label)


def require_current_training_consent(records):
    verified_records = [row for row in records if row.get("source") == "verified"]
    if not verified_records:
        return
    with session_factory()() as session:
        for row in verified_records:
            case = session.get(UnknownDiseaseCase, row["case_id"])
            if not eligible_case(case, row.get("verified_label", row["label"])):
                raise ValueError(f"Current training consent or verification is missing for case {row['case_id']}.")


def register_labels(session, manifest_path):
    classes = read_json(manifest_path)["classes"]
    for key, entry in classes.items():
        existing = session.get(TrainingLabel, key)
        if existing is not None and existing.details != entry:
            raise ValueError(f"The registered definition changed for {key}.")
        if existing is None:
            session.add(TrainingLabel(id=key, details=entry))
    session.commit()
    return len(classes)
