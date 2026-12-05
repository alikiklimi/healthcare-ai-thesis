"""One-time hold-out evaluation (decision #41) on synthetic images only: no real data, no real weights."""
import gzip
import hashlib
import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
from PIL import Image  # noqa: E402

from derm_ml import holdout  # noqa: E402
from derm_ml.data import CLASSES  # noqa: E402
from derm_ml.splits import build_record, freeze_split  # noqa: E402
from derm_ml.train import TrainConfig, run  # noqa: E402

from test_splits import synthetic_meta  # noqa: E402

TINY = holdout.HoldoutProtocol(model="resnet18", lr=3e-3, epochs=1, seed=20261201, image_size=32, pretrained=False)


def _image(path, dx, rng):
    base = np.full((40, 48, 3), 35 * CLASSES.index(dx), dtype=np.uint8)
    Image.fromarray(base + rng.integers(0, 30, base.shape, dtype=np.uint8)).save(path)


@pytest.fixture
def world(tmp_path):
    """Development images + a refit run + a synthetic 'ISIC 2018' test set with one known-missing image."""
    rng = np.random.default_rng(1)
    meta = synthetic_meta(n_lesions=40, seed=3)
    data = tmp_path / "data"
    (data / "images").mkdir(parents=True)
    for i, dx in zip(meta["image_id"], meta["dx"]):
        _image(data / "images" / f"{i}.jpg", dx, rng)
    split, _ = freeze_split(build_record(meta, "synthetic", seed=0), tmp_path / "results")
    cfg = TrainConfig(model="resnet18", fold=None, lr=TINY.lr, epochs=TINY.epochs, seed=TINY.seed, batch_size=16,
                      image_size=TINY.image_size, num_workers=0, threads=1, pretrained=False)
    refit = run(cfg, data_root=data, results_dir=tmp_path / "results", runs_dir=tmp_path / "runs",
                split_file=split, meta=meta, metadata_sha="synthetic", log=lambda s: None)

    (data / holdout.IMAGES_DIR).mkdir()
    rows = []
    for k in range(30):  # 30 lesions, 1-2 images each, every class present
        dx = CLASSES[k % len(CLASSES)]
        for j in range(1 + k % 2):
            image_id = f"ISIC_9{k:03d}{j}"
            rows.append({"lesion_id": f"HAMTEST_{k:07d}", "image_id": image_id, "dx": dx, "dx_type": "histo",
                         "age": "50.0", "sex": "male", "localization": "back", "dataset": "synthetic"})
            _image(data / holdout.IMAGES_DIR / f"{image_id}.jpg", dx, rng)
    rows.append({"lesion_id": "", "image_id": "ISIC_MISSING", "dx": "nv", "dx_type": "histo", "age": "",
                 "sex": "", "localization": "", "dataset": ""})  # label without an image, like ISIC_0035068
    labels = data / holdout.LABELS_FILE
    labels.write_text(pd.DataFrame(rows).to_csv(index=False))
    kw = dict(protocol=TINY, label_sha256=hashlib.sha256(labels.read_bytes()).hexdigest(),
              expected_label_rows=len(rows), known_missing=("ISIC_MISSING",))
    return tmp_path, data, refit, kw


def _evaluate(world, **extra):
    tmp, data, refit, kw = world
    return holdout.evaluate(refit, data_root=data, results_dir=tmp / "results", runs_dir=tmp / "runs",
                            n_boot=50, require_clean=False, num_workers=0, log=lambda s: None, **(kw | extra))


def test_the_committed_protocol_is_the_one_alice_chose():
    p = holdout.PROTOCOL
    assert (p.model, p.lr, p.epochs, p.seed, p.image_size, p.pretrained) == ("resnet18", 3e-4, 11, 20261201, 224, True)
    assert holdout.KNOWN_MISSING == ("ISIC_0035068",) and holdout.EXPECTED_LABEL_ROWS == 1512


def test_refit_is_checked_against_the_protocol(world):
    tmp, _, refit, _ = world
    check = lambda proto, clean=False: holdout.check_refit(refit, tmp / "runs", proto, require_clean=clean)  # noqa: E731
    assert check(TINY)["config"]["fold"] is None
    with pytest.raises(holdout.HoldoutError, match="epochs"):
        check(replace(TINY, epochs=11))
    with pytest.raises(holdout.HoldoutError, match="lr"):
        check(replace(TINY, lr=3e-4))
    rec = json.loads(refit.read_text())
    if rec["provenance"]["git"]["dirty"] is not False:  # the test tree is usually dirty while developing
        with pytest.raises(holdout.HoldoutError, match="clean"):
            check(TINY, clean=True)


