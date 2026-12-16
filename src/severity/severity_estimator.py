from typing import Protocol

import cv2
import numpy as np

from config.config import SEVERITY_MAX_LEAF_COVERAGE, SEVERITY_MIN_LEAF_COVERAGE
from config.images import image_quality


class Segmenter(Protocol):
    name: str

    def segment(self, rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return leaf and visibly affected pixel masks at the supplied resolution."""
        ...


class ColorSegmenter:
    name = "experimental-color-v1"

    def segment(self, rgb):
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        hue, saturation, value = cv2.split(hsv)
        green = (hue >= 33) & (hue <= 97) & (saturation >= 42) & (value >= 35)
        discolored = (hue <= 34) & (saturation >= 48) & (value >= 26)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_CLOSE, kernel)
        count, labels, statistics, _ = cv2.connectedComponentsWithStats(green)
        empty = np.zeros_like(green, dtype=bool)
        if count < 2:
            return empty, empty
        index = int(np.argmax(statistics[1:, cv2.CC_STAT_AREA])) + 1
        core = np.uint8(labels == index)
        leaf_seed = cv2.morphologyEx(core | (cv2.dilate(core, kernel) & discolored), cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(leaf_seed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        filled = cv2.drawContours(np.zeros_like(core), [max(contours, key=cv2.contourArea)], -1, 1, cv2.FILLED)
        affected = cv2.morphologyEx(np.uint8(discolored & (filled > 0)), cv2.MORPH_OPEN,
                                    np.ones((3, 3), dtype=np.uint8))
        return filled.astype(bool), affected.astype(bool)


def severity_category(percentage):
    for threshold, label in ((0, "Healthy"), (10, "Very Low"), (25, "Low"), (50, "Moderate"),
                             (75, "High"), (100, "Severe")):
        if percentage <= threshold:
            return label
    raise ValueError("Severity outside supported range.")


def analyze_severity(image, segmenter=None):
    quality = image_quality(image)
    segmenter = segmenter or ColorSegmenter()
    result = {"status": "unavailable", "experimental": True, "method": segmenter.name,
              "affected_area_percent": None, "category": None, "quality": quality,
              "interpretation": "Visible discoloration estimate for the photographed leaf area."}
    if quality["issues"]:
        return {**result, "reason": "image_quality"}
    image = image.copy()
    image.thumbnail((512, 512))
    rgb = np.asarray(image)
    leaf, affected = (np.asarray(mask, dtype=bool) for mask in segmenter.segment(rgb))
    if leaf.shape != rgb.shape[:2] or affected.shape != leaf.shape:
        raise ValueError("Segmenter masks must match the input image dimensions.")
    leaf_pixels = int(leaf.sum())
    fraction = leaf_pixels / leaf.size
    if fraction > SEVERITY_MAX_LEAF_COVERAGE and fraction < 0.98 and rgb[leaf].std(axis=0).mean() > 12:
        return {**result, "reason": "leaf_region_clipped"}
    if not SEVERITY_MIN_LEAF_COVERAGE <= fraction <= SEVERITY_MAX_LEAF_COVERAGE:
        return {**result, "reason": "leaf_region_unreliable"}
    y, x = np.nonzero(leaf)
    if y.min() == 0 or x.min() == 0 or y.max() == leaf.shape[0] - 1 or x.max() == leaf.shape[1] - 1:
        return {**result, "reason": "leaf_region_clipped"}
    coordinates = np.column_stack((x, y)).astype(np.float32)
    _, (width, height), _ = cv2.minAreaRect(coordinates)
    aspect = max(width, height) / max(min(width, height), 1)
    moments = cv2.HuMoments(cv2.moments(leaf.astype(np.uint8), binaryImage=True)).flatten()
    count = int((affected & leaf).sum())
    percentage = count * 100 / leaf_pixels
    affected_percent = max(0.01, round(percentage, 2)) if count else 0.0
    return {**result, "status": "estimated", "affected_area_percent": affected_percent,
            "category": severity_category(affected_percent), "affected_pixels": count, "leaf_pixels": leaf_pixels,
            "framing": {"coverage": fraction, "aspect_ratio": aspect, "hu_moments": moments.tolist()}}
