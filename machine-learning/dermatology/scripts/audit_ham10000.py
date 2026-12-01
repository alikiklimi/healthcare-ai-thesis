"""HAM10000 + ISIC 2018 Task 3 test: safe extraction and data audit (aggregates only).

Usage: python -I ham_audit.py <downloads_dir> <out_dir> <report_json>
Treats all downloaded files as untrusted data: zip member names are checked
before extraction (no absolute paths, no '..', only .jpg files, no links).
"""
import csv
import hashlib
import json
import stat
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from PIL import Image

Image.MAX_IMAGE_PIXELS = 50_000_000  # guard against decompression bombs
CLASSES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]


def safe_extract(zip_path: Path, dest: Path) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"CRC error in {zip_path.name}: {bad}")
        for info in z.infolist():
            if info.is_dir():
                continue
            p = PurePosixPath(info.filename)
            mode = info.external_attr >> 16
            if p.is_absolute() or ".." in p.parts or stat.S_ISLNK(mode):
                raise SystemExit(f"Unsafe member in {zip_path.name}: {info.filename}")
            if p.name.startswith("._") or "__MACOSX" in p.parts:
                continue
            if p.suffix.lower() != ".jpg":
                print(f"  skipping non-image member: {info.filename}")
                continue
            target = dest / p.name  # flatten; names are unique ISIC ids
            if target.exists():
                raise SystemExit(f"Duplicate file name across archives: {p.name}")
            with z.open(info) as src, open(target, "wb") as out:
                out.write(src.read())
            n += 1
    return n


def dhash(img: Image.Image, size: int = 8) -> int:
    g = img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    px = list(g.getdata())
    bits = 0
    for r in range(size):
        for c in range(size):
            bits = (bits << 1) | (px[r * (size + 1) + c] > px[r * (size + 1) + c + 1])
    return bits


def scan(folder: Path) -> dict:
    out = {}
    for f in sorted(folder.glob("*.jpg")):
        data = f.read_bytes()
        try:
            with Image.open(f) as im:
                im.verify()
            with Image.open(f) as im:
                size, mode, h = im.size, im.mode, dhash(im)
        except Exception as e:  # corrupt image
            out[f.stem] = {"error": repr(e)}
            continue
        out[f.stem] = {"sha256": hashlib.sha256(data).hexdigest(), "size": size, "mode": mode, "dhash": h}
    return out


