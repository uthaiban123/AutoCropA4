"""Scan-style image enhancement.

Make a cropped photo look like it came out of a document scanner: flatten
uneven lighting / shadows, push the paper to clean white, and sharpen the
text. Three looks are available:

  * "color" - clean white background, colors (stamps, signatures) preserved
  * "gray"  - neutral grayscale with shadows removed
  * "bw"    - high-contrast black & white (binarized), smallest / crispest
"""

from __future__ import annotations

import cv2
import numpy as np

SCAN_MODES = ("color", "gray", "bw")


def _remove_shadow_plane(plane: np.ndarray) -> np.ndarray:
    """Flatten illumination on a single channel and normalize to white bg.

    Estimates the background by dilating then median-blurring (text/details
    disappear, only lighting remains), then measures each pixel against that
    background so paper becomes white regardless of shadows.
    """
    dilated = cv2.dilate(plane, np.ones((7, 7), np.uint8))
    bg = cv2.medianBlur(dilated, 21)
    diff = 255 - cv2.absdiff(plane, bg)
    norm = cv2.normalize(diff, None, alpha=0, beta=255,
                         norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    return norm


def _enhance_color(bgr: np.ndarray) -> np.ndarray:
    channels = cv2.split(bgr)
    flattened = [_remove_shadow_plane(c) for c in channels]
    result = cv2.merge(flattened)
    # Gentle contrast + saturation bump so the result is crisp but natural.
    hsv = cv2.cvtColor(result, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    return result


def _enhance_gray(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    flat = _remove_shadow_plane(gray)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    flat = clahe.apply(flat)
    return cv2.cvtColor(flat, cv2.COLOR_GRAY2BGR)


def _enhance_bw(bgr: np.ndarray) -> np.ndarray:
    """Black & white scan with smooth (anti-aliased) edges.

    A hard ``adaptiveThreshold`` snaps every pixel to pure 0/255, which makes
    text look blocky with staircase edges. Instead we keep the *grayscale*
    (whose edges are naturally smooth) and apply a levels adjustment: pixels
    brighter than ``white_point`` become clean white paper, pixels darker than
    ``black_point`` become solid text, and the thin band between them keeps a
    smooth gradient -> anti-aliased edges. A gamma curve keeps the strokes bold.
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    flat = _remove_shadow_plane(gray)

    # Edge-preserving denoise removes speckle without rounding off the glyphs.
    flat = cv2.bilateralFilter(flat, d=7, sigmaColor=50, sigmaSpace=50)
    f = flat.astype(np.float32)

    black_point = 120.0   # at/below -> solid black text (higher => bolder)
    white_point = 205.0   # at/above -> clean white paper
    gamma = 1.6           # >1 darkens midtones so strokes read solid

    out = (f - black_point) / (white_point - black_point)
    out = np.clip(out, 0.0, 1.0)
    out = np.power(out, gamma)
    out = (out * 255.0).astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_GRAY2BGR)


def enhance_scan(bgr: np.ndarray, mode: str = "color") -> np.ndarray:
    """Apply a scanner-style look to a BGR image.

    Args:
        bgr: input image (BGR numpy array).
        mode: one of ``SCAN_MODES``.

    Returns:
        The enhanced BGR image.
    """
    if mode not in SCAN_MODES:
        raise ValueError(f"Unknown scan mode '{mode}'. Choose from {SCAN_MODES}.")
    if mode == "color":
        return _enhance_color(bgr)
    if mode == "gray":
        return _enhance_gray(bgr)
    return _enhance_bw(bgr)
