"""Create a separate training set from the frozen data-001 benchmark."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image

from config.config import PROCESSED, REPORTS
from config.io import read_json, write_json
from src.training.data import records_for


def similarity(a, b):
    delta = np.abs(a.astype(np.int16) - b.astype(np.int16))
    mean = float(delta.mean())
    # Avoid discarding distinct leaves just because they share a plain background.
    worst = float(delta.reshape(14, 16, 14, 16, 3).mean(axis=(1, 3, 4)).max())
    return mean, worst


def build():
    src = PROCESSED / "data-001"
    out = PROCESSED / "data-clean-001"
    source = src / "manifest.json"
    data = read_json(source)
    if data["version"] != src.name or out.exists():
        raise ValueError("Expected data-001 and an unused output directory")
    groups = defaultdict(list)
    splits = {}
    for row in data["records"]:
        for key in ("group", "sha256", "processed_sha256", "phash"):
            if splits.setdefault((key, row[key]), row["split"]) != row["split"]:
                raise ValueError("Split leakage detected")
        if row["split"] == "train":
            groups[row["group"]].append(row)

    def read(row):
        if row["image"] != f"images/{row['sha256']}.png":
            raise ValueError("Unexpected path")
        raw = (src / row["image"]).read_bytes()
        if sha256(raw).hexdigest() != row["processed_sha256"]:
            raise ValueError(row["image"])
        with Image.open(BytesIO(raw)) as im:
            if im.size != (224, 224) or im.mode != "RGB" or im.format != "PNG":
                raise ValueError(row["image"])
            pixels = np.array(im)
        return raw, pixels

    excluded = {}
    comparisons = []
    for rows in groups.values():
        if len(rows) == 1:
            continue
        retained = []
        for row in sorted(rows, key=lambda r: (-r["quality"]["blur"], r["sha256"])):
            _, pixels = read(row)
            for other, reference in retained:
                if other["label"] != row["label"]:
                    raise ValueError("Conflicting group labels")
                mean, worst = similarity(pixels, reference)
                match = mean <= 4 and worst <= 15
                evidence = dict(label=row["label"], candidate=row["path"], reference=other["path"],
                                mean_difference=mean, max_tile_difference=worst, excluded=match)
                comparisons.append(evidence)
                if match:
                    excluded[row["sha256"]] = dict(row, reason="training near-duplicate",
                                                   kept=other["path"], comparison=evidence)
                    break
            else:
                retained.append((row, pixels))
    rows = [r for r in data["records"] if r["sha256"] not in excluded]
    counts = Counter((r["label"], r["split"]) for r in rows)
    parts = ("train", "validation", "test")
    data.update(version=out.name, parent_sha256=sha256(source.read_bytes()).hexdigest(),
                records=rows, split_counts={k: {s: counts[k, s] for s in parts} for k in data["classes"]})
    data["exclusions"].extend(excluded.values())
    for scope in ("rice", "maize", "wheat"):
        for part in parts:
            records_for(data, part, scope)
    out.mkdir()
    (out / "images").mkdir()
    for row in rows:
        raw, _ = read(row)
        (out / row["image"]).write_bytes(raw)
    write_json(out / "manifest.json", data)
    report = dict(removed=len(excluded), counts=dict(Counter(r["split"] for r in rows)),
                  by_class=dict(Counter(r["label"] for r in excluded.values())))
    write_json(REPORTS / "training-cleanup.json", dict(report, comparisons=comparisons))
    print(report)


if __name__ == "__main__":
    build()
