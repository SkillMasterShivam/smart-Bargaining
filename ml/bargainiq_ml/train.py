"""Train and evaluate the reproducible BargainIQ demand model."""

from __future__ import annotations

import argparse
import json
import platform
from datetime import UTC, datetime
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .baseline import seven_day_moving_average
from .config import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES, SOURCE_DATASET_NAME, TARGET_COLUMN
from .evaluate import chronological_holdout, regression_metrics, representative_series
from .features import build_features


def read_prepared_data(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Prepared dataset not found: {path}")
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path, parse_dates=["date"])
    raise ValueError("Prepared dataset must be .parquet or .csv")


def create_model() -> Pipeline:
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median"))]), NUMERIC_FEATURES),
            (
                "categorical",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )
    return Pipeline(
        steps=[
            ("preprocess", preprocessing),
            ("model", HistGradientBoostingRegressor(max_iter=150, learning_rate=0.08, random_state=42)),
        ]
    )


def _write_chart(test: pd.DataFrame, baseline: object, prediction: object, output_path: Path) -> None:
    store_nbr, item_nbr = representative_series(test)
    chart = test.loc[(test["store_nbr"] == store_nbr) & (test["item_nbr"] == item_nbr)].copy()
    chart["baseline"] = baseline
    chart["ml_prediction"] = prediction
    chart = chart.sort_values("date")
    plt.figure(figsize=(10, 4.5))
    plt.plot(chart["date"], chart[TARGET_COLUMN], label="Actual", marker="o")
    plt.plot(chart["date"], chart["baseline"], label="7-day baseline", marker="o")
    plt.plot(chart["date"], chart["ml_prediction"], label="ML prediction", marker="o")
    plt.title(f"Holdout forecast: store {store_nbr}, item {item_nbr}")
    plt.xlabel("Forecast date")
    plt.ylabel("Units sold")
    plt.legend()
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(output_path, dpi=140)
    plt.close()


def train_and_evaluate(prepared_path: Path, artifacts_dir: Path, reports_dir: Path) -> dict[str, object]:
    """Train only after feature construction and chronological validation succeed."""
    features = build_features(read_prepared_data(prepared_path))
    split = chronological_holdout(features)
    model = create_model()
    model.fit(split.train[FEATURE_COLUMNS], split.train[TARGET_COLUMN])
    baseline_prediction = seven_day_moving_average(split.test)
    ml_prediction = model.predict(split.test[FEATURE_COLUMNS])
    metrics = {
        "baseline": regression_metrics(split.test[TARGET_COLUMN].to_numpy(), baseline_prediction),
        "ml_model": regression_metrics(split.test[TARGET_COLUMN].to_numpy(), ml_prediction),
    }

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_dir / "demand_model.joblib"
    joblib.dump(model, model_path)
    metadata = {
        "model_version": "demand-hgbr-v1",
        "training_timestamp": datetime.now(UTC).isoformat(),
        "source_dataset": SOURCE_DATASET_NAME,
        "prepared_dataset": str(prepared_path),
        "selected_date_range": {"start": str(features["date"].min().date()), "end": str(features["date"].max().date())},
        "number_of_rows": int(len(features)),
        "number_of_series": int(features[["store_nbr", "item_nbr"]].drop_duplicates().shape[0]),
        "feature_list": FEATURE_COLUMNS,
        "target_name": TARGET_COLUMN,
        "train_date_range": {"start": str(split.train["date"].min().date()), "end": str(split.train["date"].max().date())},
        "test_date_range": {"start": str(split.test["date"].min().date()), "end": str(split.test["date"].max().date())},
        "metrics": metrics,
        "package_versions": {"python": platform.python_version(), "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "responsible_use": "This model forecasts next-day demand only. It does not assess food safety, remaining shelf life, or causal price elasticity.",
    }
    (artifacts_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (artifacts_dir / "feature_schema.json").write_text(json.dumps({"features": FEATURE_COLUMNS, "target": TARGET_COLUMN}, indent=2), encoding="utf-8")
    (reports_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    markdown = "# Demand Forecast Holdout Metrics\n\n"
    markdown += "Chronological final-28-day holdout; lower MAE/RMSE/WAPE is better.\n\n"
    markdown += "| Model | MAE | RMSE | WAPE |\n| --- | ---: | ---: | ---: |\n"
    for model_name, values in metrics.items():
        markdown += (
            f"| {model_name} | {values['mae']:.4f} | {values['rmse']:.4f} | "
            f"{values['wape']:.4f} |\n"
        )
    (reports_dir / "metrics.md").write_text(markdown, encoding="utf-8")
    _write_chart(split.test, baseline_prediction, ml_prediction, reports_dir / "holdout_forecast.png")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Train BargainIQ's local demand model.")
    parser.add_argument("--prepared-data", type=Path, required=True)
    parser.add_argument("--artifacts-dir", type=Path, default=Path("ml/artifacts"))
    parser.add_argument("--reports-dir", type=Path, default=Path("ml/reports"))
    args = parser.parse_args()
    print(json.dumps(train_and_evaluate(args.prepared_data, args.artifacts_dir, args.reports_dir), indent=2))


if __name__ == "__main__":
    main()
