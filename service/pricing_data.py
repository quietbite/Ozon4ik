"""Достаёт из pricing_demo.parquet то, что нужно pricing.scenarios:
category, price, lag1, roll4, age. Загружается один раз."""
from functools import lru_cache
from pathlib import Path

import pandas as pd

DEMO_PATH = Path("data/processed/pricing_demo.parquet")
# ДОПУЩЕНИЕ: в файле по одной строке на товар с этими колонками.
REQUIRED = ["product_id", "category", "price", "lag1", "roll4", "age"]


@lru_cache(maxsize=1)
def _load() -> pd.DataFrame:
    if not DEMO_PATH.exists():
        raise FileNotFoundError(f"Нет {DEMO_PATH}. Запустите models_study.pricing_snapshot")
    df = pd.read_parquet(DEMO_PATH)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"В {DEMO_PATH.name} нет колонок: {missing}. Есть: {list(df.columns)}")
    return df.set_index("product_id")


def get_product(product_id: str) -> dict | None:
    """Параметры товара или None, если его нет среди демо-товаров."""
    df = _load()
    if product_id not in df.index:
        return None
    row = df.loc[product_id]
    if isinstance(row, pd.DataFrame):   # на случай дублей берём последнюю строку
        row = row.iloc[-1]
    return {
        "category": str(row["category"]),
        "price": float(row["price"]),
        "lag1": float(row["lag1"]),
        "roll4": float(row["roll4"]),
        "age": int(row["age"]),
    }


def list_demo_ids() -> list[str]:
    return [str(i) for i in _load().index]