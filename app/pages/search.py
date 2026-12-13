"""Поиск по категориям Olist (BM25)."""
import streamlit as st

from api_client import ApiError, get
from components import footer, header, olist_card

header()

PAGE = 12     # сколько карточек добавляет «Показать ещё»
API_MAX = 50  # потолок параметра n в API

query = st.session_state.get("query", "").strip()

# новый запрос сбрасывает число показанных карточек
if st.session_state.get("search_last_query") != query:
    st.session_state["search_last_query"] = query
    st.session_state["search_n"] = PAGE
n = st.session_state.get("search_n", PAGE)


@st.cache_data(ttl=600)
def run_search(q, n):
    return get("/search", {"q": q, "n": n})["items"]


st.subheader("Поиск")
if not query:
    st.info("Введите запрос в строке вверху. Примеры: furniture, health beauty, toys.")
else:
    st.caption(f"Запрос: «{query}»")
    try:
        items = run_search(query, n)
    except ApiError as e:
        st.error(str(e))
        items = []
    else:
        if not items:
            st.write("Ничего не найдено. Попробуйте название категории на английском.")

    cols = st.columns(4)
    for i, it in enumerate(items):
        with cols[i % 4]:
            if olist_card(it, f"open_{it['product_id']}"):
                st.session_state["product"] = it  # карточка пойдёт на страницу товара
                st.switch_page("pages/product.py")

    # если вернулось ровно n, возможно, есть ещё
    if items and len(items) >= n and n < API_MAX:
        if st.button("Показать ещё"):
            st.session_state["search_n"] = min(n + PAGE, API_MAX)
            st.rerun()

st.caption("Поиск работает по названиям категорий. Порядок результатов внутри категории "
           "определяется порядком строк в данных, а не релевантностью.")
footer()