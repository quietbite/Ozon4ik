"""Проверка: как прогноз продаж меняется при изменении цены на ±20%."""
from pathlib import Path

import numpy as np
import pandas as pd
import joblib

b = joblib.load("models/pricing_bundle.joblib")
model, feats = b["model"], b["feats"]
test = pd.read_parquet(Path("data/processed/pricing_test.parquet"))

mults = np.round(np.arange(0.8, 1.201, 0.05), 2)  # 0.80 ... 1.20

preds = {}
for m in mults:
    d = test.copy()
    d["price"] = test["price"] * m
    # признаки, зависящие от цены, пересчитываем согласованно
    d["cat_ratio"] = d["price"] / d["cat_median"]
    d["own_ratio"] = d["price"] / d["own_median"]
    preds[m] = model.predict(d[feats])
P = pd.DataFrame(preds)  # строки = наблюдения теста, столбцы = множители цены

# 1. Средний прогноз продаж относительно текущей цены (множитель 1.0)
rel = P.mean() / P[1.0].mean()
print("Средний прогноз продаж относительно текущей цены:")
print(rel.round(3).to_string())

# 2. Какой множитель даёт максимум выручки (цена * прогноз)
rev = P.values * (test["price"].values[:, None] * mults[None, :])
best = mults[rev.argmax(axis=1)]
print("\nДоля наблюдений по выбранному множителю цены:")
print(pd.Series(best).value_counts(normalize=True).sort_index().round(3).to_string())