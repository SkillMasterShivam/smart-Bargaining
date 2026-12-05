# Demand Forecasting Model

## Problem definition

BargainIQ forecasts expected next-day units sold for a perishable product/store series. A feature row is indexed by the forecast (target) date: it combines known calendar and planned promotion values for that date with earlier sales history. It is a demand forecast only—not food-safety advice, an expiry prediction, a remaining-shelf-life estimate, or causal price-elasticity analysis.

## Real data source and placement

Download the Corporación Favorita Grocery Sales Forecasting competition files manually from [Kaggle](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data), then place `train.csv` and `items.csv` in `data/raw/favorita/`. The pipeline does not download data, scrape websites, or need Kaggle credentials.

It uses `train.csv` fields `date`, `store_nbr`, `item_nbr`, `unit_sales`, and `onpromotion`, plus `items.csv` fields `item_nbr`, `family`, `class`, and `perishable`. Only `perishable == 1` is used. The dataset does not contain batch expiry dates, inventory levels, costs, disposal costs, negotiated offers, or price-elasticity observations. BargainIQ's synthetic inventory demo is deliberately separate from this data.

## Preparation and features

Preparation streams the local sales file, retains a deterministic small subset of perishable store-item series, joins family/class metadata, reports exclusions and missing-value handling, and writes Parquet when an engine is installed (otherwise CSV). It never changes the raw files.

Features are `lag_1_sales`, `lag_7_sales`, prior-only 7/28-day rolling means, day of week, month, weekend flag, promotion flag, store, item, family, and class. For each target date, every sales-derived feature is shifted by one observation before the rolling window is calculated. Therefore no target-date or later sales enter a feature. The 28-day mean stays missing until 28 earlier observations exist and is imputed inside the fitted model pipeline.

## Evaluation

The final 28 distinct dates are held out chronologically. A seven-day historical moving average (falling back to last sale then zero) and a `HistGradientBoostingRegressor` pipeline use exactly the same holdout rows. Reports contain MAE, RMSE, and WAPE; lower values are better. The model is not described as superior unless these measured holdout values support it.

## Limitations and responsible use

This is a small, reproducible local baseline, not a production forecasting service. It can be affected by missing sales days, promotion information quality, changing assortment, and the restricted series subset. It must not be used to claim waste reduction, revenue gains, food safety, or pricing causality without separately observed evidence.
