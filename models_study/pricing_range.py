"""Доля рекомендаций и выбранные множители при разных диапазонах цены."""
import numpy as np
import pandas as pd
import joblib

b = joblib.load("models/pricing_bundle.joblib")
model, feats = b["model"], b["feats"]
test = pd.read_parquet("data/processed/pricing_test.parquet")

for lim in (0.20, 0.10, 0.05):
    mults = np.round(np.arange(1 - lim, 1 + lim + 0.001, 0.05), 2)
    cur = int(np.where(np.isclose(mults, 1.0))[0][0])
    preds = []
    for m in mults:
        d = test.copy()
        d["price"] = test["price"] * m
        d["cat_ratio"] = d["price"] / d["cat_median"]
        d["own_ratio"] = d["price"] / d["own_median"]
        preds.append(model.predict(d[feats]))
    P = np.column_stack(preds)
    rev = P * (test["price"].values[:, None] * mults[None, :])
    gain = rev.max(axis=1) / rev[:, cur] - 1
    best = mults[rev.argmax(axis=1)]
    print(f"\nдиапазон ±{lim:.0%}")
    for thr in (0.05, 0.10):
        mask = gain >= thr
        print(f"  порог {thr:.0%}: рекомендация у {mask.mean():.1%}")
        if mask.any():
            print("     множители:",
                  pd.Series(best[mask]).value_counts(normalize=True).sort_index().round(2).to_dict())