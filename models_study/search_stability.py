"""
Проверка устойчивости поиска: несколько разбиений категорий на train и test.
Модель не сохраняется.
Запуск из папки ozon_ml:  python -m models_study.search_stability
"""
import numpy as np
from lightgbm import LGBMRanker
from rank_bm25 import BM25Okapi
import sys
from pathlib import Path

# Добавляем корень проекта в путь поиска модулей, чтобы работал импорт models_study
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models_study.search_train import (
    load_products, build_rows, ndcg_per_query,
    TEST_SHARE, FEATURES, K,
)

# seed 42 должен повторить результат search_train: BM25 0.6552, LambdaRank 0.6613
SEEDS = [42, 1, 2, 3, 4, 5, 6, 7]


def run_once(df, bm25, cat_text, seed):
    """Одно разбиение категорий: обучаем LambdaRank и считаем NDCG на тесте."""
    cats = sorted(df["category"].unique())
    rng = np.random.default_rng(seed)
    rng.shuffle(cats)
    n_test = max(1, round(len(cats) * TEST_SHARE))
    test_cats, train_cats = cats[:n_test], cats[n_test:]

    train_rows = build_rows(train_cats, df, bm25, cat_text)
    test_rows = build_rows(test_cats, df, bm25, cat_text)

    group_sizes = train_rows.groupby("query", sort=False).size().tolist()
    ranker = LGBMRanker(
        objective="lambdarank", n_estimators=300, learning_rate=0.05,
        num_leaves=31, random_state=seed, verbose=-1,
    )
    ranker.fit(train_rows[FEATURES], train_rows["label"], group=group_sizes)
    test_rows["pred"] = ranker.predict(test_rows[FEATURES])

    ndcg_bm25, n_q = ndcg_per_query(test_rows, "bm25")
    ndcg_rank, _ = ndcg_per_query(test_rows, "pred")
    return ndcg_bm25, ndcg_rank, n_q


def main():
    df = load_products()
    cat_text = dict(zip(df["category"], df["category_text"]))
    # BM25 строится один раз: он не зависит от разбиения
    bm25 = BM25Okapi([t.split() for t in df["category_text"]])

    print(f"{'seed':>5} | {'BM25':>8} | {'LambdaRank':>10} | {'разница':>8}")
    print("-" * 42)
    diffs, bm25_scores, rank_scores = [], [], []
    for seed in SEEDS:
        b, r, n_q = run_once(df, bm25, cat_text, seed)
        diffs.append(r - b)
        bm25_scores.append(b)
        rank_scores.append(r)
        print(f"{seed:>5} | {b:>8.4f} | {r:>10.4f} | {r - b:>+8.4f}  (запросов: {n_q})")

    diffs = np.array(diffs)
    print("-" * 42)
    print(f"Среднее BM25:       {np.mean(bm25_scores):.4f} ± {np.std(bm25_scores, ddof=1):.4f}")
    print(f"Среднее LambdaRank: {np.mean(rank_scores):.4f} ± {np.std(rank_scores, ddof=1):.4f}")
    print(f"Средняя разница:    {diffs.mean():+.4f}, std {diffs.std(ddof=1):.4f}")
    print(f"LambdaRank лучше в {int((diffs > 0).sum())} из {len(diffs)} разбиений")


if __name__ == "__main__":
    main()