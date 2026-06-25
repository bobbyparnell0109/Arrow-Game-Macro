"""Turn a screenshot into a :class:`~arrow_macro.solver.Board`.

Two detection strategies are provided:

* **Template matching** (recommended, most reliable): you supply one cropped
  image per arrow direction during calibration; each cell is matched against
  the four templates and the best score wins. Robust to the game's exact art.
* **Geometric heuristic** (zero-setup fallback): isolates the arrow shape in a
  cell and infers the direction from where the shape "tapers" to a tip. Good
  enough to bootstrap, but template matching is preferred for real play.

OpenCV / NumPy are imported lazily so the rest of the package (solver, backends,
tests) works without them installed.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from .config import Calibration
from .solver import Board, Direction, Tile


def _require_cv2():
    try:
        import cv2  # noqa: F401
        import numpy as np  # noqa: F401
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "Vision requires opencv-python and numpy. Install with:\n"
            "    pip install opencv-python numpy"
        ) from exc
    import cv2
    import numpy as np
    return cv2, np


# --------------------------------------------------------------------- helpers
def load_image(path: str):
    cv2, _ = _require_cv2()
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Could not read image: {path}")
    return img


def _cell_image(img, calib: Calibration, row: int, col: int, pad: float = 0.12):
    """Crop the sub-image for one board cell, trimmed by ``pad`` to avoid
    bleeding into neighbouring cells / gridlines."""
    cx, cy = calib.cell_center(row, col)
    half_w = calib.cell_w * (0.5 - pad)
    half_h = calib.cell_h * (0.5 - pad)
    x0 = max(0, int(cx - half_w))
    y0 = max(0, int(cy - half_h))
    x1 = min(img.shape[1], int(cx + half_w))
    y1 = min(img.shape[0], int(cy + half_h))
    return img[y0:y1, x0:x1]


def _foreground_mask(cell):
    """Binary mask of the arrow shape within a cell (Otsu, polarity-agnostic)."""
    cv2, np = _require_cv2()
    gray = cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Ensure the arrow is the white (foreground) blob, not the background.
    if mask.mean() > 127:
        mask = cv2.bitwise_not(mask)
    return mask


def _is_empty(cell, min_fg_ratio: float = 0.02) -> bool:
    """Heuristic: a near-uniform cell with very little foreground is empty."""
    _, np = _require_cv2()
    if cell.size == 0:
        return True
    mask = _foreground_mask(cell)
    return (mask > 0).mean() < min_fg_ratio


# ------------------------------------------------------------- heuristic detect
def detect_direction_heuristic(cell) -> Optional[Direction]:
    """Infer arrow direction from the shape's taper.

    An arrowhead concentrates mass at the base and tapers toward the tip. We
    compare the foreground mass in the four halves of the cell; the tip side
    has the least mass, so the arrow points toward the lightest half. This is a
    best-effort fallback -- prefer template matching for production use.
    """
    _, np = _require_cv2()
    mask = _foreground_mask(cell).astype(bool)
    if mask.sum() == 0:
        return None
    h, w = mask.shape
    ys, xs = np.nonzero(mask)
    # Normalised centroid relative to the cell centre.
    cx = xs.mean() / w - 0.5
    cy = ys.mean() / h - 0.5
    # The centroid sits toward the *base* (heavy side), so the tip is opposite.
    if abs(cx) >= abs(cy):
        return Direction.LEFT if cx > 0 else Direction.RIGHT
    return Direction.UP if cy > 0 else Direction.DOWN


# ------------------------------------------------------------- template detect
class TemplateMatcher:
    def __init__(self, calib: Calibration, templates_dir: str):
        cv2, _ = _require_cv2()
        self.templates: Dict[Direction, "any"] = {}
        for name, fname in calib.templates.items():
            path = os.path.join(templates_dir, fname)
            if os.path.exists(path):
                tmpl = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                if tmpl is not None:
                    self.templates[Direction[name]] = tmpl
        if not self.templates:
            raise RuntimeError(
                f"No templates found in {templates_dir!r}. Run calibration to "
                "create up/down/left/right crops, or use the heuristic detector."
            )

    def detect(self, cell, threshold: float = 0.45) -> Optional[Direction]:
        cv2, np = _require_cv2()
        if cell.size == 0:
            return None
        gray = cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY)
        best_dir, best_score = None, -1.0
        for direction, tmpl in self.templates.items():
            th, tw = tmpl.shape
            ch, cw = gray.shape
            if ch < th or cw < tw:
                scale = min(ch / th, cw / tw) * 0.95
                if scale <= 0:
                    continue
                resized = cv2.resize(tmpl, (max(1, int(tw * scale)),
                                            max(1, int(th * scale))))
            else:
                resized = tmpl
            res = cv2.matchTemplate(gray, resized, cv2.TM_CCOEFF_NORMED)
            score = float(res.max())
            if score > best_score:
                best_dir, best_score = direction, score
        return best_dir if best_score >= threshold else None


# -------------------------------------------------------------------- top level
def detect_board(
    image_path_or_img,
    calib: Calibration,
    templates_dir: Optional[str] = None,
) -> Board:
    """Read a board from a screenshot using the configured grid geometry.

    Falls back to the geometric heuristic when no usable templates exist.
    """
    cv2, _ = _require_cv2()
    img = (load_image(image_path_or_img)
           if isinstance(image_path_or_img, str) else image_path_or_img)

    matcher: Optional[TemplateMatcher] = None
    if templates_dir:
        try:
            matcher = TemplateMatcher(calib, templates_dir)
        except RuntimeError:
            matcher = None

    board = Board(rows=calib.rows, cols=calib.cols)
    for r in range(calib.rows):
        for c in range(calib.cols):
            cell = _cell_image(img, calib, r, c)
            if _is_empty(cell):
                continue
            direction = (matcher.detect(cell) if matcher
                         else detect_direction_heuristic(cell))
            if direction is None:
                direction = detect_direction_heuristic(cell)
            if direction is not None:
                board.tiles[(r, c)] = Tile(direction)
    return board
