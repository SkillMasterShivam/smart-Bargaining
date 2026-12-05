# BargainIQ ML Module

This local pipeline forecasts next-day perishable-product demand from historical Favorita sales. It has no connection to pricing, negotiation, batch expiry, or the production UI.

Install dependencies from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r ml/requirements.txt
```

Prepare the manually supplied Kaggle files:

```powershell
.\backend\.venv\Scripts\python.exe -m ml.bargainiq_ml.data_loader prepare --raw-dir data/raw/favorita --output-dir data/processed/favorita --max-series 30 --start-date 2017-01-01 --end-date 2017-08-15
```

Train and evaluate (use `prepared_sales.csv` when no Parquet engine is installed):

```powershell
.\backend\.venv\Scripts\python.exe -m ml.bargainiq_ml.train --prepared-data data/processed/favorita/prepared_sales.csv
```

Outputs: `ml/artifacts/demand_model.joblib`, metadata and feature schema, plus metrics and a holdout chart in `ml/reports/`. Generated data and outputs are ignored by Git; synthetic fixtures in `tests/fixtures/` are tracked only for tests.
