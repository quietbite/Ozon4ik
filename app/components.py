"""Общие элементы интерфейса: шапка, карточки, плашка внизу."""
import zlib
from pathlib import Path

import streamlit as st

GUEST = "Гость"
VISITORS = [GUEST, 2, 7, 23]  # известные посетители модели (временно, ждёт /visitors)

FOOTER = ("Демо-каталог. Названия сгенерированы, данные двух открытых датасетов "
          "(RetailRocket и Olist), товары между блоками не связаны.")

ASSETS = Path(__file__).resolve().parent / "assets" / "categories"

# Названия категорий для плиток. Если категории нет в словаре, показываем как есть.
CATEGORY_RU = {
    "health_beauty": ("Красота и здоровье", "💄"),
    "furniture_decor": ("Мебель и декор", "🛋️"),
    "sports_leisure": ("Спорт и отдых", "⚽"),
    "computers_accessories": ("Компьютеры", "💻"),
    "toys": ("Игрушки", "🧸"),
    "watches_gifts": ("Часы и подарки", "⌚"),
    "housewares": ("Товары для дома", "🏠"),
    "bed_bath_table": ("Текстиль", "🛏️"),
}


def visitor_id():
    """Текущий посетитель из шапки: -1 для гостя (API отдаёт популярное)."""
    v = st.session_state.get("visitor", GUEST)
    return -1 if v == GUEST else int(v)


def go_search(query):
    """Запоминает запрос и открывает страницу поиска."""
    st.session_state["query"] = query
    try:
        st.switch_page("pages/search.py")
    except Exception:
        st.info("Страница поиска ещё не создана.")


def apply_theme():
    """Применяет выбранную тему. Вызывается при каждом запуске страницы."""
    base = "dark" if st.session_state.get("dark_theme", False) else "light"
    st._config.set_option("theme.base", base)


def header():
    """Шапка: название, строка поиска, выбор посетителя, переключатель темы.
    Вызывать первой строкой каждой страницы (set_page_config должен идти первым)."""
    apply_theme()
    st.set_page_config(page_title="Ozon4ik", page_icon="🛍️", layout="wide")
    c1, c2, c3, c4 = st.columns([1.2, 4, 1.3, 1], vertical_alignment="bottom")
    c1.title("Ozon4ik")
    with c2.form("search_form", border=False):
        a, b = st.columns([5, 1], vertical_alignment="bottom")
        q = a.text_input("Поиск", placeholder="furniture, health beauty, toys",
                         label_visibility="collapsed")
        sent = b.form_submit_button("Найти", use_container_width=True)
    c3.selectbox("Посетитель", VISITORS, key="visitor")
    c4.toggle("Тёмная тема", key="dark_theme")
    if sent and q.strip():
        go_search(q.strip())
    st.divider()


def footer():
    st.divider()
    st.caption(FOOTER)


def placeholder_box(item_id, label="🛍️"):
    """Заглушка вместо картинки. Цвет зависит от id (работает и для int, и для str-хешей)."""
    hue = zlib.crc32(str(item_id).encode()) % 360
    st.markdown(
        f"<div style='height:120px;border-radius:8px;"
        f"background:hsl({hue},45%,88%);display:flex;align-items:center;"
        f"justify-content:center;font-size:32px'>{label}</div>",
        unsafe_allow_html=True,
    )


def category_label(cat):
    """Русское название категории, если есть в словаре, иначе английское без подчёркиваний."""
    if not cat:
        return "Без категории"
    return CATEGORY_RU.get(cat, (cat.replace("_", " ").capitalize(), ""))[0]


def money(x):
    """74.99 -> '74,99 R$'"""
    return f"{x:,.2f}".replace(",", " ").replace(".", ",") + " R$"


def category_image(cat, item_id):
    """Картинка категории из app/assets/categories/<категория>.jpg, иначе заглушка с инициалами."""
    path = ASSETS / f"{cat}.jpg"
    if cat and path.exists():
        st.image(str(path), use_container_width=True)
    else:
        initials = "".join(w[0] for w in (cat or "?").split("_")[:2]).upper()
        placeholder_box(item_id, initials)


def retailrocket_card(item_id, on_similar_key):
    """Карточка рекомендации. Возвращает True, если нажали «Похожие»."""
    with st.container(border=True):
        placeholder_box(item_id)
        st.markdown(f"**Товар №{item_id}**")
        return st.button("Похожие", key=on_similar_key, use_container_width=True)


def olist_card(item, key):
    """Карточка товара Olist. Возвращает True, если нажали «Открыть»."""
    with st.container(border=True):
        category_image(item.get("category"), item["product_id"])
        st.markdown(f"**{item.get('name') or 'Товар'}**")
        st.caption(category_label(item.get("category")))
        st.write(money(item["price_median"]))
        return st.button("Открыть", key=key, use_container_width=True)