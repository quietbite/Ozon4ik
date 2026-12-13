"""FastAPI-слой: связывает models/ и app/.
Запуск из корня Ozon4ik:  uvicorn service.main:app --reload
Документация и ручной тест:  http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException, Query
from service import catalog, pricing_data
from models import pricing, recommender, search
from service import pricing_data
from service.schemas import (PricingResponse, RecommendResponse, SearchResponse,
                             SimilarResponse)

app = FastAPI(title="Ozon4ik API")

PRICING_NOTE = "Оценка по наблюдательным данным, не причинный эффект."


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/recommend", response_model=RecommendResponse)
def recommend(visitor_id: int, n: int = Query(10, ge=1, le=50)):
    # Неизвестный посетитель получает популярное, ошибки нет (так устроен models)
    return {"visitor_id": visitor_id, "items": recommender.recommend(visitor_id, n)}


@app.get("/similar", response_model=SimilarResponse)
def similar(item_id: int, n: int = Query(10, ge=1, le=50)):
    # Неизвестный товар даёт пустой список: это не ошибка
    return {"item_id": item_id, "items": recommender.similar_items(item_id, n)}


@app.get("/search", response_model=SearchResponse)
def search_products(q: str = Query("", description="запрос на английском"),
                    n: int = Query(10, ge=1, le=50)):
    items = []
    for it in search.search(q, n):
        meta = catalog.get_name(it["product_id"])
        if meta is None:           # товара нет в каталоге: пропускаем, а не отдаём без названия
            continue
        items.append({**it, "name": meta["name"], "synthetic": meta["synthetic"]})
    return {"query": q, "items": items}


@app.get("/pricing/scenarios", response_model=PricingResponse)
def pricing_scenarios(product_id: str):
    p = pricing_data.get_product(product_id)
    if p is None:
        raise HTTPException(404, "Товар не найден среди демо-товаров")
    meta = catalog.get_name(product_id)
    name = meta["name"] if meta else f"Товар, арт. {product_id[:6].upper()}"
    scen = pricing.scenarios(product_id, p["category"], p["price"],
                             p["lag1"], p["roll4"], p["age"])
    return {"product_id": product_id, "name": name, "category": p["category"],
            "current_price": p["price"], "scenarios": scen, "note": PRICING_NOTE}


@app.get("/pricing/demo-products")
def demo_products():
    return {"product_ids": pricing_data.list_demo_ids()}