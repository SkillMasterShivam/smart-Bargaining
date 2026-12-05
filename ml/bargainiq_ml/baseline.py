"""Honest, simple demand baseline used for comparison with the ML model."""

from __future__ import annotations

import numpy as np
import pandas as pd


def seven_day_moving_average(features: pd.DataFrame) -> np.ndarray:
    """Forecast from prior sales only, safely falling back to lag-one then zero."""
    rolling = pd.to_numeric(features["rolling_7_day_mean_sales"], errors="coerce")
    lag_one = pd.to_numeric(features["lag_1_sales"], errors="coerce")
    return rolling.fillna(lag_one).fillna(0.0).to_numpy(dtype=float)
