"""Leakage-safe feature construction for daily demand forecasts."""

from __future__ import annotations

import pandas as pd

from .config import SERIES_COLUMNS, TARGET_COLUMN


def build_features(prepared: pd.DataFrame) -> pd.DataFrame:
    """Build target-date features using only earlier observed sales in each series.

    Each output row is indexed by its forecast/target date. Its lag and rolling
    statistics are shifted by one row before calculation, so they cannot include
    that date's ``unit_sales`` or any future sale. Calendar and promotion fields
    describe the target date and are known/planned inputs, not observed sales.
    """
    required = {"date", *SERIES_COLUMNS, "family", "class", "unit_sales", "onpromotion"}
    missing = sorted(required.difference(prepared.columns))
    if missing:
        raise ValueError(f"Prepared data is missing required columns: {', '.join(missing)}")
    frame = prepared.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="raise")
    frame = frame.sort_values([*SERIES_COLUMNS, "date"]).reset_index(drop=True)
    grouped = frame.groupby(SERIES_COLUMNS, sort=False)["unit_sales"]
    frame["lag_1_sales"] = grouped.shift(1)
    frame["lag_7_sales"] = grouped.shift(7)
    previous_sales = grouped.shift(1)
    frame["rolling_7_day_mean_sales"] = previous_sales.groupby(
        [frame[column] for column in SERIES_COLUMNS], sort=False
    ).transform(lambda values: values.rolling(7, min_periods=1).mean())
    frame["rolling_28_day_mean_sales"] = previous_sales.groupby(
        [frame[column] for column in SERIES_COLUMNS], sort=False
    ).transform(lambda values: values.rolling(28, min_periods=28).mean())
    frame["day_of_week"] = frame["date"].dt.dayofweek
    frame["month"] = frame["date"].dt.month
    frame["weekend_flag"] = (frame["day_of_week"] >= 5).astype("int8")
    frame["promotion_flag"] = frame["onpromotion"].fillna(False).astype("int8")
    frame[TARGET_COLUMN] = frame["unit_sales"].astype(float)
    return frame
