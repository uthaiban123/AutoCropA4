"""Core auto-crop logic: detect a document in a photo and deskew it.

The pipeline:
  1. Load image (unicode-safe via Pillow, so Thai/non-ASCII paths work).
  2. Downscale a working copy for fast edge detection.
  3. Grayscale -> blur -> Canny -> dilate to get continuous edges.
  4. Find the largest 4-point contour that covers a meaningful area.
  5. Order its corners and run a perspective transform on the full-res image.
  6. Fallback to a bounding-box crop if no quadrilateral is found.
"""

from __future__ import annotations

import os
from typing import Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


class AutoCropError(Exception):
    """Base error for auto-crop failures."""


class NoDocumentFoundError(AutoCropError):
    """Raised when no document-like region could be detected."""


# Detection tuning constants.
_WORKING_HEIGHT = 800          # px height used for the detection pass
_MIN_AREA_RATIO = 0.20         # quad must cover at least this fraction of frame
_FALLBACK_AREA_RATIO = 0.10    # bbox fallback minimum area fraction
_CANNY_LOW = 50
_CANNY_HIGH = 150

# White-paper detection: a sheet is bright (high value) and nearly colorless
# (low saturation). This separates a white page from a wooden table even when
# the table forms a larger, cleaner rectangle in the frame.
_PAPER_MIN_AREA_RATIO = 0.05   # paper blob must cover at least this much frame
_PAPER_MAX_SAT = 90            # max HSV saturation (0-255) to count as "white"
_PAPER_MIN_VAL = 130           # min HSV value (0-255) to count as "white"


def _load_image(path: str) -> np.ndarray:
    """Load an image as a BGR numpy array, honoring EXIF orientation.

    Uses Pillow rather than ``cv2.imread`` because the latter cannot handle
    non-ASCII (e.g. Thai) file paths on Windows.
    """
    if not os.path.isfile(path):
        raise AutoCropError(f"File not found: {path}")
    try:
        pil = Image.open(path)
        pil = ImageOps.exif_transpose(pil)  # respect camera rotation
        pil = pil.convert("RGB")
    except Exception as exc:  # noqa: BLE001 - surface a clean message
        raise AutoCropError(f"Cannot read image: {path} ({exc})") from exc
    rgb = np.array(pil)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _save_image(image_bgr: np.ndarray, path: str, quality: int = 95) -> None:
    """Save a BGR numpy array via Pillow (unicode-safe)."""
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(rgb)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        pil.save(path, quality=quality, subsampling=0)
    else:
        pil.save(path)


