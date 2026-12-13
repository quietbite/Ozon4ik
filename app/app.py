"""Главная: шапка, плитки категорий, блок «Вам может понравиться»."""
import streamlit as st

from api_client import ApiError, get
from components import (CATEGORY_RU, GUEST, footer, go_search, header,
                        retailrocket_card, visitor_id)

header()

# Если API не запущен, дальше идти нет смысла
try:
    get("/health", timeout=3)
except ApiError as e:
    st.error(str(e))
    st.stop()


@st.cache_data(ttl=600)
def load_categories():
    """Категории из API. Пока эндпоинта /categories нет, берём статический список."""
    try:
        data = get("/categories")
        rows = data["items"] if isinstance(data, dict) else data
        return [r["category"] for r in rows]
    except (ApiError, KeyError, TypeError):
        return list(CATEGORY_RU)  # заглушка: 8 категорий из словаря


@st.cache_data(ttl=600)
def load_recs(vid, n):
    return get("/recommend", {"visitor_id": vid, "n": n})["items"]


# ---------- Категории ----------
st.subheader("Категории")
cats = load_categories()[:8]
cols = st.columns(4)
for i, cat in enumerate(cats):
    name, icon = CATEGORY_RU.get(cat, (cat.replace("_", " ").capitalize(), "📦"))
    if cols[i % 4].button(f"{icon} {name}", key=f"cat_{cat}", use_container_width=True):
        go_search(cat.replace("_", " "))

# ---------- Рекомендации ----------
st.subheader("Вам может понравиться")
if st.session_state.get("visitor", GUEST) == GUEST:
    st.caption("Популярные товары. Выберите посетителя вверху, чтобы увидеть персональные.")

try:
    with st.spinner("Загружаем модель…"):
        recs = load_recs(visitor_id(), 8)
except ApiError as e:
    st.error(str(e))
    recs = []

cols = st.columns(4)
for i, item in enumerate(recs):
    with cols[i % 4]:
        if retailrocket_card(item, f"sim_{item}"):
            st.session_state["similar_for"] = item

# ---------- Похожие ----------
sim_for = st.session_state.get("similar_for")
if sim_for is not None:
    with st.container(border=True):
        head, close = st.columns([6, 1])
        head.markdown(f"**Похожие на товар №{sim_for}**")
        if close.button("Закрыть"):
            st.session_state["similar_for"] = None
            st.rerun()
        try:
            sims = get("/similar", {"item_id": sim_for, "n": 5})["items"]
        except ApiError as e:
            st.error(str(e))
            sims = []
        if not sims:
            st.write("Похожих товаров не нашлось.")
        for col, s in zip(st.columns(5), sims):
            with col:
                st.markdown(f"Товар №{s}")

footer()