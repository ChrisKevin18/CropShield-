import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from config.config import EXTRACTED, IMAGE_SIZE, PROCESSED, SEED
from config.images import EXPOSURE_METHOD, content_digest, decode_image, image_quality
from config.io import read_json, safe_id, write_json

CATEGORIES = {"healthy", "disease", "pest", "nutrient_deficiency"}
FRACTIONS = {"train": 0.70, "validation": 0.15, "test": 0.15}


def class_id(crop, condition):
    return f"{crop.strip().casefold()}::{condition.strip().casefold()}"


def group_splits(groups, seed=SEED):
    if len(groups) < 3:
        raise ValueError("A class needs at least three independent image groups for train, validation and test.")
    rng = np.random.default_rng(seed)
    keys = sorted(groups)
    rng.shuffle(keys)
    keys.sort(key=lambda key: len(groups[key]), reverse=True)
    total = sum(len(group) for group in groups.values())
    counts = dict.fromkeys(FRACTIONS, 0)
    assignments = {}
    for position, key in enumerate(keys):
        size = len(groups[key])
        empty = [part for part, count in counts.items() if count == 0]
        choices = empty if len(keys) - position == len(empty) else FRACTIONS
        part = min(choices, key=lambda p: (
            (counts[p] + size - total * FRACTIONS[p]) ** 2
            - (counts[p] - total * FRACTIONS[p]) ** 2
        ))
        assignments[key] = part
        counts[part] += size
    return assignments


def preprocess(inspection_path, mapping_path, version, extracted=EXTRACTED, processed=PROCESSED):
    inspection, mapping = read_json(inspection_path), read_json(mapping_path)
    if mapping.get("architecture") not in {"unified", "crop_specific", "hierarchical"} or not mapping.get("rationale", "").strip():
        raise ValueError("Complete the architecture decision and rationale after inspecting the archives.")
    path_rules = {(rule["dataset"], rule["path"]): rule for rule in mapping.get("paths", [])}
    if len(path_rules) != len(mapping.get("paths", [])):
        raise ValueError("Duplicate per-image mapping.")
    unknown_paths = set(path_rules) - {(row["dataset"], row["path"]) for row in inspection["images"]}
    if unknown_paths:
        raise ValueError(f"Mapped paths were absent from inspection: {sorted(unknown_paths)[:5]}.")
    rules = {(rule["dataset"], rule["folder"]): rule for rule in mapping["folders"]}
    if len(rules) != len(mapping["folders"]):
        raise ValueError("Duplicate folder mapping.")
    output = Path(processed) / safe_id(version)
    if (output / "manifest.json").exists():
        raise ValueError(f"Dataset version already exists: {version}")
    groups, excluded, classes = defaultdict(list), list(inspection["excluded_images"]), {}
    for row in inspection["images"]:
        key = row["dataset"], row["folder"]
        rule = path_rules.get((row["dataset"], row["path"]), rules.get(key))
        if rule is None:
            raise ValueError(f"Review the folder mapping for {key}.")
        if rule.get("exclude_reason"):
            excluded.append({**row, "reason": rule["exclude_reason"]})
            continue
        quality = row["quality"]
        if "poor_lighting" in quality["issues"] and quality.get("method") != EXPOSURE_METHOD:
            path = Path(extracted) / row["dataset"] / row["path"]
            image, _ = decode_image(path, dataset=True)
            if content_digest(path) != row["sha256"]:
                raise ValueError(f"Image changed since inspection: {row['path']}")
            row = {**row, "quality": image_quality(image)}
        if row["quality"]["issues"]:
            excluded.append({**row, "reason": ", ".join(row["quality"]["issues"])})
            continue
        crop, condition, category = (rule[n].strip() for n in ("crop", "condition", "category"))
        if not crop or not condition or category not in CATEGORIES or "::" in crop or "::" in condition:
            raise ValueError(f"Invalid class mapping for {key}.")
        label = class_id(crop, condition)
        details = {"crop": crop, "condition": condition, "category": category}
        if label in classes and classes[label] != details:
            raise ValueError(f"Conflicting definitions of {label}.")
        classes[label] = details
        groups[row["group"]].append({**row, "label": label})

    usable = defaultdict(dict)
    for key, group in groups.items():
        if len({row["label"] for row in group}) > 1:
            excluded.extend({**row, "reason": "duplicate group has conflicting canonical labels"} for row in group)
            continue
        keep = {}
        for row in group:
            if row["sha256"] in keep:
                excluded.append({**row, "reason": "exact duplicate", "kept": keep[row["sha256"]]["path"]})
            else:
                keep[row["sha256"]] = row
        usable[group[0]["label"]][key] = list(keep.values())
    if len(usable) < 2 or set(classes) != set(usable):
        raise ValueError("At least two classes are needed and every mapped class must have usable images.")
    inadequate = sorted(label for label, grouped_rows in usable.items() if len(grouped_rows) < 3)
    if inadequate:
        raise ValueError("Fewer than three independent groups for: " + ", ".join(inadequate))
    splits = {label: group_splits(grouped_rows) for label, grouped_rows in usable.items()}
    report = Counter()
    records = []
    (output / "images").mkdir(exist_ok=True, parents=True)
    for label in sorted(usable):
        for key, group in usable[label].items():
            split = splits[label][key]
            for row in group:
                path = Path(extracted) / row["dataset"] / row["path"]
                image, _ = decode_image(path, dataset=True)
                if content_digest(path) != row["sha256"]:
                    raise ValueError(f"Image changed since inspection: {row['path']}")
                relative = f"images/{row['sha256']}.png"
                image.resize(IMAGE_SIZE).save(output / relative)
                records.append({**row, "image": relative, "split": split,
                                "processed_sha256": hashlib.sha256((output / relative).read_bytes()).hexdigest()})
                report[label, split] += 1
    manifest = {"version": version, "architecture": mapping["architecture"], "rationale": mapping["rationale"],
                "inspection_sha256": hashlib.sha256(Path(inspection_path).read_bytes()).hexdigest(),
                "mapping_sha256": hashlib.sha256(Path(mapping_path).read_bytes()).hexdigest(),
                "duplicate_radius": inspection["hamming_radius"], "classes": classes, "records": records,
                "duplicate_reference": [{"sha256": row["sha256"], "phash": row["phash"]}
                                        for row in inspection["images"]],
                "exclusions": excluded,
                "split_counts": {label: {part: report[label, part] for part in FRACTIONS} for label in classes}}
    write_json(output / "manifest.json", manifest)
    return output / "manifest.json"
