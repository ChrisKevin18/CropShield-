import hashlib
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from config.config import (BRIGHT_PIXEL_THRESHOLD, DARK_PIXEL_THRESHOLD, IMAGE_FORMATS, IMAGE_SIZE,
                           MAX_DATASET_JPEG_PIXELS, MAX_EXPOSURE_CLIPPED_FRACTION, MAX_PIXELS,
                           MIN_COLOR_FOREGROUND_FRACTION,
                           MIN_DIMENSION, MIN_FOREGROUND_CHROMA, MIN_SHARPNESS)


def decode_image(source, formats=IMAGE_FORMATS, *, dataset=False):
    if isinstance(source, bytes):
        source = BytesIO(source)
    try:
        with Image.open(source) as image:
            fmt = image.format
            primary_mpo = dataset and fmt == "MPO"
            if fmt not in formats or (getattr(image, "n_frames", 1) != 1 and not primary_mpo):
                raise ValueError("Unsupported image format or multiple frames.")
            pixel_limit = MAX_DATASET_JPEG_PIXELS if dataset and fmt in {"JPEG", "MPO"} else MAX_PIXELS
            if image.width * image.height > pixel_limit:
                raise ValueError("Image exceeds the pixel limit.")
            if primary_mpo:
                image.seek(0)
            original_size = image.size
            if image.getexif().get(274) in {5, 6, 7, 8}:
                original_size = original_size[::-1]
            if fmt in {"JPEG", "MPO"}:
                image.draft("RGB", (512, 512))
            decoded = ImageOps.exif_transpose(image)
            if decoded.mode != "RGB":
                decoded = decoded.convert("RGB")
            decoded.info["cropshield_original_size"] = original_size
            return decoded, fmt
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Image could not be decoded.") from exc


EXPOSURE_METHOD = "foreground-exposure-v2"


def image_quality(image):
    rgb = np.asarray(image.resize(IMAGE_SIZE))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    dark = float((gray < DARK_PIXEL_THRESHOLD).mean())
    bright = float((gray > BRIGHT_PIXEL_THRESHOLD).mean())
    issues = []
    dimensions = image.info.get("cropshield_original_size", image.size)
    if min(dimensions) < MIN_DIMENSION:
        issues.append("low_resolution")
    if blur < MIN_SHARPNESS:
        issues.append("blur")
    exposure_dark, exposure_bright = dark, bright
    if max(dark, bright) > MAX_EXPOSURE_CLIPPED_FRACTION:
        foreground = np.ptp(rgb, axis=2) >= MIN_FOREGROUND_CHROMA
        if foreground.mean() >= MIN_COLOR_FOREGROUND_FRACTION:
            subject = gray[foreground]
            exposure_dark = float((subject < DARK_PIXEL_THRESHOLD).mean())
            exposure_bright = float((subject > BRIGHT_PIXEL_THRESHOLD).mean())
    if max(exposure_dark, exposure_bright) > MAX_EXPOSURE_CLIPPED_FRACTION:
        issues.append("poor_lighting")
    return {"method": EXPOSURE_METHOD, "issues": issues, "blur": blur,
            "dark_fraction": dark, "bright_fraction": bright,
            "brightness": float(gray.mean()), "dimensions": list(dimensions)}


def content_digest(source):
    if isinstance(source, bytes):
        return hashlib.sha256(source).hexdigest()
    with Path(source).open("rb") as stream:
        result = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def hashes(source, image):
    gray = np.asarray(image.convert("L").resize((32, 32), Image.Resampling.LANCZOS), dtype=np.float32)
    frequencies = cv2.dct(gray)[:8, :8].flatten()[1:]
    bits = np.packbits(frequencies > np.median(frequencies))
    return content_digest(source), bits.tobytes().hex()
