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
        description="Tabular baselines and an MLP on a public research dataset.",
        status="in_progress",
        core=True,
    ),
    ResearchModule(
        id="dermatology",
        title="Dermoscopic image classification",
        description="Transfer-learning CNN on a defined set of dermoscopic images.",
        status="planned",
        core=True,
    ),
    ResearchModule(
        id="analytics",
        title="Age / BMI analytics",
        description="Descriptive statistics on the designated research dataset.",
        status="planned",
        core=True,
    ),
    ResearchModule(
        id="explainability",
        title="Explainability",
        description="SHAP and Grad-CAM, labelled as model-based explanations.",
        status="planned",
        core=False,
    ),
    ResearchModule(
        id="covid",
        title="COVID-19 classification",
        description="Exploratory; only if a defensible labelled dataset exists.",
        status="planned",
        core=False,
    ),
    ResearchModule(
        id="forecasting",
        title="Time-series forecasting",
        description="Only with genuine longitudinal data and backtesting.",
        status="planned",
        core=False,
    ),
)


def list_modules() -> list[ResearchModule]:
    return list(MODULES)
