"""Reference outputs of the backend's dermatology preprocessing, for the browser port's test.

Run from the repository root with the backend environment:
  backend/.venv/bin/python frontend/scripts/make_derm_preprocess_fixture.py
Images are generated from a formula that `dermatologyPreprocess.test.ts` repeats, encoded as PNG
(lossless) and passed through `app.services.dermatology_onnx.preprocess`, the exact function the
backend uses. No dataset image is involved.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.dermatology_onnx import preprocess  # noqa: E402

CASES = [(600, 450), (90, 120), (300, 256), (257, 640)]  # HAM size (downscale), upscale, no resize, odd sizes
N_SAMPLES = 1000


def pixels(w: int, h: int) -> np.ndarray:
    y, x = np.mgrid[0:h, 0:w]
    channels = [(x * x * 3 + y * 5 + x * y + c * 71 + (x ^ y) * 11) & 255 for c in range(3)]
    return np.stack(channels, axis=-1).astype(np.uint8)


def sample_indices(n_total: int, n: int) -> list[int]:
    out, s = [], 12345
    for _ in range(n):
        s = (s * 1103515245 + 12345) % 2**31
        out.append(s % n_total)
    return out


cases = []
for w, h in CASES:
    buf = io.BytesIO()
    Image.fromarray(pixels(w, h), "RGB").save(buf, format="PNG")
    x = preprocess(buf.getvalue()).reshape(-1)
    idx = sample_indices(x.size, N_SAMPLES)
    cases.append({"width": w, "height": h, "indices": idx, "values": [float(x[i]) for i in idx],
                  "sum": float(x.astype(np.float64).sum())})
out = ROOT / "frontend" / "src" / "lib" / "__fixtures__" / "dermPreprocess.json"
out.write_text(json.dumps({"generator": "frontend/scripts/make_derm_preprocess_fixture.py", "cases": cases}) + "\n")
print(f"wrote {out} ({out.stat().st_size} bytes)")
