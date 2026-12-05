"""Local, reproducible preparation of the Favorita grocery sales dataset."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from .config import RAW_ITEM_COLUMNS, RAW_TRAIN_COLUMNS, SERIES_COLUMNS

KAGGLE_DATASET_URL = "https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data"


class RawDataError(ValueError):
    """Raised when local source files cannot be safely prepared."""


@dataclass(frozen=True)
class PreparationResult:
    data_path: Path
    report_path: Path
    row_count: int
    selected_series_count: int


def _missing_columns(columns: Iterable[str], required: set[str]) -> list[str]:
    return sorted(required.difference(columns))


def validate_source_files(raw_dir: Path) -> tuple[Path, Path]:
    """Return source paths after verifying expected files and header schemas."""
    train_path = raw_dir / "train.csv"
    items_path = raw_dir / "items.csv"
    missing_files = [str(path) for path in (train_path, items_path) if not path.is_file()]
    if missing_files:
        raise RawDataError(
            "Favorita source data is missing. Place train.csv and items.csv in "
            f"{raw_dir}. Expected paths: {', '.join(missing_files)}. Download manually from "
            f"{KAGGLE_DATASET_URL}; the pipeline never downloads Kaggle data."
        )

    train_columns = pd.read_csv(train_path, nrows=0).columns
    item_columns = pd.read_csv(items_path, nrows=0).columns
    missing_train = _missing_columns(train_columns, RAW_TRAIN_COLUMNS)
    missing_items = _missing_columns(item_columns, RAW_ITEM_COLUMNS)
    if missing_train or missing_items:
        details: list[str] = []
        if missing_train:
            details.append(f"train.csv missing columns: {', '.join(missing_train)}")
        if missing_items:
            details.append(f"items.csv missing columns: {', '.join(missing_items)}")
        raise RawDataError("Invalid Favorita schema: " + "; ".join(details))
    return train_path, items_path


def _write_prepared_data(frame: pd.DataFrame, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = output_dir / "prepared_sales.parquet"
    try:
        frame.to_parquet(parquet_path, index=False)
        return parquet_path
    except (ImportError, ModuleNotFoundError, ValueError):
        csv_path = output_dir / "prepared_sales.csv"
        frame.to_csv(csv_path, index=False)
        return csv_path


def prepare_data(
    raw_dir: Path,
    output_dir: Path,
    max_series: int = 30,
    start_date: str | None = None,
    end_date: str | None = None,
    chunk_rows: int = 250_000,
) -> PreparationResult:
    """Prepare a deterministic, small series subset without loading the raw file at once.

    The chosen series are the first distinct perishable ``(store_nbr, item_nbr)``
    pairs encountered in the source's stable chronological row order. This is
    deterministic for a fixed raw export and bounds retained memory while streaming.
    """
    if max_series < 1:
        raise ValueError("max_series must be at least 1")
    train_path, items_path = validate_source_files(raw_dir)
    items = pd.read_csv(items_path, usecols=list(RAW_ITEM_COLUMNS))
    items["perishable"] = pd.to_numeric(items["perishable"], errors="coerce").fillna(0)
    perishable_items = items.loc[items["perishable"] == 1].copy()
    perishable_ids = set(perishable_items["item_nbr"].astype("int64"))
    item_details = perishable_items[["item_nbr", "family", "class"]].drop_duplicates("item_nbr")

    selected: list[tuple[int, int]] = []
    selected_set: set[tuple[int, int]] = set()
    collected: list[pd.DataFrame] = []
    missing_unit_sales = 0
    missing_promotion = 0
    invalid_required_rows = 0

    usecols = ["date", "store_nbr", "item_nbr", "unit_sales", "onpromotion"]
    for chunk in pd.read_csv(train_path, usecols=usecols, chunksize=chunk_rows):
        chunk["date"] = pd.to_datetime(chunk["date"], errors="coerce")
        for column in ("store_nbr", "item_nbr", "unit_sales"):
            chunk[column] = pd.to_numeric(chunk[column], errors="coerce")
        missing_unit_sales += int(chunk["unit_sales"].isna().sum())
        valid = chunk.dropna(subset=["date", "store_nbr", "item_nbr", "unit_sales"]).copy()
        invalid_required_rows += len(chunk) - len(valid)
        valid["store_nbr"] = valid["store_nbr"].astype("int64")
        valid["item_nbr"] = valid["item_nbr"].astype("int64")
        valid = valid.loc[valid["item_nbr"].isin(perishable_ids)]
        if start_date is not None:
            valid = valid.loc[valid["date"] >= pd.Timestamp(start_date)]
        if end_date is not None:
            valid = valid.loc[valid["date"] <= pd.Timestamp(end_date)]
        promotion_missing = valid["onpromotion"].isna()
        valid["onpromotion"] = valid["onpromotion"].fillna(False).astype(bool)

        for store_nbr, item_nbr in valid[SERIES_COLUMNS].itertuples(index=False, name=None):
            pair = (int(store_nbr), int(item_nbr))
            if len(selected) < max_series and pair not in selected_set:
                selected.append(pair)
                selected_set.add(pair)
        if selected_set:
            matching_index = pd.MultiIndex.from_frame(valid[SERIES_COLUMNS]).isin(selected_set)
            retained = valid.loc[matching_index]
            if not retained.empty:
                missing_promotion += int(promotion_missing.loc[matching_index].sum())
                collected.append(retained)

    if not collected:
        raise RawDataError("No perishable sales rows matched the requested date range.")

    prepared = pd.concat(collected, ignore_index=True)
    prepared = prepared.merge(item_details, on="item_nbr", how="left", validate="many_to_one")
    prepared["family"] = prepared["family"].fillna("UNKNOWN").astype("string")
    prepared["class"] = prepared["class"].fillna(-1).astype("int64")
    prepared = (
        prepared.groupby(["date", "store_nbr", "item_nbr", "family", "class"], as_index=False)
        .agg(unit_sales=("unit_sales", "sum"), onpromotion=("onpromotion", "max"))
        .sort_values(["store_nbr", "item_nbr", "date"])
        .reset_index(drop=True)
    )
    data_path = _write_prepared_data(prepared, output_dir)
    report = {
        "source": "Corporacion Favorita Grocery Sales Forecasting",
        "selection_method": "first distinct perishable store-item series in stable source row order",
        "row_count": int(len(prepared)),
        "date_range": {"start": str(prepared["date"].min().date()), "end": str(prepared["date"].max().date())},
        "selected_series_count": int(prepared[SERIES_COLUMNS].drop_duplicates().shape[0]),
        "requested_max_series": max_series,
        "missing_values_handled": {
            "unit_sales_missing_rows_excluded": missing_unit_sales,
            "required_field_rows_excluded": invalid_required_rows,
            "onpromotion_missing_values_filled_false": missing_promotion,
            "missing_item_metadata_filled": int((prepared["family"] == "UNKNOWN").sum()),
        },
        "exclusions": "non-perishable items, rows outside requested dates, and rows missing date/store/item/unit_sales",
        "output_format": data_path.suffix.lstrip("."),
    }
    report_path = output_dir / "data_quality_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return PreparationResult(data_path, report_path, len(prepared), report["selected_series_count"])


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare local Favorita sales data for BargainIQ.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    prepare = subcommands.add_parser("prepare")
    prepare.add_argument("--raw-dir", type=Path, required=True)
    prepare.add_argument("--output-dir", type=Path, required=True)
    prepare.add_argument("--max-series", type=int, default=30)
    prepare.add_argument("--start-date")
    prepare.add_argument("--end-date")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    result = prepare_data(
        raw_dir=args.raw_dir,
        output_dir=args.output_dir,
        max_series=args.max_series,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    print(json.dumps(asdict(result), default=str, indent=2))


if __name__ == "__main__":
    main()
