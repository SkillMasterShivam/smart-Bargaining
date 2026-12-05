"""Shared configuration and schema constants for demand forecasting."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


RAW_TRAIN_COLUMNS = {"date", "store_nbr", "item_nbr", "unit_sales", "onpromotion"}
RAW_ITEM_COLUMNS = {"item_nbr", "family", "class", "perishable"}
IDENTIFIER_COLUMNS = ["store_nbr", "item_nbr", "family", "class"]
NUMERIC_FEATURES = [
    "lag_1_sales",
    "lag_7_sales",
    "rolling_7_day_mean_sales",
    "rolling_28_day_mean_sales",
    "day_of_week",
    "month",
    "weekend_flag",
    "promotion_flag",
]
CATEGORICAL_FEATURES = IDENTIFIER_COLUMNS
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "next_day_unit_sales"
SERIES_COLUMNS = ["store_nbr", "item_nbr"]
SOURCE_DATASET_NAME = "Corporacion Favorita Grocery Sales Forecasting"


@dataclass(frozen=True)
class ProjectPaths:
    """Default project locations, resolved independently of the current directory."""

    root: Path

    @property
    def raw_favorita_dir(self) -> Path:
        return self.root / "data" / "raw" / "favorita"

    @property
    def processed_favorita_dir(self) -> Path:
        return self.root / "data" / "processed" / "favorita"

    @property
    def artifacts_dir(self) -> Path:
        return self.root / "ml" / "artifacts"

    @property
    def reports_dir(self) -> Path:
        return self.root / "ml" / "reports"


def project_paths() -> ProjectPaths:
    return ProjectPaths(root=Path(__file__).resolve().parents[2])