def _order_points(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as top-left, top-right, bottom-right, bottom-left."""
    pts = pts.reshape(4, 2).astype("float32")
    ordered = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1)
    ordered[0] = pts[np.argmin(s)]      # top-left  -> smallest x+y
    ordered[2] = pts[np.argmax(s)]      # bottom-right -> largest x+y
    ordered[1] = pts[np.argmin(diff)]   # top-right -> smallest y-x
    ordered[3] = pts[np.argmax(diff)]   # bottom-left -> largest y-x
    return ordered


def _find_document_quad(gray: np.ndarray) -> Optional[np.ndarray]:
    """Return a 4x2 array of document corners in `gray` coords, or None."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, _CANNY_LOW, _CANNY_HIGH)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    frame_area = float(gray.shape[0] * gray.shape[1])
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < _MIN_AREA_RATIO * frame_area:
            continue
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            return approx.reshape(4, 2).astype("float32")
    return None


def _quad_from_contour(cnt: np.ndarray) -> np.ndarray:
    """Approximate a contour to 4 corners, falling back to its min-area rect."""
    peri = cv2.arcLength(cnt, True)
    for eps in (0.02, 0.03, 0.05, 0.08):
        approx = cv2.approxPolyDP(cnt, eps * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            return approx.reshape(4, 2).astype("float32")
    box = cv2.boxPoints(cv2.minAreaRect(cnt))
    return box.astype("float32")


def _find_paper_quad(image_bgr: np.ndarray) -> Optional[np.ndarray]:
    """Find a white sheet of paper by brightness + low color saturation.

    Returns a 4x2 array of corners in `image_bgr` coords, or None. Unlike
    :func:`_find_document_quad`, this targets the *page* specifically, so it is
    not fooled by a larger background rectangle (e.g. a wooden table).
    """
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(
        hsv,
        (0, 0, _PAPER_MIN_VAL),
        (180, _PAPER_MAX_SAT, 255),
    )
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    frame_area = float(image_bgr.shape[0] * image_bgr.shape[1])
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < _PAPER_MIN_AREA_RATIO * frame_area:
        return None
    return _quad_from_contour(largest)


def _largest_bbox(gray: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
    """Bounding box (x, y, w, h) of the largest meaningful contour."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, _CANNY_LOW, _CANNY_HIGH)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=2)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    frame_area = float(gray.shape[0] * gray.shape[1])
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < _FALLBACK_AREA_RATIO * frame_area:
        return None
    return cv2.boundingRect(largest)


def _warp(image_bgr: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """Perspective-correct the region described by `quad` (full-res coords)."""
    rect = _order_points(quad)
    (tl, tr, br, bl) = rect

    width_top = np.linalg.norm(tr - tl)
    width_bottom = np.linalg.norm(br - bl)
    max_width = int(max(width_top, width_bottom))

    height_left = np.linalg.norm(bl - tl)
    height_right = np.linalg.norm(br - tr)
    max_height = int(max(height_left, height_right))

    if max_width < 1 or max_height < 1:
        raise NoDocumentFoundError("Detected region is degenerate.")

    dst = np.array(
        [[0, 0], [max_width - 1, 0], [max_width - 1, max_height - 1], [0, max_height - 1]],
        dtype="float32",
    )
    matrix = cv2.getPerspectiveTransform(rect, dst)
    return cv2.warpPerspective(image_bgr, matrix, (max_width, max_height))


def _output_path(input_path: str, suffix: str = "_cropped") -> str:
    base, ext = os.path.splitext(input_path)
    return f"{base}{suffix}{ext}"


def auto_crop(
    input_path: str,
    output_path: Optional[str] = None,
    scan: Optional[str] = None,
) -> str:
    """Detect and crop a document from a photo.

    Args:
        input_path: path to a jpg/png photo.
        output_path: optional explicit destination; defaults to
            ``<name>_cropped<ext>`` (or ``<name>_scan<ext>`` when ``scan`` is
            set) next to the source.
        scan: optional scanner-style enhancement mode ("color", "gray", "bw").
            ``None`` keeps the original colors.

    Returns:
        The path to the written cropped image.

    Raises:
        AutoCropError / NoDocumentFoundError on failure.
    """
    image = _load_image(input_path)
    h, w = image.shape[:2]

    scale = _WORKING_HEIGHT / float(h) if h > _WORKING_HEIGHT else 1.0
    if scale < 1.0:
        work = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    else:
        work = image
    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)

    quad = _find_paper_quad(work)
    if quad is None:
        quad = _find_document_quad(gray)
    if quad is not None:
        quad_full = quad / scale  # map detection coords back to full resolution
        result = _warp(image, quad_full)
    else:
        bbox = _largest_bbox(gray)
        if bbox is None:
            raise NoDocumentFoundError(
                "No document-like region detected. The photo may lack clear edges "
                "or contrast against the background."
            )
        x, y, bw, bh = (int(v / scale) for v in bbox)
        result = image[y : y + bh, x : x + bw]

    if scan:
        from .enhance import enhance_scan

        result = enhance_scan(result, mode=scan)

    suffix = "_scan" if scan else "_cropped"
    out = output_path or _output_path(input_path, suffix)
    _save_image(result, out)
    return out
