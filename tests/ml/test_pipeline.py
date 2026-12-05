"""Tests use a clearly labelled synthetic Favorita-shaped fixture only."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import pytest

from ml.bargainiq_ml.baseline import seven_day_moving_average
from ml.bargainiq_ml.data_loader import RawDataError, prepare_data, validate_source_files
from ml.bargainiq_ml.evaluate import chronological_holdout
from ml.bargainiq_ml.features import build_features
from ml.bargainiq_ml.predict import DemandPredictionInput, load_predictor
from ml.bargainiq_ml.train import read_prepared_data, train_and_evaluate


FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.fixture()
def raw_fixture_dir(tmp_path: Path) -> Path:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    shutil.copy(FIXTURES / "favorita_synthetic_train.csv", raw_dir / "train.csv")
    shutil.copy(FIXTURES / "favorita_synthetic_items.csv", raw_dir / "items.csv")
    return raw_dir


def test_missing_raw_files_has_actionable_error(tmp_path: Path) -> None:
    with pytest.raises(RawDataError, match="train.csv and items.csv"):
        validate_source_files(tmp_path)


def test_schema_validation_rejects_missing_columns(raw_fixture_dir: Path) -> None:
    (raw_fixture_dir / "items.csv").write_text("item_nbr,family\n100,DAIRY\n", encoding="utf-8")
    with pytest.raises(RawDataError, match="items.csv missing columns"):
        validate_source_files(raw_fixture_dir)


def test_preparation_filters_perishable_and_is_deterministic(raw_fixture_dir: Path, tmp_path: Path) -> None:
    first = prepare_data(raw_fixture_dir, tmp_path / "first", max_series=1)
    second = prepare_data(raw_fixture_dir, tmp_path / "second", max_series=1)
    left = read_prepared_data(first.data_path)
    right = read_prepared_data(second.data_path)
    assert set(left["item_nbr"]) == {100}
    assert left[["store_nbr", "item_nbr", "date"]].equals(right[["store_nbr", "item_nbr", "date"]])
    assert first.selected_series_count == 1


def test_features_never_use_target_date_or_later_sales() -> None:
    prepared = pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=35, freq="D"),
            "store_nbr": 1,
            "item_nbr": 100,
            "family": "DAIRY",
            "class": 10,
            "unit_sales": list(range(1, 36)),
            "onpromotion": False,
        }
    )
    frame = build_features(prepared)
    row = frame.loc[frame["date"] == pd.Timestamp("2020-01-29")].iloc[0]
    assert row["lag_1_sales"] == 28
    assert row["lag_7_sales"] == 22
    assert row["rolling_7_day_mean_sales"] == pytest.approx(sum(range(22, 29)) / 7)
    assert row["rolling_28_day_mean_sales"] == pytest.approx(sum(range(1, 29)) / 28)
    assert row["next_day_unit_sales"] == 29


def test_chronological_split_and_baseline(raw_fixture_dir: Path, tmp_path: Path) -> None:
    prepared = prepare_data(raw_fixture_dir, tmp_path / "processed", max_series=1)
    features = build_features(read_prepared_data(prepared.data_path))
    split = chronological_holdout(features)
    assert split.train["date"].max() < split.test["date"].min()
    prediction = seven_day_moving_average(split.test)
    assert len(prediction) == len(split.test)
    assert (prediction >= 0).all()


def test_training_artifacts_and_prediction_interface(raw_fixture_dir: Path, tmp_path: Path) -> None:
    prepared = prepare_data(raw_fixture_dir, tmp_path / "processed", max_series=1)
    artifacts = tmp_path / "artifacts"
    reports = tmp_path / "reports"
    metadata = train_and_evaluate(prepared.data_path, artifacts, reports)
    assert metadata["number_of_rows"] == 60
    for path in [
        artifacts / "demand_model.joblib",
        artifacts / "model_metadata.json",
        artifacts / "feature_schema.json",
        reports / "metrics.json",
        reports / "metrics.md",
        reports / "holdout_forecast.png",
    ]:
        assert path.is_file()
    predictor = load_predictor(artifacts / "demand_model.joblib")
    result = predictor.predict_next_day(
        DemandPredictionInput(22.0, 20.0, 21.0, 18.0, 2, 3, 0, 1, 1, 100, "DAIRY", 10)
    )
    assert result >= 0
    with pytest.raises(ValueError, match="day_of_week"):
        DemandPredictionInput(None, None, None, None, 8, 3, 0, 0, 1, 100, "DAIRY", 10).to_frame()
