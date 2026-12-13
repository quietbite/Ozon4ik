"""Форматы ответов API. FastAPI проверяет по ним, что мы отдаём правильные типы."""
from pydantic import BaseModel


class RecommendResponse(BaseModel):
    visitor_id: int
    items: list[int]          # itemid RetailRocket


class SimilarResponse(BaseModel):
    item_id: int
    items: list[int]


class SearchItem(BaseModel):
    product_id: str           # product_id Olist (str, не int!)
    name: str                 # синтетическое название из каталога
    category: str
    price_median: float
    score: float              # оценка BM25
    synthetic: bool = True    # название сгенерировано; в интерфейсе не выводится


class SearchResponse(BaseModel):
    query: str
    items: list[SearchItem]


class Scenario(BaseModel):
    multiplier: float
    price: float
    forecast_qty: float
    forecast_revenue: float
    qty_change: float
    revenue_change: float


class PricingResponse(BaseModel):
    product_id: str
    name: str
    category: str
    current_price: float
    scenarios: list[Scenario]
    note: str