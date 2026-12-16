"""Leaf evidence that does not require a measurable affected area."""
import cv2
import numpy as np


def narrow_blade(image):
    """Look for an elongated vegetated region with texture on a plain background."""
    small = image.copy()
    small.thumbnail((512, 512))
    rgb = np.asarray(small)
    h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV))
    pixels = (h >= 15) & (h <= 97) & (s >= 32) & (v >= 32)
    if not .012 <= pixels.mean() <= .48:
        return False
    mask = cv2.morphologyEx(pixels.astype('uint8'), cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5,5)))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:3]:
        _, sides, _ = cv2.minAreaRect(contour)
        short, long = sorted(sides)
        if short < 5 or long < .35*max(mask.shape) or long < short*3:
            continue
        if cv2.contourArea(contour) < .32*short*long:
            continue
        inside = cv2.drawContours(np.zeros_like(mask),[contour],0,1,-1)
        core = cv2.erode(inside,np.ones((3,3),np.uint8)).astype(bool) & pixels
        if core.sum() >= 120 and v[core].std() >= 9:
            return True
    return False
