"""Диагностика BM25: есть ли различия в оценках внутри категории."""
import joblib
import numpy as np

# bundle создаёт search_train.py (train_all.py); запуск из корня проекта
b = joblib.load("models/search_bundle.joblib")
df, bm25 = b["products"], b["bm25"]
cat_text = dict(zip(df["category"], df["category_text"]))

for cat in list(cat_text)[:10]:
    s = bm25.get_scores(cat_text[cat].split())      # BM25-оценки всех товаров на запрос-категорию
    top = np.argsort(-s)[:100]                      # топ-100 кандидатов, как в search_train
    share = (df.iloc[top]["category"] == cat).mean()  # доля кандидатов из своей категории
    print(f"{cat:30s} товаров: {(df['category'] == cat).sum():5d} | "
          f"уникальных bm25 в топ-100: {len(np.unique(s[top])):3d} | своя категория: {share:.2f}")