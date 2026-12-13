"""Страница одного товара Olist."""
import streamlit as st

from api_client import ApiError, get
from components import category_image, category_label, footer, header, money

header()


@st.cache_data(ttl=600)
def demo_ids():
    return get("/pricing/demo-products")["product_ids"]


@st.cache_data(ttl=600)
def catalog_card(pid):
    """Карточка из /catalog. Пока эндпоинта нет, возвращает None."""
    try:
        return get(f"/catalog/{pid}")
    except ApiError:
        return None


item = st.session_state.get("product")
if not item:
    st.info("Выберите товар в поиске.")
    if st.button("Перейти к поиску"):
        st.switch_page("pages/search.py")
    footer()
    st.stop()

pid = item["product_id"]
extra = catalog_card(pid) or {}

left, right = st.columns([1, 2])
with left:
    category_image(item.get("category"), pid)
with right:
    st.title(extra.get("name") or item.get("name") or "Товар")
    st.write(f"Категория: {category_label(item.get('category'))}")
    st.write(f"Медианная цена: **{money(item['price_median'])}**")
    # поля каталога показываем, только если они пришли из API
    labels = {"weight_g": "Вес, г", "photos_qty": "Число фото"}
    for key, label in labels.items():
        if extra.get(key) is not None:
            st.write(f"{label}: {extra[key]}")
    st.caption(f"Артикул в данных: {pid}")

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("Назад к поиску", use_container_width=True):
    st.switch_page("pages/search.py")

# «Анализ цены» только у демо-товаров, для остальных нет надёжных lag1, roll4, age
try:
    is_demo = pid in demo_ids()
except ApiError as e:
    st.error(str(e))
    is_demo = False
if is_demo and b2.button("Анализ цены", use_container_width=True):
    st.session_state["pricing_product"] = pid
    st.session_state["role"] = "Продавец"
    st.switch_page("pages/pricing.py")

footer()