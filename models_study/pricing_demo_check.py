"""Форма кривой сценариев на 15 демо-товарах: изменение продаж и выручки при 0.8 и 1.2."""
import sys
from pathlib import Path

import pandas as pd

# путь к models/ считаем от расположения самого скрипта, а не от текущей папки
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "models"))
import pricing

snap = pd.read_parquet("data/processed/pricing_demo.parquet")
rows = []
for _, r in snap.iterrows():
    res = {s["multiplier"]: s for s in pricing.scenarios(
        r["product_id"], r["category"], r["price"], r["lag1"], r["roll4"], int(r["age"]))}
    rows.append({
        "товар": r["demo_name"],
        "продажи при 0.8": res[0.8]["qty_change"],
        "продажи при 1.2": res[1.2]["qty_change"],
        "выручка при 0.8": res[0.8]["revenue_change"],
        "выручка при 1.2": res[1.2]["revenue_change"],
    })
print(pd.DataFrame(rows).round(3).to_string(index=False))