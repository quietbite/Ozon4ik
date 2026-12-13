"""Проверка слоя поиска (models/search.py). Запуск из корня: python models/check_search.py"""
import sys

import search  # models/ попадает в sys.path автоматически, так как скрипт лежит здесь

failures = []  # сюда складываем проваленные проверки


def check(name, ok, details=""):
    print(f"[{'OK  ' if ok else 'FAIL'}] {name} {details}")
    if not ok:
        failures.append(name)


b = search.load_search_bundle()
known_cats = set(b["products"]["category"].unique())

# ---------- 1. Обычный запрос ----------
res = search.search("health beauty", n=10)
check("длина списка не больше n", 0 < len(res) <= 10, f"({len(res)})")
check("нет дубликатов товаров",
      len({r["product_id"] for r in res}) == len(res))
check("все товары из категории запроса",
      all(r["category"] == "health_beauty" for r in res))
check("поля результата на месте",
      all({"product_id", "category", "price_median", "score"} <= set(r) for r in res))
check("цены положительные", all(r["price_median"] > 0 for r in res))

# ---------- 2. Пустой и неизвестный запрос ----------
check("пустой запрос даёт пустой список", search.search("") == [])
check("только пробелы дают пустой список", search.search("   ") == [])
check("несуществующие слова дают пустой список",
      search.search("несуществующее слово") == [])

# ---------- 3. Категории из bundle ----------
res2 = search.search("bed bath table", n=5)
check("вторая категория: все товары из неё",
      len(res2) > 0 and all(r["category"] == "bed_bath_table" for r in res2))
check("категории результатов существуют в bundle",
      all(r["category"] in known_cats for r in res + res2))

# ---------- 4. Воспроизводимость ----------
check("повторный вызов даёт тот же результат",
      search.search("health beauty", n=10) == res)

print()
if failures:
    print("Провалено:", failures)
    sys.exit(1)
print("Все проверки пройдены.")