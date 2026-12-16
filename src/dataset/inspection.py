from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import pandas as pd

from config.config import EXTRACTED, IMAGE_EXTENSIONS, NEAR_DISTANCE, REPORTS
from config.images import decode_image, hashes, image_quality
from config.io import read_json, write_json
from src.dataset.duplicates import duplicate_groups

def inspect_image(source, known, file):
    relative = file.relative_to(source)
    previous = known.get(relative.as_posix())
    if previous is not None:
        return "image", previous, None
    try:
        image, fmt = decode_image(file, dataset=True)
    except ValueError as exc:
        if file.suffix.casefold() in IMAGE_EXTENSIONS:
            return "excluded", {"dataset": source.name, "path": relative.as_posix(), "reason": str(exc)}, None
        return "other", file.suffix.casefold() or "(no extension)", relative.as_posix()
    folder = relative.parent.as_posix()
    exact, phash = hashes(file, image)
    quality = image_quality(image)
    width, height = quality["dimensions"]
    row = {"dataset": source.name, "path": relative.as_posix(), "folder": folder,
           "label_guess": relative.parent.name or "(archive root)", "format": fmt,
           "width": width, "height": height, "sha256": exact, "phash": phash, "quality": quality}
    image.thumbnail((180, 140))
    return "image", row, image


def inspect_datasets(extracted=EXTRACTED, output=REPORTS / "dataset", radius=NEAR_DISTANCE, reuse=False):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    extracted, output = Path(extracted), Path(output)
    sources = sorted(path for path in extracted.iterdir() if path.is_dir() and not path.name.startswith("."))
    if not sources:
        raise ValueError("No extracted datasets found.")
    output.mkdir(parents=True, exist_ok=True)
    rows, exclusions, distributions = [], [], []
    prior_path = output / "inspection.json"
    prior = read_json(prior_path) if reuse and prior_path.is_file() else {}
    prior_groups = {record["dataset"]: record for record in prior.get("datasets", [])}
    previous_rows = defaultdict(dict)
    for row in prior.get("images", []):
        previous_rows[row["dataset"]][row["path"]] = row
    overlapping = defaultdict(set)
    for source in sources:
        files = sorted(path for path in source.rglob("*") if path.is_file() and path.name != ".extraction.json")
        start = len(rows)
        labels, formats, sizes, issues, other = (Counter() for _ in range(5))
        samples = {}
        annotations = []
        archive_receipt = source / ".extraction.json"
        receipt = read_json(archive_receipt) if archive_receipt.exists() else None
        known = previous_rows[source.name] if (receipt and prior_groups.get(source.name, {}).get("archive") == receipt) else {}
        inspect_one = partial(inspect_image, source, known)
        with ThreadPoolExecutor(max_workers=4) as workers:
            for offset in range(0, len(files), 64):
                for kind, entry, preview in workers.map(inspect_one, files[offset:offset + 64]):
                    if kind == "excluded":
                        exclusions.append(entry)
                        continue
                    if kind == "other":
                        other[entry] += 1
                        if entry in {".csv", ".tsv", ".json", ".xml", ".xlsx", ".txt", ".yaml", ".yml"}:
                            annotations.append(preview)
                        continue
                    folder = entry["folder"]
                    rows.append(entry)
                    labels[folder] += 1
                    overlapping[entry["label_guess"].casefold()].add(source.name)
                    formats[entry["format"]] += 1
                    sizes[f"{entry['width']}x{entry['height']}"] += 1
                    issues.update(entry["quality"]["issues"])
                    if folder not in samples:
                        if preview is None:
                            preview, _ = decode_image(source / entry["path"], dataset=True)
                            preview.thumbnail((180, 140))
                        samples[folder] = preview
        for page, offset in enumerate(range(0, len(samples), 30), start=1):
            figure, axes = plt.subplots(6, 5, figsize=(15, 12))
            for axis in axes.ravel():
                axis.axis("off")
            for axis, (name, sample) in zip(axes.ravel(), list(samples.items())[offset:offset + 30]):
                axis.imshow(sample)
                axis.set_title(name[-45:], fontsize=8)
            figure.tight_layout()
            figure.savefig(output / f"{source.name}-samples-{page}.png")
            plt.close(figure)
        distributions.append({"dataset": source.name,
                              "archive": receipt,
                              "files": len(files), "images": len(rows) - start, "raw_folder_counts": dict(labels),
                              "formats": dict(formats), "dimensions": dict(sizes), "quality_flags": dict(issues),
                              "corrupt_or_unsupported_images": sum(row["dataset"] == source.name for row in exclusions),
                              "other_extensions": dict(other), "possible_annotation_files": annotations,
                              "folder_imbalance_ratio": max(labels.values()) / min(labels.values()) if labels else None})
        print(f"Inspected {source.name}: {len(rows) - start} decoded images.", flush=True)
    exact, near = duplicate_groups(rows, radius)
    labels = [{"dataset": entry["dataset"], "folder": folder, "count": count}
              for entry in distributions for folder, count in entry["raw_folder_counts"].items()]
    if labels:
        counts = pd.DataFrame(labels)
        counts.to_csv(output / "distribution.csv", index=False)
        for name, group in counts.groupby("dataset"):
            axis = group.sort_values("count").plot.barh(x="folder", y="count", legend=False,
                                                        figsize=(10, max(3, len(group) * 0.32)))
            axis.set_xlabel("Decoded images")
            axis.figure.tight_layout()
            axis.figure.savefig(output / f"{name}-distribution.png")
            plt.close(axis.figure)
    report = {"datasets": distributions, "images": rows, "excluded_images": exclusions,
              "exact_duplicate_method": "SHA-256 of original image bytes",
              "exact_duplicate_sets": exact, "near_duplicate_sets": near, "hamming_radius": radius,
              "overlapping_folder_names": {key: sorted(value) for key, value in overlapping.items() if len(value) > 1}}
    write_json(output / "inspection.json", report)
    mapping_template = {"architecture": "", "rationale": "", "paths": [], "folders": [
        {"dataset": entry["dataset"], "folder": entry["folder"], "crop": "", "condition": "",
         "category": "", "exclude_reason": ""} for entry in labels]}
    write_json(output / "mapping.template.json", mapping_template)
    return report
