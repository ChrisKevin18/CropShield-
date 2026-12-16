"""Audit the cleaned benchmark without modifying its three partitions."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from config.config import PROCESSED, REPORTS, SEED
from config.io import read_json, write_json
from config.images import image_quality
from src.training.data import records_for

source = PROCESSED / "data-clean-001/manifest.json"
folder = REPORTS / "field-003"


def verify():
    data = read_json(source)
    original = read_json(PROCESSED / "data-001/manifest.json")
    review = folder / "review"
    review.mkdir(parents=True, exist_ok=True)
    groups, indexes, flags = defaultdict(list), {}, []
    for r in data["records"]:
        for k in ("group","phash","processed_sha256","sha256"):
            if indexes.setdefault((k,r[k]),r["split"]) != r["split"]:
                raise ValueError("Split overlap")
        groups[r["group"]].append(r)
    for crop in ("rice","maize","wheat"):
        for split in ("validation","test"):
            if records_for(original,split,crop) != records_for(data,split,crop):
                raise ValueError("Holdout changed")
    pairs = [r for g in groups.values() if len(g)>1 for r in g if r["split"]=="train"]
    sheet = Image.new("RGB",(900,110*((len(pairs)+9)//10)),"white")
    for i,r in enumerate(pairs):
        pos = (90*(i%10),110*(i//10))
        with Image.open(source.parent/r["image"]) as im:
            sheet.paste(im.resize((90,90)), pos)
        ImageDraw.Draw(sheet).text((pos[0],pos[1]+90),str(i),fill="black")
    sheet.save(review/"similar.jpg")
    write_json(review/"similar.json",pairs)
    print("Review ready", len(pairs),flush=True)
    for r in data["records"]:
        path = source.parent/r["image"]
        if sha256(path.read_bytes()).hexdigest()!=r["processed_sha256"]:
            raise ValueError(path)
        with Image.open(path) as im:
            if im.mode!="RGB" or im.size!=(224,224) or im.format!="PNG":
                raise ValueError(path)
            im.load()
            if r["split"]!="train":
                continue
            issues=image_quality(im)["issues"]
            if np.std(np.asarray(im))<9:
                issues.append("low variation")
            if issues:
                flags.append(dict(r,issues=issues))
                im.save(review/path.name)
    write_json(review/"flagged.json",flags)
    conflicts=[r for r in data["exclusions"] if "conflicting" in r["reason"]]
    write_json(review/"label-conflicts.json",conflicts)
    lines=["# Field 003 dataset audit", "", "Frozen data-clean-001. Seed "+str(SEED)+". [Source inventory](../dataset-analysis.md).",
           f"{len(groups)} groups, {len(pairs)} training images in multi-image groups. No group, exact digest, processed digest or identical perceptual hash crosses splits.",
           f"{len(flags)} quality flags for review. {len(conflicts)} conflicting-label records remain excluded. No plant/session identifiers to verify independence.",
           "Original dimensions "+str((min(r["width"] for r in data["records"]),max(r["width"] for r in data["records"])))+" width, "+str((min(r["height"] for r in data["records"]),max(r["height"] for r in data["records"])))+" height.",
           str(Counter(r["format"] for r in data["records"])), "", "|Class|Train|Validation|Test|Independent training groups|","|---|---:|---:|---:|---:|"]
    for label,c in sorted(data["split_counts"].items()):
        n=len({r["group"] for r in data["records"] if r["label"]==label and r["split"]=="train"})
        lines.append(f"|{label}|{c['train']}|{c['validation']}|{c['test']}|{n}|")
    (folder/"dataset.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    write_json(folder/"verified.json",dict(manifest=sha256(source.read_bytes()).hexdigest(),flags=len(flags)))
    print(lines[:6])


if __name__=="__main__":
    verify()
