"""
Обучение модели недельных продаж (CatBoost) на Olist для ценообразования.
Запуск из корня проекта:  python models_study/pricing_train.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from catboost import CatBoostRegressor

PROC = Path("data/processed")
MODELS = Path("models")
REPORTS = Path("reports")
MODELS.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

SEED = 42
TEST_WEEKS = 8  # решение из журнала: тест на последних 8 неделях

# ---------- 1. Загрузка ----------
df = pd.read_parquet(PROC / "pricing_weekly.parquet")
df = df.sort_values(["product_id", "week"])

# ---------- 2. Сетка недель: пропуски внутри жизни товара = 0 продаж ----------
parts = []
for pid, g in df.groupby("product_id"):
    full = pd.date_range(g["week"].min(), g["week"].max(), freq="7D")
    g = g.set_index("week").reindex(full)
    g.index.name = "week"
    g["product_id"] = pid
    g["category"] = g["category"].ffill()
    g["price"] = g["price"].ffill()      # в нулевую неделю берём последнюю известную цену
    g["qty"] = g["qty"].fillna(0)
    parts.append(g[["product_id", "category", "price", "qty"]].reset_index())
grid = pd.concat(parts, ignore_index=True).sort_values(["product_id", "week"])
print("Строк в сетке:", len(grid), "| доля нулевых недель:", round((grid["qty"] == 0).mean(), 3))

# ---------- 3. Признаки, зависящие от прошлого (только прошлые недели) ----------
by_p = grid.groupby("product_id")["qty"]
grid["lag1"] = by_p.shift(1)  # продажи прошлой недели
grid["roll4"] = by_p.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
grid["age"] = (grid["week"] - grid.groupby("product_id")["week"].transform("min")).dt.days // 7
grid["weekofyear"] = grid["week"].dt.isocalendar().week.astype(int)
grid = grid.dropna(subset=["lag1"])  # первая неделя товара: прошлой нет

# ---------- 4. Разбиение по времени ----------
last_week = grid["week"].max()
test_start = last_week - pd.Timedelta(weeks=TEST_WEEKS - 1)
train = grid[grid["week"] < test_start].copy()
test = grid[grid["week"] >= test_start].copy()
print("Train:", len(train), "| Test:", len(test), "| тест с", test_start.date(), "по", last_week.date())

# ---------- 5. Признаки сравнения цены (статистики только по train) ----------
cat_median = train.groupby("category")["price"].median()
own_median = train.groupby("product_id")["price"].median()
overall = train["price"].median()

def add_price_feats(d):
    d["cat_median"] = d["category"].map(cat_median).fillna(overall)
    d["cat_ratio"] = d["price"] / d["cat_median"]
    d["own_median"] = d["product_id"].map(own_median).fillna(d["price"])
    d["own_ratio"] = d["price"] / d["own_median"]
    return d

train, test = add_price_feats(train), add_price_feats(test)
test.to_parquet(PROC / "pricing_test.parquet", index=False)  # для проверки реакции на цену

FEATS = ["price", "cat_median", "cat_ratio", "own_ratio",
         "lag1", "roll4", "age",  "category"]

# ---------- 6. Обучение CatBoost ----------
# Poisson: подходит для счётных величин (продажи в штуках, много нулей)
model = CatBoostRegressor(
    loss_function="Poisson", iterations=500, learning_rate=0.05,
    depth=6, random_seed=SEED, verbose=100,
    # допущение: рост цены не повышает прогноз продаж (-1 = не растёт)
    monotone_constraints={"price": -1, "cat_ratio": -1, "own_ratio": -1},
)
model.fit(train[FEATS], train["qty"], cat_features=["category"])

# ---------- 7. Метрики на тесте ----------
def mae(y, p): return float(np.mean(np.abs(y - p)))
def rmse(y, p): return float(np.sqrt(np.mean((y - p) ** 2)))

y = test["qty"].values
preds = {
    "baseline_lag1 (как на прошлой неделе)": test["lag1"].values,
    "baseline_roll4 (среднее 4 недель)": test["roll4"].values,
    "CatBoost": model.predict(test[FEATS]),
}
rows = [{"model": k, "MAE": mae(y, p), "RMSE": rmse(y, p)} for k, p in preds.items()]
metrics = pd.DataFrame(rows)
print(metrics.to_string(index=False))
metrics.to_csv(REPORTS / "metrics_pricing.csv", index=False)

# ---------- 8. Важность признаков (для отчёта) ----------
imp = pd.Series(model.get_feature_importance(), index=FEATS).sort_values(ascending=False)
print("\nВажность признаков:\n", imp.round(1).to_string())

# ---------- 9. Сохранение для сервиса ----------
joblib.dump({
    "model": model, "feats": FEATS,
    "cat_median": cat_median, "own_median": own_median, "overall_median": overall,
}, MODELS / "pricing_bundle.joblib")
print("Сохранено в models/pricing_bundle.joblib")