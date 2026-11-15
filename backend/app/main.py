"""Healthcare AI thesis API scaffold. No medical inference implemented."""
from fastapi import FastAPI

app = FastAPI(title="Healthcare AI Research API", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok", "mode": "research_prototype"}
