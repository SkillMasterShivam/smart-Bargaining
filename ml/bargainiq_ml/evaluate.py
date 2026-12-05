"""Chronological splitting, metrics, and visual evaluation helpers."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import SERIES_COLUMNS


@dataclass(frozen=True)
class ChronologicalSplit:
    train: pd.DataFrame
    test: pd.DataFrame


def chronological_holdout(frame: pd.DataFrame, holdout_days: int = 28) -> ChronologicalSplit:
    """Split on the last distinct target dates; random splits are intentionally forbidden."""
    dates = pd.Index(pd.to_datetime(frame["date"]).sort_values().unique())
    if len(dates) <= holdout_days:
        raise ValueError(f"Need more than {holdout_days} distinct dates for chronological evaluation.")
    test_dates = set(dates[-holdout_days:])
    test = frame.loc[pd.to_datetime(frame["date"]).isin(test_dates)].copy()
    train = frame.loc[~pd.to_datetime(frame["date"]).isin(test_dates)].copy()
    if train.empty or test.empty:
        raise ValueError("Chronological split produced an empty train or test partition.")
    return ChronologicalSplit(train=train, test=test)


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    actual_values = np.asarray(actual, dtype=float)
    predicted_values = np.asarray(predicted, dtype=float)
    errors = actual_values - predicted_values
    denominator = float(np.abs(actual_values).sum())
    return {
        "mae": float(np.abs(errors).mean()),
        "rmse": float(np.sqrt(np.mean(np.square(errors)))),
        "wape": float(np.abs(errors).sum() / denominator) if denominator else 0.0,
    }


def representative_series(frame: pd.DataFrame) -> tuple[int, int]:
    series = frame.groupby(SERIES_COLUMNS, sort=True).size().sort_values(ascending=False)
    store_nbr, item_nbr = series.index[0]
    return int(store_nbr), int(item_nbr)
