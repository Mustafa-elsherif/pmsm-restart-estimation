import sys
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

from src.thermal import STEP_SECONDS, to_10s  # noqa: E402

model = joblib.load(ROOT / "models" / "thermal_model.joblib")

app = FastAPI(title="PMSM Rotor Temperature After Restart")


class Reading(BaseModel):
    u_d: float = Field(ge=-200, le=200, description="d-axis voltage (V)")
    u_q: float = Field(ge=-200, le=200, description="q-axis voltage (V)")
    i_d: float = Field(ge=-400, le=400, description="d-axis current (A)")
    i_q: float = Field(ge=-400, le=400, description="q-axis current (A)")
    motor_speed: float = Field(ge=-1000, le=8000, description="motor speed (rpm)")
    ambient: float = Field(ge=-20, le=60, description="ambient temperature (°C)")
    coolant: float = Field(ge=-20, le=120, description="coolant temperature (°C)")


class PredictRequest(BaseModel):
    readings: list[Reading] = Field(
        min_length=20,
        max_length=28800,
        description="Readings since the restart, 2 per second (at least 10 seconds, at most 4 hours)",
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = []
    for e in exc.errors():
        place = " -> ".join(str(x) for x in e["loc"] if x != "body")
        errors.append(f"{place}: {e['msg']}")
    return JSONResponse(status_code=422, content={"error": "Invalid input", "details": errors})


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None}


@app.post("/predict")
def predict(request: PredictRequest):
    df = pd.DataFrame([r.model_dump() for r in request.readings])
    df["profile_id"] = 0
    steps = to_10s(df)
    mid, low, high = model.estimate(steps)

    history = []
    for k in range(0, len(steps), 6):
        history.append({
            "minute": round(k * STEP_SECONDS / 60, 1),
            "estimate": round(float(mid[k]), 1),
            "low": round(float(low[k]), 1),
            "high": round(float(high[k]), 1),
        })

    return {
        "minutes_since_restart": round(len(steps) * STEP_SECONDS / 60, 1),
        "estimate": round(float(mid[-1]), 1),
        "low": round(float(low[-1]), 1),
        "high": round(float(high[-1]), 1),
        "history": history,
    }
