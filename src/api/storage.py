from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm.exc import StaleDataError

from config.config import MAX_UPLOAD, UPLOAD_FORMATS
from config.images import decode_image
from database.models import UploadedImage, new_id

MIMES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def upload_content(file: UploadFile):
    data = file.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Image exceeds upload limit.")
    if not data:
        raise HTTPException(422, "An image is required.")
    try:
        image, fmt = decode_image(data, UPLOAD_FORMATS)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return data, image, fmt


def original_path(root, value):
    root = Path(root).resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Invalid stored image path.")
    return path


class ImageStore:
    def __init__(self, root, session):
        self.root = Path(root)
        self.session = session
        self.created = []

    def save(self, farmer_id, data, fmt):
        image_id = new_id()
        name = f"{image_id}.{fmt.lower()}"
        path = original_path(self.root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            self.created.append(path)
            file.write(data)
        row = UploadedImage(id=image_id, farmer_id=farmer_id, path=name,
                            sha256=sha256(data).hexdigest(), format=fmt)
        self.session.add(row)
        self.session.flush()
        return row


@contextmanager
def write_transaction(session, root):
    store = ImageStore(root, session)
    try:
        yield store
        session.commit()
    except Exception as exc:
        session.rollback()
        for path in store.created:
            path.unlink(missing_ok=True)
        if isinstance(exc, StaleDataError):
            raise HTTPException(409, "Case changed concurrently. Reload it and retry.") from exc
        raise
