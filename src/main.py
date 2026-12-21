from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import logging
import pickle
import uuid

from src.schemas.schemas import GameStateInput
from src.DOCUMENTATION.DATA_DICTIONARIES.CHALLENGE_DISTRIBUTIONS import ChallengeType as CT

#PRODUCT VERSION
PRODUCT_VERSION = "0.0.0"

app = FastAPI(title="NBA Draft Optimizer API", version=PRODUCT_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


#API endpoints

@app.get("/health")
def health_check():
    return {"status": "ok"}

#change to get
@app.post("/challenge")
async def initialize_draft(payload: GameStateInput) -> dict:

    #-- Paths ────────────────────────────────────────────────────────────────────
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    WPA_PATH = PROJECT_ROOT / "data" / "wpa_challenge_values_sim.parquet"
    
    #1 - read the wpa json payload
    data = pd.read_parquet(WPA_PATH)

    #2 - round down time elapsed
    time = (payload.time_elapsed // 45) * 45

    #3 - based on game state, 
    values = data[(data["line"] == int(payload.spread)) & (data["gt"] == time) & (data["m"] == payload.score_margin)].iloc[0]
    breakeven_save1 = (values["ev1"] / values[payload.challenge_type]) * 100
    breakeven_save2 = (values["ev2"] / (values[payload.challenge_type] + values["ev1"])) * 100
    return {
        "wpa": round(values[payload.challenge_type] * 100, 1),
        "breakeven_save1": round(breakeven_save1),
        "breakeven_save2": round(breakeven_save2),
    }


#-- Heatmap ────────────────────────────────────────────────────────────────────
HEATMAP_SIM_PATH = Path(__file__).resolve().parent.parent / "data" / "wpa_challenge_values_sim.parquet"
HEATMAP_MIN_SAMPLES = 50        # states reached by fewer simulations are too noisy to show
QUARTER_SECONDS = 720
REGULATION_SECONDS = 2880
BREAKEVEN_CAP = 100.0           # at or above 100% the challenge is never worth using


@lru_cache(maxsize=1)
def _sim_table() -> pd.DataFrame:
    """Load the simulated EV table once per process."""
    return pd.read_parquet(HEATMAP_SIM_PATH)


@app.get("/heatmap")
def heatmap(
    challenge_type: CT,
    challenges_remaining: int = Query(1, ge=1, le=2),
    y_axis: Literal["margin", "spread"] = "margin",
    fixed: float = 0.0,
) -> dict:
    """Breakeven confidence (%) over game time × score margin or spread.

    The axis not on the y-axis is held at ``fixed`` (a spread when y_axis is
    "margin", a score margin when y_axis is "spread").

    Cells are null where the value isn't trustworthy:
      - the state was reached by fewer than HEATMAP_MIN_SAMPLES simulations
      - quarter boundaries (gt = 720/1440/2160), where possession resets and the
        win-probability source gives possession-type calls ~0 value
      - the WPA value is missing
    Values are clipped to [0, 100]; 100 means the challenge is never worth using.
    """
    if challenge_type is CT.ALREADY_IN_YOUR_FAVOR:
        raise HTTPException(status_code=422, detail="challenge_type must be a challengeable call")

    data = _sim_table()
    if y_axis == "margin":
        line = int(max(-15, min(15, round(fixed))))
        rows = data[data["line"] == line]
        y_col = "m"
    else:
        margin = int(max(-20, min(20, round(fixed))))
        rows = data[data["m"] == margin]
        y_col = "line"
    rows = rows[rows["gt"] < REGULATION_SECONDS].copy()

    wpa = rows[challenge_type.value]
    if challenges_remaining == 1:
        gain, hold = wpa, rows["ev1"]
    else:
        gain, hold = wpa + rows["ev1"], rows["ev2"]

    # A non-positive gain means overturning doesn't help: never worth a challenge.
    breakeven = (hold / gain.where(gain > 0) * 100).fillna(BREAKEVEN_CAP).clip(0, BREAKEVEN_CAP)

    unreliable = (
        (rows["sim_sample_size"] < HEATMAP_MIN_SAMPLES)
        | ((rows["gt"] % QUARTER_SECONDS == 0) & (rows["gt"] > 0))
        | wpa.isna()
    )
    rows["breakeven"] = breakeven.round(1).mask(unreliable)

    # Reindex so every heatmap shares the same full time axis (0 … 2835s).
    all_times = sorted(t for t in data["gt"].unique() if t < REGULATION_SECONDS)
    grid = rows.pivot(index=y_col, columns="gt", values="breakeven").sort_index().reindex(columns=all_times)
    cells = grid.astype(object).where(grid.notna(), None).values.tolist()
    return {
        "x": [float(g) for g in grid.columns],
        "y": [int(v) for v in grid.index],
        "z": cells,  # z[i][j] -> y[i], x[j]
        "cap": BREAKEVEN_CAP,
    }