"""
Проверка слоя рекомендаций (models/recommender.py).
Не оценивает качество рекомендаций, только проверяет, что код работает корректно.
Запуск из папки Ozon4ik:  backend\\.venv\\Scripts\\python.exe models\\check_recommender.py
"""
import sys

import recommender as rec  # models/ попадает в sys.path автоматически, так как скрипт здесь

K = 10          # длина списка рекомендаций
K_SIM = 5       # длина списка похожих товаров

failures = []   # сюда складываем описания проваленных проверок


def check(name, ok, details=""):
    """Печатает результат одной проверки и запоминает провал."""
    status = "OK  " if ok else "FAIL"
    print(f"[{status}] {name} {details}")
    if not ok:
        failures.append(name)


b = rec.load_bundle()

# Берём известного пользователя и его историю прямо из bundle (строка матрицы).
known = next(iter(b["user_idx"]))
u = b["user_idx"][known]
history = set(int(x) for x in b["item_ids"][b["mat"][u].indices])  # товары, которые он видел в train

# ---------- 1. Известный пользователь ----------
recs_known = rec.recommend(known, K)
check("известный: длина списка", len(recs_known) == K, f"({len(recs_known)} из {K})")
check("известный: нет дубликатов", len(set(recs_known)) == len(recs_known))
seen_in_recs = [x for x in recs_known if x in history]
check("известный: ни один товар не из истории train",
      not seen_in_recs, f"(пересечений: {len(seen_in_recs)})")

# ---------- 2. Неизвестный пользователь ----------
recs_unknown = rec.recommend(-1, K)   # -1 нет в словаре user_idx
check("неизвестный: не падает и отдаёт список",
      isinstance(recs_unknown, list) and len(recs_unknown) == K,
      f"(длина {len(recs_unknown)})")
check("неизвестный: получает популярное",
      recs_unknown == [int(x) for x in b["popular"][:K]])

# ---------- 3. Похожие товары ----------
item = next(iter(b["item_pos"]))      # любой товар, который есть в модели
sims = rec.similar_items(item, K_SIM)
check("похожие: длина списка", len(sims) == K_SIM, f"(длина {len(sims)})")
check("похожие: сам товар не возвращается", item not in sims)
check("похожие: нет дубликатов", len(set(sims)) == len(sims))

missing = rec.similar_items(-999999, K_SIM)  # товара точно нет
check("похожие: неизвестный товар даёт пустой список", missing == [])

# ---------- 4. Воспроизводимость ----------
check("воспроизводимость: повторный вызов даёт тот же результат",
      rec.recommend(known, K) == recs_known)

# ---------- Итог ----------
print()
if failures:
    print(f"Провалено проверок: {len(failures)}")
    for f in failures:
        print("  -", f)
    sys.exit(1)   # ненулевой код выхода: удобно, если позже запускать проверку автоматически
else:
    print("Все проверки пройдены.")