"""Каталог отображаемых названий Olist. Читается один раз, затем из кэша."""
from functools import lru_cache
from pathlib import Path

import pandas as pd

CATALOG_PATH = Path("data/processed/catalog_olist.parquet")


@lru_cache(maxsize=1)
def _load() -> pd.DataFrame:
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(
            f"Нет {CATALOG_PATH}. Запустите: python -m models_study.build_display_catalog"
        )
    return pd.read_parquet(CATALOG_PATH).set_index("product_id")


def get_name(product_id: str) -> dict | None:
    """Название и категория товара или None, если его нет в каталоге."""
    df = _load()
    if product_id not in df.index:
        return None
    row = df.loc[product_id]
    return {"name": str(row["name"]), "category": str(row["category"]), "synthetic": bool(row["synthetic"])}