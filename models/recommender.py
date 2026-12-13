"""
Слой между обученной моделью и сервисом.
Ничего не обучает и не читает CSV: загружает bundle.joblib и отвечает на запросы.
"""
from pathlib import Path

import joblib

# bundle.joblib лежит рядом с этим файлом, в папке models/
BUNDLE_PATH = Path(__file__).resolve().parent / "bundle.joblib"

_bundle = None  # кэш: файл читаем один раз, а не на каждый запрос


def load_bundle(path=BUNDLE_PATH):
    """Загружает bundle.joblib один раз и возвращает его из кэша при повторных вызовах."""
    global _bundle
    if _bundle is None:
        if not path.exists():
            raise FileNotFoundError(
                f"Не найден {path}. Сначала запустите models_study/recommender_train.py"
            )
        _bundle = joblib.load(path)
    return _bundle


def recommend(visitor_id, n=10):
    """Персональные рекомендации. Для неизвестного пользователя возвращает популярное."""
    b = load_bundle()
    u = b["user_idx"].get(visitor_id)
    if u is None:  # важно именно "is None": строка 0 тоже допустима
        return b["popular"][:n]
    ids, _ = b["als"].recommend(
        u, b["mat"][u], N=n, filter_already_liked_items=True
    )
    return [int(x) for x in b["item_ids"][ids]]


def similar_items(item_id, n=10):
    """Похожие товары по векторам ALS. Сам товар в ответ не попадает."""
    b = load_bundle()
    i = b["item_pos"].get(item_id)
    if i is None:  # товара не было в train
        return []
    ids, _ = b["als"].similar_items(i, N=n + 1)  # +1 на случай, если вернётся сам товар
    result = [int(x) for x in b["item_ids"][ids] if x != item_id]
    return result[:n]


if __name__ == "__main__":
    # ручная проверка: python models/recommender.py
    b = load_bundle()
    known = next(iter(b["user_idx"]))  # первый известный пользователь
    print("Известный пользователь:", known, recommend(known, 10))
    print("Неизвестный пользователь:", recommend(-1, 10))
    item = next(iter(b["item_pos"]))
    print("Похожие на товар", item, ":", similar_items(item, 5))