def test_a_fold_run_is_not_a_refit(world):
    tmp, _, refit, _ = world
    rec = json.loads(refit.read_text())
    rec["config"]["fold"] = 0
    refit.write_text(json.dumps(rec))
    with pytest.raises(holdout.HoldoutError, match="fold"):
        holdout.check_refit(refit, tmp / "runs", TINY, require_clean=False)


def test_altered_weights_are_refused(world):
    tmp, _, refit, _ = world
    weights = tmp / "runs" / json.loads(refit.read_text())["run_id"] / "model.pt"
    weights.write_bytes(weights.read_bytes() + b"x")
    with pytest.raises(holdout.HoldoutError, match="SHA-256"):
        holdout.check_refit(refit, tmp / "runs", TINY, require_clean=False)


def test_labels_are_checksummed_and_only_the_known_image_may_be_missing(world):
    _, data, _, kw = world
    df, _, excluded = holdout.load_test_set(data, kw["label_sha256"], kw["expected_label_rows"], kw["known_missing"])
    assert excluded == ["ISIC_MISSING"] and "ISIC_MISSING" not in set(df["image_id"]) and len(df) == 45
    with pytest.raises(holdout.HoldoutError, match="checksum"):
        holdout.load_test_set(data, "0" * 64, kw["expected_label_rows"], kw["known_missing"])
    (data / holdout.IMAGES_DIR / "ISIC_90000.jpg").unlink()
    with pytest.raises(holdout.HoldoutError, match="ISIC_90000"):
        holdout.load_test_set(data, kw["label_sha256"], kw["expected_label_rows"], kw["known_missing"])


def test_bootstrap_resamples_whole_lesions():
    lesions = np.array(["a", "a", "b", "c", "c", "c"])
    inv = np.unique(lesions, return_inverse=True)[1]
    rows_by = [np.flatnonzero(inv == k) for k in range(inv.max() + 1)]
    rng = np.random.default_rng(0)
    for _ in range(50):
        counts = np.bincount(holdout.lesion_resample(rows_by, rng), minlength=len(lesions))
        for rows in rows_by:  # every image of a lesion is drawn the same number of times
            assert len(set(counts[rows])) == 1


def test_bootstrap_is_deterministic_and_exact_for_perfect_predictions():
    y = np.repeat(np.arange(len(CLASSES)), 20)  # 10 lesions per class, so no resample loses a class
    proba = np.eye(len(CLASSES))[y]
    lesions = np.array([f"L{i // 2}" for i in range(len(y))])
    a = holdout.lesion_bootstrap(y, proba, lesions, n_boot=100, seed=7)
    assert a == holdout.lesion_bootstrap(y, proba, lesions, n_boot=100, seed=7)
    assert a["balanced_accuracy"]["lo"] == a["balanced_accuracy"]["hi"] == 1.0


def test_invalid_refit_stops_before_the_test_labels_are_read(world):
    tmp, data, refit, kw = world
    (data / holdout.LABELS_FILE).unlink()  # if the labels were read first, this would be the error
    with pytest.raises(holdout.HoldoutError, match="epochs"):
        _evaluate(world, protocol=replace(TINY, epochs=5))


def test_evaluation_writes_one_record_and_refuses_a_second_run(world):
    tmp = world[0]
    out = _evaluate(world)
    rec = json.loads(out.read_text())
    assert rec["n_images"] == 45 and rec["n_lesions"] == 30 and rec["excluded_images"] == ["ISIC_MISSING"]
    assert rec["refit"]["run_id"] == json.loads(world[2].read_text())["run_id"]
    m = rec["metrics"]
    assert 0 <= m["balanced_accuracy"]["value"] <= 1 and set(m["balanced_accuracy"]) >= {"value", "lo", "hi", "n_valid"}
    assert set(m["recall"]) == set(CLASSES)
    assert "same-source external test set" in rec["note"].lower()
    with gzip.open(tmp / "results" / "ham10000" / rec["scores_file"], "rt") as fh:
        scores = pd.read_csv(fh)
    assert len(scores) == 45 and set(scores.columns) >= {"image_id", "lesion_id", "dx", "pred", *[f"p_{c}" for c in CLASSES]}
    assert (tmp / "results" / "ham10000" / "holdout_isic2018.md").exists()
    with pytest.raises(holdout.HoldoutError, match="already exists"):
        _evaluate(world)
