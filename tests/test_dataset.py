import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
import pytest

from config.io import read_json, write_json
from src.dataset.archive_inventory import archive_inventory
from src.dataset.duplicates import duplicate_groups
from src.dataset.extraction import extract_archive
from src.dataset.inspection import inspect_datasets
from src.dataset.preprocessing import preprocess


def generate_photo(seed):
    image = Image.fromarray(np.random.default_rng(seed).integers(40, 210, size=(110, 140, 3), dtype=np.uint8))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_perceptual_groups_must_follow_transitive_duplicate_links():
    rows = [
        {"sha256": "a" * 64, "phash": "00"},
        {"sha256": "b" * 64, "phash": "3f"},
        {"sha256": "c" * 64, "phash": "07"},
    ]
    _, near = duplicate_groups(rows, radius=3)
    assert near == [[0, 1, 2]]
    assert len({row["group"] for row in rows}) == 1


def test_safe_independent_extraction(tmp_path):
    archive = tmp_path / "bad.zip"
    with ZipFile(archive, "w") as zip_file:
        zip_file.writestr("../escaped.txt", "bad")
    dest = tmp_path / "samples"
    with pytest.raises(ValueError, match="Unsafe"):
        extract_archive(archive, dest)
    assert list(dest.iterdir()) == []
    assert not (tmp_path / "escaped.txt").exists()


def test_nested_archive_keeps_its_source_and_enforces_path_safety(tmp_path):
    outer = tmp_path / "nested.zip"
    payload = io.BytesIO()
    image = generate_photo(19)
    with ZipFile(payload, "w") as inner:
        inner.writestr("class/leaf.png", image)
    with ZipFile(outer, "w") as bundle:
        bundle.writestr("WheatLeafRust.zip", payload.getvalue())
    destination = extract_archive(outer, tmp_path / "out")
    assert (destination / "WheatLeafRust.zip.contents" / "class" / "leaf.png").read_bytes() == image
    assert read_json(destination / ".extraction.json")["nested_archives"] == [
        {"zip": "WheatLeafRust.zip", "extracted_to": "WheatLeafRust.zip.contents"}
    ]

    malicious = tmp_path / "bad-nested.zip"
    payload = io.BytesIO()
    with ZipFile(payload, "w") as inner:
        inner.writestr("../escaped.txt", "discard")
    with ZipFile(malicious, "w") as bundle:
        bundle.writestr("inner.zip", payload.getvalue())
    with pytest.raises(ValueError, match="Unsafe ZIP entry"):
        extract_archive(malicious, tmp_path / "out")
    assert not (tmp_path / "out" / "bad-nested").exists()


def test_dataset_audit_mapping_and_split(tmp_path):
    source, other = tmp_path / "a.zip", tmp_path / "b.zip"
    with ZipFile(source, "w") as zip_file:
        for name, start in (("one", 1), ("two", 11)):
            for seed in range(start, start + 7):
                zip_file.writestr(f"deep/{name}/sample-{seed}.png", generate_photo(seed))
        zip_file.writestr("deep/two/corrupt.jpg", "invalid image")
    with ZipFile(other, "w") as zip_file:
        zip_file.writestr("one/matching.png", generate_photo(1))
        zip_file.writestr("one/additional.png", generate_photo(21))
        variant = Image.open(io.BytesIO(generate_photo(1)))
        variant.putpixel((0, 0), (100, 120, 130))
        buffer = io.BytesIO()
        variant.save(buffer, format="PNG")
        zip_file.writestr("one/near.PNG", buffer.getvalue())
    partial = tmp_path / "incomplete.zip"
    partial.write_bytes(b"PK")
    audit = archive_inventory(tmp_path, tmp_path / "archive-inventory.json")
    assert [row["status"] for row in audit["archives"]] == [
        "central_directory_readable", "central_directory_readable", "central_directory_unavailable"
    ]
    assert audit["archives"][0]["image_extension_entries"] == 15
    extracted = tmp_path / "extracted"
    first = extract_archive(source, extracted)
    assert extract_archive(source, extracted) == first
    extract_archive(other, extracted)
    report_dir = tmp_path / "report"
    report = inspect_datasets(extracted, report_dir)
    assert sorted(item["images"] for item in report["datasets"]) == [3, 14]
    assert len(report["excluded_images"]) == len(report["exact_duplicate_sets"]) == len(report["near_duplicate_sets"]) == 1
    assert report["overlapping_folder_names"] == {"one": ["a", "b"]}
    mapping = read_json(report_dir / "mapping.template.json")
    mapping.update(architecture="unified", rationale="Fixture-only example.")
    for rule in mapping["folders"]:
        one = rule["folder"].endswith("one")
        rule.update(crop="Fixture Crop", condition="One" if one else "Two",
                    category="healthy" if one else "disease")
    other_folders = [rule for rule in mapping["folders"] if rule["dataset"] == "b"]
    mapping["folders"] = [rule for rule in mapping["folders"] if rule["dataset"] != "b"]
    mapping["paths"] = [{**other_folders[0], "path": row["path"]}
                        for row in report["images"] if row["dataset"] == "b"]
    mapping_path = tmp_path / "mapping.json"
    write_json(mapping_path, mapping)
    manifest_path = preprocess(report_dir / "inspection.json", mapping_path, "v1", extracted, tmp_path / "processed")
    manifest = read_json(manifest_path)
    assert len(manifest["records"]) == 16
    assert all(all(counts.values()) for counts in manifest["split_counts"].values())
    groups = {}
    for sample in manifest["records"]:
        assert groups.setdefault(sample["group"], sample["split"]) == sample["split"]
        with Image.open(Path(manifest_path).parent / sample["image"]) as processed:
            assert processed.mode == "RGB" and processed.size == (224, 224)
    assert any(record.get("reason") == "exact duplicate" for record in manifest["exclusions"])
