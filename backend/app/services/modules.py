"""Static catalogue of research modules. Statuses change as work lands; no inference in this module."""
from app.schemas.system import ResearchModule

DISCLAIMER = (
    "Research prototype for a BSc dissertation. Not a medical device. "
    "Not for diagnosis, treatment or any medical decision."
)

MODULES: tuple[ResearchModule, ...] = (
    ResearchModule(
        id="diabetes",
        title="Diabetes classification",
        description="Seven models, from a baseline to an MLP, on three public datasets.",
        status="available",
        core=True,
    ),
    ResearchModule(
        id="dermatology",
        title="Dermoscopic image classification",
        description="ResNet-18 transfer learning on HAM10000, tested once on ISIC 2018.",
        status="available",
        core=True,
    ),
    ResearchModule(
        id="analytics",
        title="Age / BMI analytics",
        description="Descriptive statistics on the designated research dataset.",
        status="available",
        core=True,
    ),
    ResearchModule(
        id="explainability",
        title="Explainability",
        description=(
            "SHAP explanations on the diabetes page; Grad-CAM maps for the dissertation only. "
            "Both describe the model, not causes."
        ),
        status="available",
        core=False,
    ),
    ResearchModule(
        id="covid",
        title="COVID-19 classification",
        description="Deferred: individual-level labelled data raise access, privacy and label-bias problems.",
        status="deferred",
        core=False,
    ),
    ResearchModule(
        id="forecasting",
        title="Time-series forecasting",
        description="WHO weekly reported cases, backtested against simple baselines.",
        status="available",
        core=False,
    ),
)


def list_modules() -> list[ResearchModule]:
    return list(MODULES)
