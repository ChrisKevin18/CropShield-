from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from database.database import database_engine, initialize, session_factory


@pytest.fixture
def factory(tmp_path):
    engine = database_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    sessions = session_factory(engine)
    initialize(sessions)
    try:
        yield sessions
    finally:
        engine.dispose()


@pytest.fixture
def photo():
    rng = np.random.default_rng(124)
    gray = rng.integers(110, 205, size=(300, 300), dtype=np.uint8)
    rgb = np.repeat(gray[..., None], 3, axis=2)
    y, x = np.ogrid[:300, :300]
    mask = ((x - 150) / 64) ** 2 + ((y - 148) / 105) ** 2 < 1
    rgb[mask, 0] = gray[mask] // 3
    rgb[mask, 2] = gray[mask] // 4
    rgb[mask & ((x - 150)**2 + (y - 145)**2 < 18**2)] = (176, 95, 43)
    buffer = BytesIO()
    Image.fromarray(rgb).save(buffer, format="PNG")
    return buffer.getvalue()
