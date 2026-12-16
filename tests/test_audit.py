import numpy as np
import pytest
from PIL import Image

from src.prediction import confirmation
from src.prediction.leaf_check import narrow_blade


def test_thin_leaf_needs_geometry_and_texture():
    pixels = np.full((320, 320, 3), 245, dtype=np.uint8)
    assert not narrow_blade(Image.fromarray(pixels))
    pixels[40:280, 150:170] = [58, 149, 37]
    assert not narrow_blade(Image.fromarray(pixels))
    pixels[40:280:2, 150:170, 1] = 95
    assert narrow_blade(Image.fromarray(pixels))
    assert narrow_blade(Image.fromarray(pixels).rotate(45))
    pixels[40:280, 40:280] = [58, 149, 37]
    pixels[40:280:2, 40:280, 1] = 95
    assert not narrow_blade(Image.fromarray(pixels))


def test_second_opinion_requires_same_labels_features_and_acceptance(monkeypatch):
    primary = dict(version='one', labels=['rice::healthy', 'rice::blast'], manifest_sha256='x')
    meta = dict(primary, source_version='one', calibration={})
    monkeypatch.setattr(confirmation, '_head', lambda *_: (meta, np.eye(2), np.zeros(2)))
    reasons = []
    monkeypatch.setattr(confirmation, 'assess', lambda z, *_: (z.argmax(), 99, 'high', reasons, []))

    def check(x):
        return confirmation.confirmed('.', 'two', primary, x, 'rice::healthy')

    assert check([5, 0])
    assert not check([0, 5])
    reasons.append('outside_distribution')
    assert not check([5, 0])
    for key, value in [('labels', primary['labels'][::-1]), ('source_version', 'other'), ('manifest_sha256', 'y')]:
        original = meta[key]
        meta[key] = value
        with pytest.raises(ValueError, match='Incompatible'):
            check([5, 0])
        meta[key] = original
