"""Calibrated near-duplicate check for HAM10000 and the ISIC 2018 test set.

Usage: python -I ham_neardup.py <ham10000_dir> <out_json>
Each image becomes a 64x64 grayscale centre crop (inner 70%, which drops the
dark dermoscope borders), standardised. Similarity = Pearson correlation.
Calibration: compare known same-lesion pairs with random different-lesion pairs.
Only public ISIC image ids and aggregate counts are written.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

SIDE = 64


def vec(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        w, h = im.size
        cw, ch = int(w * 0.7), int(h * 0.7)
        box = ((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)
        a = np.asarray(im.convert("L").crop(box).resize((SIDE, SIDE), Image.Resampling.BILINEAR), dtype=np.float32)
    a = a.ravel() - a.mean()
    return a / (np.linalg.norm(a) + 1e-6)


def main(root: Path, out: Path) -> None:
    meta = list(csv.DictReader(open(root / "HAM10000_metadata.csv", newline="")))
    gt = list(csv.DictReader(open(root / "ISIC2018_Task3_Test_GroundTruth.csv", newline="")))
    tr_ids = [r["image_id"] for r in meta]
    te_ids = [r["image_id"] for r in gt if (root / "isic2018_test_images" / f"{r['image_id']}.jpg").exists()]
    lesion = {r["image_id"]: r["lesion_id"] for r in meta}
    dx = {r["image_id"]: r["dx"] for r in meta} | {r["image_id"]: r["dx"] for r in gt}
    A = np.stack([vec(root / "images" / f"{i}.jpg") for i in tr_ids])
    B = np.stack([vec(root / "isic2018_test_images" / f"{i}.jpg") for i in te_ids])

    # Calibration distributions
    by_lesion = defaultdict(list)
    for k, i in enumerate(tr_ids):
        by_lesion[lesion[i]].append(k)
    same = np.array([A[g[a]] @ A[g[b]] for g in by_lesion.values() if len(g) > 1
                     for a in range(len(g)) for b in range(a + 1, len(g))])
    rng = np.random.default_rng(0)
    ia, ib = rng.integers(0, len(A), 200_000), rng.integers(0, len(A), 200_000)
    keep = np.array([lesion[tr_ids[x]] != lesion[tr_ids[y]] for x, y in zip(ia, ib)])
    diff = np.einsum("ij,ij->i", A[ia[keep]], A[ib[keep]])
    q = lambda x: {p: round(float(np.quantile(x, p / 100)), 4) for p in (1, 5, 25, 50, 75, 95, 99, 99.9)}
    report = {"method": __doc__.strip().splitlines()[0], "same_lesion_pairs": len(same),
              "same_lesion_corr_quantiles": q(same), "diff_lesion_random_pairs": int(keep.sum()),
              "diff_lesion_corr_quantiles": q(diff), "diff_lesion_max": round(float(diff.max()), 4)}

    thresholds = (0.90, 0.95, 0.98)
    # Train vs train, across different lesions
    cross = {t: [] for t in thresholds}
    for s in range(0, len(A), 1000):
        S = A[s:s + 1000] @ A.T
        for r, c in zip(*np.nonzero(S >= min(thresholds))):
            a, b = s + r, c
            if a < b and lesion[tr_ids[a]] != lesion[tr_ids[b]]:
                for t in thresholds:
                    if S[r, c] >= t:
                        cross[t].append((tr_ids[a], tr_ids[b], round(float(S[r, c]), 4), dx[tr_ids[a]], dx[tr_ids[b]]))
    report["train_cross_lesion_pairs"] = {str(t): len(v) for t, v in cross.items()}
    report["train_cross_lesion_pairs_dx_conflict"] = {str(t): sum(p[3] != p[4] for p in v) for t, v in cross.items()}
    report["sample_train_cross_lesion_ge_0.98"] = sorted(cross[0.98], key=lambda p: -p[2])[:25]

    # Test vs train
    S = B @ A.T
    best = S.max(axis=1)
    arg = S.argmax(axis=1)
    report["test_best_match_quantiles"] = q(best)
    report["test_with_train_match"] = {str(t): int((best >= t).sum()) for t in thresholds}
    hits = [(te_ids[i], tr_ids[arg[i]], round(float(best[i]), 4), dx[te_ids[i]], dx[tr_ids[arg[i]]])
            for i in np.argsort(-best) if best[i] >= 0.90]
    report["test_matches_dx_conflict"] = {str(t): sum(h[3] != h[4] for h in hits if h[2] >= t) for t in thresholds}
    report["sample_test_matches"] = hits[:25]
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if not k.startswith("sample_")}, indent=1))
    print("top test matches:", hits[:8])
    print("top train cross-lesion:", report["sample_train_cross_lesion_ge_0.98"][:8])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
