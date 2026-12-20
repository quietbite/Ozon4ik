"""Общие элементы интерфейса: шапка, карточки, плашка внизу."""
import zlib
from pathlib import Path

import streamlit as st

GUEST = "Гость"
OTHER = "Ввести номер…"
VISITORS = [GUEST, 2, 7, 23, OTHER]  # показательные посетители, ждём /visitors
RATE = 0.5274

FOOTER = ("Ozon4ik 2026")
"""Демо-каталог. Названия и описания товаров сгенерированы для демонстрации. "
          "Данные двух открытых датасетов (RetailRocket и Olist), товары между блоками не связаны."""
ASSETS = Path(__file__).resolve().parent / "assets" / "categories"

CSS = """<style>
.nw {white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.brand {font-size: 2.2rem; font-weight: 700; line-height: 1.2;}
</style>"""

CATEGORY_RU = {
    "health_beauty": ("Красота и здоровье"),
    "furniture_decor": ("Мебель и декор" ),
    "sports_leisure": ("Спорт и отдых" ),
    "computers_accessories": ("Компьютеры" ),
    "toys": ("Игрушки"),
    "watches_gifts": ("Часы и подарки"),
    "housewares": ("Товары для дома" ),
    "bed_bath_table": ("Текстиль"),
}
CATEGORY_COLORS = {
    "health_beauty": "#f8d7e0",
    "furniture_decor": "#f5e6c8",
    "sports_leisure": "#d4edda",
    "computers_accessories": "#cfd8f7",
    "toys": "#fde2b8",
    "watches_gifts": "#e8dcf5",
    "housewares": "#d6eef0",
    "bed_bath_table": "#f0e6dc",
}
DEFAULT_COLOR = "#C9CBE0"  

CATEGORY_ICONS = {
    "health_beauty": "🧴",
    "furniture_decor": "🛋️",
    "sports_leisure": "⚽",
    "computers_accessories": "⌨️",
    "toys": "🧸",
    "watches_gifts": "⌚",
    "housewares": "🫖",
    "bed_bath_table": "🛏️",
}
DEFAULT_ICON = "📦"  # для категорий без иконки

# Синтетические названия для товаров RetailRocket (в данных их нет)
RETAIL_NAMES = [
    "Стеклянная кружка", "Печатный станок", "Деревянная рамка", "Настольная лампа",
    "Вязаный плед", "Керамическая ваза", "Кожаный кошелёк", "Беговые кроссовки",
    "Смарт-часы", "Йога-коврик", "Походный термос", "Пазл на 1000 деталей",
    "Фотоаппарат компактный", "Настольная игра", "Кухонные весы", "Электрический чайник",
    "Городской рюкзак", "Беспроводные наушники", "Блокнот в клетку", "Набор цветных карандашей",
]


def _hash(x):
    return zlib.crc32(str(x).encode())


def retail_name(item_id):
    """Детерминированное название товара RetailRocket: один id всегда даёт одно название."""
    return RETAIL_NAMES[_hash(item_id) % len(RETAIL_NAMES)]


def money(x_brl):
    x = float(x_brl) * float(RATE)
    s = f"{x:,.2f}".replace(",", " ").replace(".", ",")
    return f"{s} BYN"

def category_label(cat):
    if not cat:
        return "Без категории"
    return CATEGORY_RU.get(cat, cat.replace("_", " ").capitalize())


def product_description(name, category, price):
    """Короткое описание. Честно помечено как сгенерированное: текста товаров в Olist нет."""
    return (f"{name} из категории «{category_label(category)}». "
            f"Универсальный товар для дома, подарка и повседневной жизни. "
            "Подойдёт взрослым и детям, отлично смотрится как подарок "
            "на праздники, дни рождения и просто для себя. "
            "Простой в использовании и практичный в каждый день."
            )



def visitor_id():
    v = st.session_state.get("visitor", GUEST)
    if v == GUEST:
        return -1
    if v == OTHER:
        return int(st.session_state.get("visitor_custom", 0))
    return int(v)


def go_search(query):
    st.session_state["query"] = query
    try:
        st.switch_page("pages/1_Поиск.py")
    except Exception:
        st.info("Страница поиска ещё не создана.")


def header():
    """Шапка: название, поиск, посетитель, тема. Первой строкой каждой страницы."""
   
    st.markdown(CSS, unsafe_allow_html=True)
    

    c1, c2, c3, c4 = st.columns([1.5, 5, 1.6, 1.2], vertical_alignment="bottom")
    c1.markdown("<div class='brand'>Ozon4ik</div>", unsafe_allow_html=True)

    with c2.form("search_form", border=False):
        a, b = st.columns([5, 1], vertical_alignment="bottom")
        q = a.text_input("Поиск", placeholder="furniture, health beauty, toys",
                         label_visibility="collapsed")
        sent = b.form_submit_button("Найти", use_container_width=True)

    c3.selectbox("Посетитель", VISITORS, key="visitor")
    if st.session_state.get("visitor") == OTHER:
        c3.number_input("Номер посетителя", min_value=0, value=2, step=1, key="visitor_custom")
    if sent and q.strip():
        go_search(q.strip())
    st.divider()


def footer():
    st.divider()
    st.markdown(
        f"<div style='text-align:center;color:#6b7280;font-size:0.9rem;padding:8px 0'>{FOOTER}</div>",
        unsafe_allow_html=True,
    )


def placeholder_box(color, label=""):
    """Заглушка вместо картинки. Цвет передаётся готовым HEX-кодом."""
    st.markdown(
        f"<div style='height:120px;border-radius:8px;"
        f"background:{color};display:flex;align-items:center;"
        f"justify-content:center;font-size:32px;color:#333'>{label}</div>",
        unsafe_allow_html=True,
    )


def category_image(cat, item_id=None):
    """Картинка категории из assets, иначе заглушка цвета категории с иконкой."""
    path = ASSETS / f"{cat}.jpg"
    if cat and path.exists():
        st.image(str(path), use_container_width=True)
    else:
        color = CATEGORY_COLORS.get(cat, DEFAULT_COLOR)
        icon = CATEGORY_ICONS.get(cat, DEFAULT_ICON)
        placeholder_box(color, icon)


def retailrocket_card(item_id, on_similar_key):
    """Карточка рекомендации. Возвращает True, если нажали «Похожие»."""
    with st.container(border=True):
        hue = zlib.crc32(str(item_id).encode()) % 360
        placeholder_box(f"hsl({hue},45%,88%)", "🛍️")
        st.markdown(f"<div class='nw'><b>{retail_name(item_id)}</b></div>",
                    unsafe_allow_html=True)
        st.caption(f"арт. {item_id}")
        return st.button("Часто смотрят вместе", key=on_similar_key, use_container_width=True)


def olist_card(item, key):
    """Карточка товара Olist. Возвращает True, если нажали «Открыть»."""
    with st.container(border=True):
        category_image(item.get("category"), item["product_id"])
        name = item.get("name") or "Товар"
        st.markdown(f"<div class='nw'><b>{name}</b></div>", unsafe_allow_html=True)
        st.caption(category_label(item.get("category")))
        st.write(money(item["price_median"]))
        return st.button("Открыть", key=key, use_container_width=True)