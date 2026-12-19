"""Страница одного товара Olist: название, категория, цена, описание, похожие из категории."""
import streamlit as st

from api_client import ApiError, get
from components import (category_image, category_label, footer, header,
                        money, olist_card, product_description)

header()

item = st.session_state.get("product")
if not item:
    st.info("Выберите товар в поиске.")
    if st.button("Перейти к поиску"):
        st.switch_page("pages/1_Поиск.py")
    footer()
    st.stop()

pid = item["product_id"]
name = item.get("name") or "Товар"
cat = item.get("category")

left, right = st.columns([1, 2])
with left:
    category_image(cat, pid)
with right:
    st.markdown(f"<div class='nw' style='font-size:1.9rem;font-weight:700'>{name}</div>",
                unsafe_allow_html=True)
    st.write(f"Категория: {category_label(cat)}")
    st.write(f"Цена: **{money(item['price_median'])}**")
    st.write(product_description(name, cat, item["price_median"]))
    st.caption(f"Артикул: {pid[:8]}")

b1, b2, _ = st.columns([1, 1, 3])
if b1.button("Назад к поиску", use_container_width=True):
    st.switch_page("pages/1_Поиск.py")

@st.cache_data(ttl=600)
def demo_ids():
    return get("/pricing/demo-products")["product_ids"]

try:
    is_demo = pid in demo_ids()
except ApiError as e:
    st.error(str(e))
    is_demo = False
if is_demo and b2.button("Анализ цены", use_container_width=True):
    st.session_state["pricing_product"] = pid
    st.session_state["role"] = "Продавец"
    st.switch_page("pages/3_Анализ_цены.py")

if cat:
    st.subheader("Ещё из этой категории")
    try:
        others = get("/search", {"q": cat.replace("_", " "), "n": 9})["items"]
    except ApiError as e:
        st.error(str(e))
        others = []
    others = [o for o in others if o["product_id"] != pid][:4]
    cols = st.columns(4)
    for col, o in zip(cols, others):
        with col:
            if olist_card(o, f"more_{o['product_id']}"):
                st.session_state["product"] = o
                st.rerun()

footer()