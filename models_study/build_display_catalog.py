"""
Сборка каталога отображаемых названий товаров Olist.
Запуск из корня Ozon4ik:  python -m models_study.build_display_catalog
Ничего не обучает. Название детерминированно: один product_id всегда даёт одно название.
"""
import hashlib
from pathlib import Path

import pandas as pd

from models_study.naming_dicts import CATEGORY_WORDS

PRODUCTS = Path("data/raw/olist_products_dataset.csv")
TRANSLATION = Path("data/raw/product_category_name_translation.csv")
OUT = Path("data/processed/catalog_olist.parquet")

GENDER_IDX = {"м": 0, "ж": 1, "ср": 2}  # индекс рода в тройке прилагательного
ART_LEN = 6                              # длина артикула: 6 символов дают меньше коллизий, чем 4


def stable_number(text: str) -> int:
    """Число из md5. В отличие от hash() в Python, одинаково при каждом запуске."""
    return int(hashlib.md5(text.encode("utf-8")).hexdigest(), 16)


def make_name(product_id: str, category) -> str:
    """Название из существительного и прилагательного того же рода, плюс артикул."""
    article = product_id[:ART_LEN].upper()
    words = CATEGORY_WORDS.get(category)
    if words is None:  # категория без словаря или без перевода
        return f"Товар, арт. {article}"

    n = stable_number(product_id)
    nouns, adjs = words["nouns"], words["adjs"]
    noun, gender = nouns[n % len(nouns)]                 # существительное и его род
    adj = adjs[(n // len(nouns)) % len(adjs)][GENDER_IDX[gender]]  # прилагательное нужного рода
    name = f"{adj} {noun}"
    name = name[0].upper() + name[1:]                    # заглавная только первая буква
    return f"{name}, арт. {article}"

def main():
    prod = pd.read_csv(
        PRODUCTS,
        usecols=["product_id", "product_category_name", "product_weight_g", "product_photos_qty"],
    ).drop_duplicates("product_id")

    # В файле перевода есть BOM в начале, поэтому encoding="utf-8-sig"
    tr = pd.read_csv(TRANSLATION, encoding="utf-8-sig")
    tr_map = dict(zip(tr["product_category_name"], tr["product_category_name_english"]))
    prod["category"] = prod["product_category_name"].map(tr_map)

    catalog = pd.DataFrame({
        "product_id": prod["product_id"].values,
        "category": prod["category"].values,
        "name": [make_name(pid, cat) for pid, cat in zip(prod["product_id"], prod["category"])],
        "weight_g": prod["product_weight_g"].values,
        "photos": prod["product_photos_qty"].values,
        "synthetic": True,  # название сгенерировано, в интерфейсе не выводится
    })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    catalog.to_parquet(OUT, index=False)

    # Проверки: что попало в каталог и нет ли коллизий артикулов
    fallback = catalog["name"].str.startswith("Товар, арт.").sum()
    dup_art = catalog["product_id"].str[:ART_LEN].str.upper().duplicated().sum()
    print(f"Товаров: {len(catalog)}")
    print(f"Без словаря (запасное название): {fallback}")
    print(f"Повторов артикула из {ART_LEN} символов: {dup_art}")
    print("Примеры:")
    print(catalog[["product_id", "category", "name"]].head(8).to_string(index=False))
    print(f"Сохранено в {OUT}")


if __name__ == "__main__":
    main()