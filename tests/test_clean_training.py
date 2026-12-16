from collections import Counter
from hashlib import sha256

import numpy as np
import pytest

from config.config import PROCESSED
from config.io import read_json
from src.dataset.clean_training import similarity
from src.training.data import records_for


def test_local_changes_survive_similar_background():
    a = np.full((224, 224, 3), 240, dtype=np.uint8)
    assert similarity(a, a - 2) == (2, 2)
    b = a.copy()
    b[:16, :16] = 10
    mean, maximum = similarity(a, b)
    assert mean < 4 and maximum > 15


def test_clean_version():
    folder = PROCESSED / "data-clean-001"
    if not (folder / "manifest.json").exists():
        pytest.skip("Optional local clean dataset has not been prepared")
    source = PROCESSED / "data-001" / "manifest.json"
    before = read_json(source)
    after = read_json(folder / "manifest.json")
    assert after["parent_sha256"] == sha256(source.read_bytes()).hexdigest()
    assert after["classes"] == before["classes"]
    assert after["duplicate_reference"] == before["duplicate_reference"]
    for crop in ("rice", "maize", "wheat"):
        for split in ("test", "validation"):
            assert records_for(before, split, crop) == records_for(after, split, crop)
        records_for(after, "train", crop)
    removed = after["exclusions"][len(before["exclusions"]):]
    assert all(r["split"] == "train" and r["comparison"]["excluded"] for r in removed)
    rows = after["records"]
    assert Counter(r["sha256"] for r in rows + removed) == Counter(r["sha256"] for r in before["records"])
    assert {p.name for p in (folder / "images").iterdir()} == {r["sha256"] + ".png" for r in rows}
    for r in rows:
        assert sha256((folder / r["image"]).read_bytes()).hexdigest() == r["processed_sha256"]
