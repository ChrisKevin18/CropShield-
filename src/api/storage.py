from contextlib import contextmanager
from hashlib import sha256
import logging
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
    def __init__(self, root, session, objects=None):
        self.root = Path(root)
        self.session = session
        self.created = []
        self.objects = objects

    def save(self, farmer_id, data, fmt):
        image_id = new_id()
        name = f"{image_id}.{fmt.lower()}"
        if self.objects:
            key = "images/" + name
            self.created.append(key)
            self.objects.put(key, data, MIMES[fmt])
        else:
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
def write_transaction(session, root, objects=None):
    store = ImageStore(root, session, objects)
    try:
        yield store
        session.commit()
    except Exception as exc:
        session.rollback()
        for path in store.created:
            try:
                if objects:
                    objects.delete(path)
                else:
                    path.unlink(missing_ok=True)
            except OSError:
                logging.getLogger(__name__).warning("Failed to remove an uncommitted image.")
        if isinstance(exc, OSError):
            raise HTTPException(503, "Image storage unavailable.") from exc
        if isinstance(exc, StaleDataError):
            raise HTTPException(409, "Case changed concurrently. Reload it and retry.") from exc
        raise
