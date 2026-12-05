"""Typed, validated interface for saved next-day demand models."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd

from .config import FEATURE_COLUMNS


@dataclass(frozen=True)
class DemandPredictionInput:
    lag_1_sales: float | None
    lag_7_sales: float | None
    rolling_7_day_mean_sales: float | None
    rolling_28_day_mean_sales: float | None
    day_of_week: int
    month: int
    weekend_flag: int
    promotion_flag: int
    store_nbr: int
    item_nbr: int
    family: str
    product_class: int

    def to_frame(self) -> pd.DataFrame:
        if not 0 <= self.day_of_week <= 6:
            raise ValueError("day_of_week must be between 0 and 6")
        if not 1 <= self.month <= 12:
            raise ValueError("month must be between 1 and 12")
        if self.weekend_flag not in (0, 1) or self.promotion_flag not in (0, 1):
            raise ValueError("weekend_flag and promotion_flag must be 0 or 1")
        if self.store_nbr < 1 or self.item_nbr < 1 or self.product_class < 0:
            raise ValueError("identifiers must be non-negative, with positive store and item identifiers")
        if not self.family.strip():
            raise ValueError("family must not be blank")
        return pd.DataFrame(
            [{
                "lag_1_sales": self.lag_1_sales,
                "lag_7_sales": self.lag_7_sales,
                "rolling_7_day_mean_sales": self.rolling_7_day_mean_sales,
                "rolling_28_day_mean_sales": self.rolling_28_day_mean_sales,
                "day_of_week": self.day_of_week,
                "month": self.month,
                "weekend_flag": self.weekend_flag,
                "promotion_flag": self.promotion_flag,
                "store_nbr": self.store_nbr,
                "item_nbr": self.item_nbr,
                "family": self.family,
                "class": self.product_class,
            }],
            columns=FEATURE_COLUMNS,
        )


class DemandPredictor:
    def __init__(self, model: object) -> None:
        self._model = model

    def predict_next_day(self, values: DemandPredictionInput) -> float:
        prediction = float(self._model.predict(values.to_frame())[0])
        return max(0.0, prediction)


def load_predictor(model_path: Path) -> DemandPredictor:
    if not model_path.is_file():
        raise FileNotFoundError(f"Demand model artifact not found: {model_path}")
    return DemandPredictor(joblib.load(model_path))
