"""Какая доля наблюдений получит рекомендацию «изменить цену» при разных порогах прироста выручки."""
import numpy as np
import pandas as pd
import joblib

b = joblib.load("models/pricing_bundle.joblib")
model, feats = b["model"], b["feats"]
test = pd.read_parquet("data/processed/pricing_test.parquet")

mults = np.round(np.arange(0.8, 1.201, 0.05), 2)
cur = int(np.where(np.isclose(mults, 1.0))[0][0])  # позиция множителя 1.0

preds = []
for m in mults:
    d = test.copy()
    d["price"] = test["price"] * m
    d["cat_ratio"] = d["price"] / d["cat_median"]
    d["own_ratio"] = d["price"] / d["own_median"]
    preds.append(model.predict(d[feats]))
P = np.column_stack(preds)

rev = P * (test["price"].values[:, None] * mults[None, :])  # прогнозная выручка
gain = rev.max(axis=1) / rev[:, cur] - 1                    # прирост лучшего варианта к текущей цене
best = mults[rev.argmax(axis=1)]

for thr in (0.0, 0.05, 0.10, 0.15):
    mask = gain >= thr
    print(f"порог {thr:.0%}: рекомендация у {mask.mean():.1%} наблюдений")
    if thr > 0 and mask.any():
        print("   выбранные множители:",
              pd.Series(best[mask]).value_counts(normalize=True).sort_index().round(2).to_dict())