"""
Общая очистка данных Olist для поиска и ценообразования.
Фильтры из блокнота 02: без canceled и unavailable, период 2017-01-01 … 2018-08-31.
"""
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
EXCLUDE_STATUS = ["canceled", "unavailable"]
START = pd.Timestamp("2017-01-01")
END = pd.Timestamp("2018-08-31 23:59:59")


def load_clean_items():
    """Позиции заказов после фильтров. Возвращает таблицу order_id, product_id, price, order_purchase_timestamp."""
    orders = pd.read_csv(
        RAW / "olist_orders_dataset.csv",
        usecols=["order_id", "order_status", "order_purchase_timestamp"],
        parse_dates=["order_purchase_timestamp"],
    )
    orders = orders[~orders["order_status"].isin(EXCLUDE_STATUS)]
    orders = orders[orders["order_purchase_timestamp"].between(START, END)]
    print(f"Заказов после фильтров: {len(orders)}")  # в журнале: 97 910

    items = pd.read_csv(
        RAW / "olist_order_items_dataset.csv",
        usecols=["order_id", "product_id", "price"],
    )
    # inner join оставляет только позиции отфильтрованных заказов
    items = items.merge(orders, on="order_id", how="inner")
    print(f"Позиций после фильтров: {len(items)}")
    return items