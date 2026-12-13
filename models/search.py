"""
Сервис поиска: BM25 по названию категории.
Ничего не обучает: загружает search_bundle.joblib один раз и отвечает на запросы.
Запуск проверки из папки Ozon4ik:  python -m models.search
"""
from pathlib import Path

import joblib
import numpy as np

# bundle лежит рядом с этим файлом, в папке models/
BUNDLE_PATH = Path(__file__).resolve().parent / "search_bundle.joblib"

_bundle = None  # кэш: файл читаем один раз


def load_search_bundle(path=BUNDLE_PATH):
    """Загружает bundle один раз и возвращает его из кэша."""
    global _bundle
    if _bundle is None:
        if not path.exists():
            raise FileNotFoundError(
                f"Не найден {path}. Сначала запустите models_study/search_train.py"
            )
        _bundle = joblib.load(path)
    return _bundle


def search(query, n=10):
    """
    Топ-n товаров по BM25 (оценка по словам названия категории).
    Пустой список, если запрос пуст или слова запроса не встречаются в названиях категорий.
    Внутри одной категории все товары получают одинаковую оценку, порядок у них
    определяется порядком строк в таблице products (см. ограничения в context.md).
    """
    b = load_search_bundle()
    tokens = query.lower().split()
    if not tokens:
        return []

    scores = b["bm25"].get_scores(tokens)
    # stable: у равных оценок порядок детерминирован
    top = np.argsort(-scores, kind="stable")[:n]
    top = top[scores[top] > 0]          # ноль = слова запроса не встречаются
    if len(top) == 0:
        return []

    return [
        {
            "product_id": str(r["product_id"]),
            "category": r["category"],
            "price_median": float(r["price_median"]),
            "score": float(scores[i]),  # оценка BM25
        }
        for i in top
        for r in [b["products"].iloc[i]]
    ]


if __name__ == "__main__":
    # Ручная проверка: python -m models.search
    for q in ["health beauty", "bed bath table", "несуществующее слово"]:
        res = search(q, n=3)
        print(f"Запрос: {q!r}, найдено: {len(res)}")
        for r in res:
            print("  ", r)