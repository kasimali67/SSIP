"""Show what the OCR deskew step does to some images (angle found, output saved for a look).

Run from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/deskew_probe.py .tmp/ocr_eval/cards/card-01.png ...
Writes <name>-deskewed.png next to .tmp/deskew_probe/.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import cv2
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ocr_engine import _preprocess  # noqa: E402


def main() -> int:
    out_dir = REPO_DIR / ".tmp" / "deskew_probe"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:]:
        path = Path(name)
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        dark = np.column_stack(np.where(gray < 200))
        rect = cv2.minAreaRect(dark.astype(np.float32))
        print(f"{path.name}: {gray.shape[1]}x{gray.shape[0]}, dark pixels {len(dark)}, minAreaRect {rect}")
        png = _preprocess(io.BytesIO(path.read_bytes()))
        (out_dir / f"{path.stem}-deskewed.png").write_bytes(png)
    print(f"cv2 {cv2.__version__}; outputs in {out_dir.relative_to(REPO_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
