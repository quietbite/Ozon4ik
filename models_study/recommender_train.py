"""
Обучение рекомендательной модели (ALS) на RetailRocket.
Запуск из папки ozon_ml:  python scripts/train_recommender.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import joblib
from implicit.als import AlternatingLeastSquares

# ---------- Пути и константы ----------
RAW = Path("data/raw/events.csv")
PROC = Path("data/processed")
MODELS = Path("models")
REPORTS = Path("reports")
for p in (PROC, MODELS, REPORTS):
    p.mkdir(parents=True, exist_ok=True)

WEIGHTS = {"view": 1, "addtocart": 3, "transaction": 5}  # веса событий (решение из журнала)
K = 10            # сколько рекомендаций и по скольким считаем метрики
SEED = 42         # фиксируем случайность, чтобы результат повторялся
MAX_EVENTS = 100  # больше этого = вероятный бот или сотрудник
MIN_EVENTS = 3    # меньше этого = модель не узнает вкусы

# ---------- 1. Загрузка и веса ----------
# читаем только нужные колонки, transactionid не нужен
ev = pd.read_csv(RAW, usecols=["timestamp", "visitorid", "event", "itemid"])
ev["weight"] = ev["event"].map(WEIGHTS).astype("float32")
print("Всего событий:", len(ev))

# ---------- 2. Удаляем подозрительных посетителей (до разбиения, по всему файлу) ----------
cnt_all = ev.groupby("visitorid").size()
ev = ev[ev["visitorid"].isin(cnt_all[cnt_all <= MAX_EVENTS].index)]
print("После удаления ботов:", len(ev), "событий,", ev["visitorid"].nunique(), "посетителей")

# ---------- 3. Разбиение по времени: 80% событий в train, 20% в test ----------
# timestamp в миллисекундах, поэтому квантиль считаем по самому числу
cut = ev["timestamp"].quantile(0.8)
train = ev[ev["timestamp"] <= cut].copy()
test = ev[ev["timestamp"] > cut].copy()

# ---------- 4. Фильтры по активности ----------
# минимум событий считаем только по train, чтобы не заглядывать в test
cnt_tr = train.groupby("visitorid").size()
train = train[train["visitorid"].isin(cnt_tr[cnt_tr >= MIN_EVENTS].index)]
# в test оставляем только тех, кого модель видела (холодный старт вне рамок)
test = test[test["visitorid"].isin(train["visitorid"].unique())]
print("Train:", len(train), "событий,", train["visitorid"].nunique(), "посетителей")
print("Test:", len(test), "событий,", test["visitorid"].nunique(), "посетителей")
print("Граница по времени: train <= cut < test (проверка утечки):",
      train["timestamp"].max() <= cut < test["timestamp"].min())

# сохраняем очищенные данные для отчёта и повторного использования
train.to_parquet(PROC / "train.parquet", index=False)
test.to_parquet(PROC / "test.parquet", index=False)

# ---------- 5. Матрица пользователь × товар ----------
# category превращает id в номера 0, 1, 2, ... ; codes это сами номера
u_cat = train["visitorid"].astype("category")
i_cat = train["itemid"].astype("category")
user_idx = {uid: i for i, uid in enumerate(u_cat.cat.categories)}  # visitorid -> строка
item_ids = np.array(i_cat.cat.categories)                          # номер столбца -> itemid
item_pos = {iid: i for i, iid in enumerate(item_ids)}              # itemid -> столбец

# csr_matrix из троек (строка, столбец, значение); повторные пары суммируются
mat = sp.csr_matrix(
    (train["weight"].values, (u_cat.cat.codes.values, i_cat.cat.codes.values)),
    shape=(len(user_idx), len(item_ids)),
)
density = mat.nnz / (mat.shape[0] * mat.shape[1])
print(f"Матрица: {mat.shape}, заполненность {density:.6%}")

# ---------- 6. Истина для метрик ----------
# что пользователь реально смотрел в test
truth_all = test.groupby("visitorid")["itemid"].apply(set)
# что он уже видел в train (такие товары не рекомендуем, поэтому не учитываем)
seen = train.groupby("visitorid")["itemid"].apply(set).to_dict()
truth = {}
for uid, items in truth_all.items():
    new_items = items - seen.get(uid, set())  # только новые для пользователя
    if new_items:
        truth[uid] = new_items
print("Пользователей для оценки:", len(truth))

# ---------- 7. Базовая модель: популярное ----------
# один и тот же список для всех, без персонализации
top_pop = (train.groupby("itemid")["weight"].sum()
                .sort_values(ascending=False).index[:200].tolist())

def popular_rec(uid):
    """Топ популярных товаров, которых пользователь ещё не видел."""
    seen_u = seen.get(uid, set())
    return [i for i in top_pop if i not in seen_u][:K]

# ---------- 8. Обучение ALS ----------
# factors: размер скрытого вектора; regularization: защита от переобучения;
# iterations: число проходов чередующейся оптимизации
als = AlternatingLeastSquares(
    factors=64,
    regularization=0.05,
    iterations=20,
    random_state=SEED,
)
als.fit(mat)  # на вход матрица пользователь × товар

def als_rec(uid):
    """Персональные рекомендации ALS для известного пользователя."""
    u = user_idx[uid]
    ids, _ = als.recommend(u, mat[u], N=K, filter_already_liked_items=True)
    return item_ids[ids].tolist()

# ---------- 9. Метрики ----------
def evaluate(rec_fn, truth, k=K):
    """Считает средние precision@k и recall@k по всем пользователям из truth."""
    precs, recs = [], []
    for uid, true_items in truth.items():
        rec = rec_fn(uid)[:k]
        hits = len(set(rec) & true_items)   # сколько угадали
        precs.append(hits / k)              # доля угаданных среди предложенных
        recs.append(hits / len(true_items)) # доля угаданных среди реальных
    return float(np.mean(precs)), float(np.mean(recs))

p_pop, r_pop = evaluate(popular_rec, truth)
p_als, r_als = evaluate(als_rec, truth)

metrics = pd.DataFrame(
    {"model": ["popular", "ALS"],
     f"precision@{K}": [p_pop, p_als],
     f"recall@{K}": [r_pop, r_als]}
)
print(metrics.to_string(index=False))
metrics.to_csv(REPORTS / "metrics_recommender.csv", index=False)

# ---------- 10. Сохранение bundle для сервиса ----------
bundle = {
    "als": als,              # обученная модель
    "mat": mat,              # нужна, чтобы фильтровать уже виденные товары
    "user_idx": user_idx,    # visitorid -> строка матрицы
    "item_ids": item_ids,    # номер -> itemid
    "item_pos": item_pos,    # itemid -> номер
    "popular": top_pop,      # запасной список для неизвестных пользователей
}
joblib.dump(bundle, MODELS / "bundle.joblib")
print("Сохранено в models/bundle.joblib")