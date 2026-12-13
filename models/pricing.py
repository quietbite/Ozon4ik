"""
Слой между обученной моделью цен и сервисом.
Ничего не обучает: загружает pricing_bundle.joblib и считает сценарии «что будет при цене X».
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

# pricing_bundle.joblib лежит рядом с этим файлом, в папке models/
BUNDLE_PATH = Path(__file__).resolve().parent / "pricing_bundle.joblib"
MULTS = [round(float(m), 2) for m in np.arange(0.80, 1.201, 0.05)]  # 0.80 ... 1.20

_bundle = None  # кэш: файл читаем один раз, как в recommender.py


def load_bundle(path=BUNDLE_PATH):
    """Загружает pricing_bundle.joblib один раз и возвращает из кэша при повторных вызовах."""
    global _bundle
    if _bundle is None:
        if not path.exists():
            raise FileNotFoundError(
                f"Не найден {path}. Сначала запустите models_study/pricing_train.py"
            )
        _bundle = joblib.load(path)
    return _bundle


def scenarios(product_id, category, price, lag1, roll4, age, mults=MULTS):
    """
    Прогноз продаж и выручки на следующую неделю при разных ценах.
    price: текущая цена; lag1: продажи прошлой недели; roll4: среднее за 4 прошлые недели;
    age: число недель с первой продажи товара.
    Возвращает список словарей, по одному на множитель цены.
    """
    b = load_bundle()
    overall = b["overall_median"]
    cat_med = b["cat_median"].get(category, overall)   # неизвестная категория -> общая медиана
    own_med = b["own_median"].get(product_id, price)   # неизвестный товар -> его текущая цена

    rows = []
    for m in mults:
        p = price * m
        rows.append({
            "price": p, "cat_median": cat_med, "cat_ratio": p / cat_med,
            "own_ratio": p / own_med, "lag1": lag1, "roll4": roll4,
            "age": age, "category": category,
        })
    X = pd.DataFrame(rows)[b["feats"]]   # порядок колонок берём из bundle
    qty = b["model"].predict(X)
    revenue = qty * X["price"].values

    base = mults.index(1.0)              # позиция текущей цены
    return [
        {
            "multiplier": m,
            "price": round(float(X["price"].iloc[i]), 2),
            "forecast_qty": round(float(qty[i]), 3),
            "forecast_revenue": round(float(revenue[i]), 2),
            "qty_change": round(float(qty[i] / qty[base] - 1), 4),
            "revenue_change": round(float(revenue[i] / revenue[base] - 1), 4),
        }
        for i, m in enumerate(mults)
    ]


if __name__ == "__main__":
    # ручная проверка: python models/pricing.py
    for r in scenarios("demo", "furniture_decor", 100.0, 2, 1.5, 20):
        print(r)