def main(downloads: Path, out_dir: Path, report_path: Path) -> None:
    img_dir, test_dir = out_dir / "images", out_dir / "isic2018_test_images"
    rep = {}
    if not any(img_dir.glob("*.jpg")):
        rep["extracted_train"] = sum(safe_extract(downloads / f"HAM10000_images_part_{i}.zip", img_dir) for i in (1, 2))
    if not any(test_dir.glob("*.jpg")):
        rep["extracted_test"] = safe_extract(downloads / "ISIC2018_Task3_Test_Images.zip", test_dir)
    for name in ("HAM10000_metadata.csv", "ISIC2018_Task3_Test_GroundTruth.csv"):
        (out_dir / name).write_bytes((downloads / name).read_bytes())

    meta = list(csv.DictReader(open(out_dir / "HAM10000_metadata.csv", newline="")))
    rep["metadata_columns"] = list(meta[0].keys())
    rep["n_rows"] = len(meta)
    rep["n_images_unique"] = len({r["image_id"] for r in meta})
    lesions = defaultdict(list)
    for r in meta:
        lesions[r["lesion_id"]].append(r)
    rep["n_lesions"] = len(lesions)
    rep["images_per_lesion"] = dict(sorted(Counter(len(v) for v in lesions.values()).items()))
    rep["lesions_with_conflicting_dx"] = sum(len({r["dx"] for r in v}) > 1 for v in lesions.values())
    rep["dx_images"] = dict(Counter(r["dx"] for r in meta))
    rep["dx_lesions"] = dict(Counter(v[0]["dx"] for v in lesions.values()))
    rep["dx_type"] = dict(Counter(r["dx_type"] for r in meta))
    rep["dx_by_dx_type"] = {d: dict(Counter(r["dx_type"] for r in meta if r["dx"] == d)) for d in CLASSES}
    rep["sex"] = dict(Counter(r["sex"] for r in meta))
    ages = [float(r["age"]) for r in meta if r["age"] not in ("", "NA")]
    rep["age"] = {"missing": len(meta) - len(ages), "min": min(ages), "max": max(ages),
                  "median": sorted(ages)[len(ages) // 2]}
    rep["localization"] = dict(Counter(r["localization"] for r in meta).most_common())
    for extra in set(rep["metadata_columns"]) - {"lesion_id", "image_id", "dx", "dx_type", "age", "sex", "localization"}:
        rep.setdefault("other_columns", {})[extra] = dict(Counter(r[extra] for r in meta).most_common(10))

    gt = list(csv.DictReader(open(out_dir / "ISIC2018_Task3_Test_GroundTruth.csv", newline="")))
    rep["test_gt_columns"] = list(gt[0].keys())
    rep["test_rows"] = len(gt)
    rep["test_dx_images"] = dict(Counter(r["dx"] for r in gt))
    test_lesions = defaultdict(list)
    for r in gt:
        test_lesions[r["lesion_id"]].append(r)
    rep["test_n_lesions"] = len(test_lesions)
    rep["test_images_per_lesion"] = dict(sorted(Counter(len(v) for v in test_lesions.values()).items()))
    rep["test_dx_type"] = dict(Counter(r["dx_type"] for r in gt))
    rep["test_dataset_source"] = dict(Counter(r.get("dataset", "") for r in gt))
    rep["test_lesion_ids_shared_with_train"] = len(set(test_lesions) & {r["lesion_id"] for r in meta})

    train, test = scan(img_dir), scan(test_dir)
    id_col = "image_id"
    rep["train_files"], rep["test_files"] = len(train), len(test)
    rep["metadata_without_file"] = len({r["image_id"] for r in meta} - set(train))
    rep["files_without_metadata"] = len(set(train) - {r["image_id"] for r in meta})
    rep["test_gt_without_file"] = len({r[id_col] for r in gt} - set(test))
    rep["corrupt"] = [k for k, v in {**train, **test}.items() if "error" in v]
    ok_t = {k: v for k, v in train.items() if "error" not in v}
    ok_s = {k: v for k, v in test.items() if "error" not in v}
    rep["train_sizes"] = dict(Counter(f"{v['size'][0]}x{v['size'][1]}" for v in ok_t.values()).most_common(5))
    rep["test_sizes"] = dict(Counter(f"{v['size'][0]}x{v['size'][1]}" for v in ok_s.values()).most_common(5))
    rep["modes"] = dict(Counter(v["mode"] for v in {**ok_t, **ok_s}.values()))

    # Exact duplicates
    by_sha = defaultdict(list)
    for k, v in ok_t.items():
        by_sha[v["sha256"]].append(k)
    rep["train_exact_dup_groups"] = sum(len(v) > 1 for v in by_sha.values())
    lesion_of = {r["image_id"]: r["lesion_id"] for r in meta}
    rep["train_exact_dups_across_lesions"] = sum(len({lesion_of[i] for i in v}) > 1 for v in by_sha.values() if len(v) > 1)
    rep["test_exact_in_train"] = sum(v["sha256"] in by_sha for v in ok_s.values())

    # Near duplicates by dHash Hamming distance (<= 4 of 64 bits)
    def near_pairs(a: dict, b: dict, same: bool, thr: int = 4):
        items_b = list(b.items())
        pairs = []
        for i, (ka, va) in enumerate(a.items()):
            for kb, vb in (items_b[i + 1:] if same else items_b):
                if bin(va["dhash"] ^ vb["dhash"]).count("1") <= thr:
                    pairs.append((ka, kb))
        return pairs

    tn = near_pairs(ok_s, ok_t, same=False)
    rep["test_near_dup_of_train_pairs"] = len(tn)
    rep["test_images_with_near_dup_in_train"] = len({a for a, _ in tn})
    trn = near_pairs(ok_t, ok_t, same=True)
    rep["train_near_dup_pairs"] = len(trn)
    rep["train_near_dup_pairs_across_lesions"] = sum(lesion_of[a] != lesion_of[b] for a, b in trn)
    rep["near_dup_method"] = "dHash 8x8 (64-bit), Hamming distance <= 4; candidate pairs, not confirmed duplicates"
    # Non-identifying ids only (public ISIC ids) for later manual review
    rep["sample_test_near_dup_pairs"] = tn[:20]
    rep["sample_train_cross_lesion_near_dup_pairs"] = [(a, b) for a, b in trn if lesion_of[a] != lesion_of[b]][:20]

    report_path.write_text(json.dumps(rep, indent=2, default=str))
    print(json.dumps({k: v for k, v in rep.items() if not k.startswith("sample_")}, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
