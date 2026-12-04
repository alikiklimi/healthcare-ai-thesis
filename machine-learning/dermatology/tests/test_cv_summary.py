"""5-fold CV summary over synthetic run records (no real data, no weights)."""
import json

import pytest

from derm_ml.cv_summary import CVSetting, render_markdown, select_records, summarize

CLASSES = ["akiec", "bcc", "mel"]
SETTING = CVSetting(model="small_cnn", lr=3e-4, epochs=20, patience=4)


def write_record(runs, *, fold, lr=3e-4, epochs=20, patience=4, model="small_cnn", started="2026-12-03T00:00:00",
                 bal=0.5, commit="abc", dirty=False, split="fp1"):
    rec = {
        "config": {"model": model, "fold": fold, "lr": lr, "epochs": epochs, "patience": patience},
        "provenance": {"git": {"commit": commit, "dirty": dirty}, "split_fingerprint": split, "started_utc": started},
        "classes": CLASSES,
        "best_epoch": 3,
        "history": [{}] * 5,
        "val_metrics": {"balanced_accuracy": bal, "macro_f1": bal - 0.1, "macro_auroc_ovr": bal + 0.3,
                        "accuracy": bal + 0.05, "recall": {c: bal for c in CLASSES}},
    }
    path = runs / f"{model}-fold{fold}-lr{lr}-e{epochs}p{patience}-{started.replace(':', '')}.json"
    path.write_text(json.dumps(rec))
    return path


@pytest.fixture
def runs(tmp_path):
    for f, b in enumerate([0.50, 0.52, 0.54, 0.56, 0.58]):
        write_record(tmp_path, fold=f, bal=b)
    return tmp_path


def test_selects_matching_setting_only(runs):
    write_record(runs, fold=0, lr=1e-3, bal=0.99)          # other LR from the fold-0 grid
    write_record(runs, fold=1, epochs=12, bal=0.99)        # other epoch cap
    write_record(runs, fold=2, model="resnet18", bal=0.99)  # other model
    recs = select_records(runs, SETTING)
    assert [r["config"]["fold"] for r in recs] == [0, 1, 2, 3, 4]
    assert all(r["val_metrics"]["balanced_accuracy"] < 0.9 for r in recs)


def test_latest_record_wins_for_a_repeated_fold(runs):
    write_record(runs, fold=3, started="2026-12-04T00:00:00", bal=0.70)
    recs = select_records(runs, SETTING)
    assert recs[3]["val_metrics"]["balanced_accuracy"] == 0.70


def test_missing_fold_is_an_error(tmp_path):
    for f in range(4):
        write_record(tmp_path, fold=f)
    with pytest.raises(ValueError, match="fold 4"):
        select_records(tmp_path, SETTING)


def test_dirty_record_is_rejected(runs):
    write_record(runs, fold=2, started="2026-12-04T00:00:00", dirty=True)
    with pytest.raises(ValueError, match="dirty"):
        select_records(runs, SETTING)


def test_mixed_split_is_rejected(runs):
    write_record(runs, fold=2, started="2026-12-04T00:00:00", split="other")
    with pytest.raises(ValueError, match="split"):
        select_records(runs, SETTING)


def test_summary_mean_and_sample_sd(runs):
    s = summarize(select_records(runs, SETTING), SETTING)
    bal = s["metrics"]["balanced_accuracy"]
    assert bal["mean"] == pytest.approx(0.54)
    assert bal["sd"] == pytest.approx(0.0316228, abs=1e-6)  # sample SD (n-1)
    assert bal["folds"] == pytest.approx([0.50, 0.52, 0.54, 0.56, 0.58])
    assert s["per_class_recall"]["mel"]["mean"] == pytest.approx(0.54)
    assert s["best_epochs"] == [3, 3, 3, 3, 3]
    assert s["epochs_run"] == [5, 5, 5, 5, 5]


def test_markdown_states_it_is_not_a_test_result(runs):
    s = summarize(select_records(runs, SETTING), SETTING)
    md = render_markdown([s])
    assert "| small_cnn |" in md
    assert "0.540 ± 0.032" in md
    assert "not a final test result" in md.lower()
    assert "cv_notes.md" in md
