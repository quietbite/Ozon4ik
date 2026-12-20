"""Главная: категории, персональная выдача, «Похожие»."""
import streamlit as st

# set_page_config один раз и первым вызовом, до st.navigation
st.set_page_config(page_title="Ozon4ik", page_icon="🛍️", layout="wide")

from api_client import ApiError, get
from components import (CATEGORY_RU, GUEST, footer, go_search, header,
                        retailrocket_card, retail_name, visitor_id)

header()

try:
    get("/health", timeout=3)
except ApiError as e:
    st.error(str(e))
    st.stop()


@st.cache_data(ttl=600)
def load_categories():
    try:
        data = get("/categories")
        rows = data["items"] if isinstance(data, dict) else data
        return [r["category"] for r in rows]
    except (ApiError, KeyError, TypeError):
        return list(CATEGORY_RU)


@st.cache_data(ttl=600)
def load_recs(vid, n):
    return get("/recommend", {"visitor_id": vid, "n": n})["items"]


st.subheader("Категории")
cats = load_categories()[:8]
cols = st.columns(4)
for i, cat in enumerate(cats):
    name = CATEGORY_RU.get(cat, cat.replace("_", " ").capitalize())
    if cols[i % 4].button(name, key=f"cat_{cat}", use_container_width=True):
        go_search(cat.replace("_", " "))

st.subheader("Каталог: сначала то, что подходит вам")
vid = visitor_id() #это нужно будет если скажут показать что выводится именно для конкретного пользователя
if vid == -1:
    st.caption("Выберите посетителя вверху, чтобы увидеть персональную выдачу.")
    st.caption("Выдача для гостя: популярные товары.")
else:
    st.caption(f"Персональная выдача для вас: от наиболее подходящего к менее подходящему.")

PAGE_REC, API_REC_MAX = 12, 50
n_rec = st.session_state.get("rec_n", PAGE_REC)

try:
    with st.spinner("Загружаем модель…"):
        recs = load_recs(vid, n_rec)
except ApiError as e:
    st.error(str(e))
    recs = []

cols = st.columns(4)
for i, item in enumerate(recs):
    with cols[i % 4]:
        if retailrocket_card(item, f"sim_{item}"):
            st.session_state["similar_for"] = item

if recs and len(recs) >= n_rec and n_rec < API_REC_MAX:
    if st.button("Показать ещё"):
        st.session_state["rec_n"] = min(n_rec + PAGE_REC, API_REC_MAX)
        st.rerun()

sim_for = st.session_state.get("similar_for")
if sim_for is not None:
    with st.container(border=True):
        head, close = st.columns([6, 1])
        head.markdown(f"**Часто смотрят вместе с «{retail_name(sim_for)}»**")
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
                st.markdown(f"<div class='nw'>{retail_name(s)}</div>", unsafe_allow_html=True)
                st.caption(f"арт. {s}")

footer()