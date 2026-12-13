"""
Снимок демо-товаров для страницы ценообразования.
Берём товары с 20+ неделями продаж и продажами в последние 8 недель,
считаем их состояние на последнюю неделю данных (lag1, roll4, age).
"""
import sys
from pathlib import Path

import pandas as pd

PROC = Path("data/processed")
N_DEMO = 15        # сколько товаров в демо
MIN_WEEKS = 20     # решение из журнала
RECENT_WEEKS = 8   # товар должен продаваться в последние 8 недель
MAX_PER_CAT = 2    # не больше двух товаров из одной категории

df = pd.read_parquet(PROC / "pricing_weekly.parquet").sort_values(["product_id", "week"])
last_week = df["week"].max()
recent_start = last_week - pd.Timedelta(weeks=RECENT_WEEKS - 1)

# ---------- 1. Кандидаты ----------
stats = df.groupby("product_id").agg(
    n_weeks=("week", "size"), last_sale=("week", "max"), category=("category", "first")
)
cand = stats[(stats["n_weeks"] >= MIN_WEEKS) & (stats["last_sale"] >= recent_start)]
cand = cand.sort_values("n_weeks", ascending=False)
print("Кандидатов:", len(cand))

# ---------- 2. Отбор с ограничением на категорию ----------
chosen, per_cat = [], {}
for pid, r in cand.iterrows():
    if per_cat.get(r["category"], 0) >= MAX_PER_CAT:
        continue
    chosen.append(pid)
    per_cat[r["category"]] = per_cat.get(r["category"], 0) + 1
    if len(chosen) == N_DEMO:
        break

# ---------- 3. Состояние каждого товара на последнюю неделю ----------
rows = []
for n, pid in enumerate(chosen, 1):
    g = df[df["product_id"] == pid].set_index("week")
    full = pd.date_range(g.index.min(), last_week, freq="7D")
    g = g.reindex(full)
    g["price"] = g["price"].ffill()          # цена в нулевые недели = последняя известная
    g["qty"] = g["qty"].fillna(0)
    rows.append({
        "product_id": pid,
        "demo_name": f"Товар {n:02d}",       # синтетическое название
        "category": stats.loc[pid, "category"],
        "price": float(g["price"].iloc[-1]),
        "lag1": float(g["qty"].iloc[-1]),            # продажи последней недели
        "roll4": float(g["qty"].iloc[-4:].mean()),   # среднее за 4 последние недели
        "age": len(g),                               # возраст на неделю прогноза
        "as_of": last_week,
    })

snap = pd.DataFrame(rows)
snap.to_parquet(PROC / "pricing_demo.parquet", index=False)
print(f"\nСохранено {len(snap)} товаров в data/processed/pricing_demo.parquet")
print(snap.drop(columns=["product_id"]).to_string(index=False))

# ---------- 4. Быстрая проверка связки со слоем pricing.py ----------
# путь к models/ считаем от расположения самого скрипта, а не от текущей папки
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "models"))
import pricing

r = snap.iloc[0]
print("\nСценарии для", r["demo_name"], f"(цена {r['price']})")
for s in pricing.scenarios(r["product_id"], r["category"], r["price"],
                           r["lag1"], r["roll4"], int(r["age"])):
    print(s)