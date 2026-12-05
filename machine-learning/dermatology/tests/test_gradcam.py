"""Grad-CAM (decision #41) on random-weight models and synthetic images only."""
import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")

from derm_ml import gradcam  # noqa: E402
from derm_ml.data import CLASSES  # noqa: E402
from derm_ml.models import build_model  # noqa: E402


@pytest.fixture
def model():
    torch.manual_seed(0)
    m, _ = build_model("resnet18", len(CLASSES), pretrained=False)
    return m.eval()


def test_heatmap_matches_the_input_size_and_is_scaled_to_0_1(model):
    x = torch.rand(1, 3, 64, 80)
    cam = gradcam.grad_cam(model, x, target=2)
    assert cam.shape == (64, 80) and cam.min() >= 0 and cam.max() == pytest.approx(1.0)
    assert cam.std() > 0  # not a constant map


def test_heatmap_depends_on_the_target_class(model):
    x = torch.rand(1, 3, 64, 64)
    assert not np.allclose(gradcam.grad_cam(model, x, target=0), gradcam.grad_cam(model, x, target=4))


def test_hooks_are_removed_and_the_model_is_unchanged(model):
    before = {k: v.clone() for k, v in model.state_dict().items()}
    gradcam.grad_cam(model, torch.rand(1, 3, 32, 32), target=1)
    assert not model.layer4._forward_hooks and not model.layer4._backward_hooks
    assert all(torch.equal(before[k], v) for k, v in model.state_dict().items())


def test_selection_rule_is_the_first_images_per_class_by_id():
    df = pd.DataFrame({"image_id": ["ISIC_5", "ISIC_1", "ISIC_3", "ISIC_2", "ISIC_4", "ISIC_0"],
                       "dx": ["nv", "nv", "mel", "nv", "mel", "nv"]})
    assert gradcam.select_images(df, per_class=2) == ["ISIC_3", "ISIC_4", "ISIC_0", "ISIC_1"]  # mel, then nv


def test_overlay_is_an_rgb_image_of_the_same_size():
    rgb = np.full((20, 30, 3), 128, dtype=np.uint8)
    cam = np.linspace(0, 1, 600).reshape(20, 30)
    out = gradcam.overlay(rgb, cam)
    assert out.shape == (20, 30, 3) and out.dtype == np.uint8 and not np.array_equal(out, rgb)


def test_gradcam_refuses_to_run_before_the_holdout_evaluation(tmp_path):
    with pytest.raises(gradcam.GradCamError, match="hold-out"):
        gradcam.run(tmp_path / "refit.json", holdout_record=tmp_path / "missing.json", data_root=tmp_path,
                    out_dir=tmp_path / "out")
