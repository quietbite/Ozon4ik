"""Проверка слоя цен (models/pricing.py). Запуск из корня: python models/check_pricing.py"""
import sys
from pathlib import Path

import pandas as pd

import pricing  # models/ попадает в sys.path автоматически, так как скрипт лежит здесь

failures = []  # сюда складываем проваленные проверки


def check(name, ok, details=""):
    print(f"[{'OK  ' if ok else 'FAIL'}] {name} {details}")
    if not ok:
        failures.append(name)


# реальная строка из теста (файл создаёт pricing_train.py)
test = pd.read_parquet(Path(__file__).resolve().parent.parent / "data/processed/pricing_test.parquet")
r = test.iloc[0]
args = dict(product_id=r["product_id"], category=r["category"], price=float(r["price"]),
            lag1=float(r["lag1"]), roll4=float(r["roll4"]), age=int(r["age"]))

res = pricing.scenarios(**args)
check("длина списка", len(res) == len(pricing.MULTS), f"({len(res)})")
check("цены положительные, прогноз неотрицательный",
      all(x["price"] > 0 and x["forecast_qty"] >= 0 for x in res))
base = [x for x in res if x["multiplier"] == 1.0][0]
check("при множителе 1.0 изменения равны 0",
      base["qty_change"] == 0 and base["revenue_change"] == 0)
qtys = [x["forecast_qty"] for x in res]
check("прогноз продаж не растёт с ростом цены (монотонность)",
      all(a >= b - 1e-9 for a, b in zip(qtys, qtys[1:])))

res2 = pricing.scenarios("нет_такого", "нет_такой_категории", 100.0, 1, 1.0, 5)
check("неизвестный товар и категория не роняют код", len(res2) == len(pricing.MULTS))
check("воспроизводимость", pricing.scenarios(**args) == res)

print()
if failures:
    print("Провалено:", failures)
    sys.exit(1)
print("Все проверки пройдены.")