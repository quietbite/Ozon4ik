"""
Обучение модуля поиска: BM25 отбирает кандидатов, LightGBM (LambdaRank) переупорядочивает.
Запуск из папки ozon_ml:  python -m models_study.search_train
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from lightgbm import LGBMRanker
from sklearn.metrics import ndcg_score

RAW = Path("data/raw")
BUNDLE_PATH = Path("models/search_bundle.joblib")
TOP_N = 100        # сколько кандидатов отбирает BM25 на один запрос
TEST_SHARE = 0.2   # доля категорий, отложенных для теста
MIN_PRODUCTS = 5   # категории меньше 5 товаров пропускаем
K = 10             # глубина NDCG
SEED = 42

# Признаки товара. Продажи сюда специально не входят: из них строится метка
PRODUCT_FEATURES = ["price_median", "price_vs_cat", "photos", "weight_g",
                    "desc_len", "name_len", "volume_cm3"]
FEATURES = ["bm25"] + PRODUCT_FEATURES


def load_products():
    """Таблица товаров с признаками, продажами и меткой релевантности (после общих фильтров Olist)."""
    from models_study.olist_common import load_clean_items

    items = load_clean_items()
    prod = pd.read_csv(RAW / "olist_products_dataset.csv")
    tr = pd.read_csv(RAW / "product_category_name_translation.csv")

    prod = prod.merge(tr, on="product_category_name", how="inner")
    prod = prod.rename(columns={"product_category_name_english": "category"})

    # Продажи и медианная цена по товару в отфильтрованном периоде
    agg = (items.groupby("product_id")["price"]
                .agg(sales="size", price_median="median")
                .reset_index())
    df = prod.merge(agg, on="product_id", how="inner")

    # Оставляем категории с достаточным числом товаров
    df = df[df.groupby("category")["product_id"].transform("size") >= MIN_PRODUCTS]
    df = df.reset_index(drop=True)

    df = df.rename(columns={
        "product_photos_qty": "photos",
        "product_weight_g": "weight_g",
        "product_description_lenght": "desc_len",
        "product_name_lenght": "name_len",
    })
    df["category_text"] = df["category"].str.replace("_", " ")
    df["volume_cm3"] = df["product_length_cm"] * df["product_height_cm"] * df["product_width_cm"]
    df["price_vs_cat"] = df["price_median"] / df.groupby("category")["price_median"].transform("median")
    df["label_level"] = np.ceil(df.groupby("category")["sales"].rank(pct=True) * 3).astype(int)

    df[PRODUCT_FEATURES] = df[PRODUCT_FEATURES].fillna(-1)
    return df


def build_rows(query_cats, df, bm25, cat_text):
    """Для каждой категории-запроса берёт топ-TOP_N кандидатов от BM25 и ставит метку."""
    parts = []
    for cat in query_cats:
        scores = bm25.get_scores(cat_text[cat].split())
        top = np.argsort(-scores)[:TOP_N]
        cand = df.iloc[top].copy()
        cand["bm25"] = scores[top]
        cand["query"] = cat
        # Метка ненулевая только для товаров из категории запроса
        cand["label"] = np.where(cand["category"] == cat, cand["label_level"], 0)
        parts.append(cand)
    # Строки идут подряд по запросам, это нужно LightGBM для групп
    return pd.concat(parts, ignore_index=True)


def ndcg_per_query(rows, score_col, k=K):
    """Средний NDCG@k по запросам, где есть хотя бы один релевантный товар."""
    scores = []
    for _, g in rows.groupby("query", sort=False):
        if g["label"].sum() == 0:
            continue
        scores.append(ndcg_score([g["label"].values], [g[score_col].values], k=k))
    return float(np.mean(scores)), len(scores)


def main():
    df = load_products()
    print(f"Товаров: {len(df)}, категорий: {df['category'].nunique()}")

    # Делим категории на обучение и тест (не товары, а именно категории)
    cats = sorted(df["category"].unique())
    rng = np.random.default_rng(SEED)
    rng.shuffle(cats)
    n_test = max(1, round(len(cats) * TEST_SHARE))
    test_cats, train_cats = cats[:n_test], cats[n_test:]
    print(f"Категорий в обучении: {len(train_cats)}, в тесте: {len(test_cats)}")

    cat_text = dict(zip(df["category"], df["category_text"]))
    bm25 = BM25Okapi([t.split() for t in df["category_text"]])

    train_rows = build_rows(train_cats, df, bm25, cat_text)
    test_rows = build_rows(test_cats, df, bm25, cat_text)
    print(f"Строк для обучения: {len(train_rows)}, для теста: {len(test_rows)}")

    # Обучение LambdaRank
    group_sizes = train_rows.groupby("query", sort=False).size().tolist()
    ranker = LGBMRanker(
        objective="lambdarank", n_estimators=300, learning_rate=0.05,
        num_leaves=31, random_state=SEED, verbose=-1,
    )
    ranker.fit(train_rows[FEATURES], train_rows["label"], group=group_sizes)

    # Оценка на отложенных категориях
    test_rows["pred"] = ranker.predict(test_rows[FEATURES])
    ndcg_bm25, n_q = ndcg_per_query(test_rows, "bm25")
    ndcg_rank, _ = ndcg_per_query(test_rows, "pred")
    print(f"Запросов в оценке: {n_q}")
    print(f"BM25 без переупорядочивания: NDCG@{K} = {ndcg_bm25:.4f}")
    print(f"BM25 + LambdaRank:           NDCG@{K} = {ndcg_rank:.4f}")

    # Сохраняем для сервиса: модель, BM25 и таблицу товаров с признаками
    BUNDLE_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(
        {"ranker": ranker, "bm25": bm25, "products": df, "features": FEATURES, "top_n": TOP_N},
        BUNDLE_PATH,
    )
    print(f"Сохранено: {BUNDLE_PATH}")


if __name__ == "__main__":
    main()