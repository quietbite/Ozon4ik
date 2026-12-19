"""Анализ цены: сценарии «что будет при цене X»."""
import pandas as pd
import streamlit as st

from api_client import ApiError, get
from components import category_label, footer, header, money

header()
st.subheader("Анализ цены")

# Роль продавца: переключатель, а не отдельный тип пользователя
role = st.radio("Режим", ["Покупатель", "Продавец"], horizontal=True, key="role")
if role == "Покупатель":
    st.info("Анализ цены доступен в режиме «Продавец».")
    footer()
    st.stop()


@st.cache_data(ttl=600)
def scenarios(pid):
    return get("/pricing/scenarios", {"product_id": pid})


@st.cache_data(ttl=600)
def demo_labels():
    """id -> подпись для списка: название, если API его отдаёт, иначе начало id."""
    ids = get("/pricing/demo-products")["product_ids"]
    out = {}
    for pid in ids:
        try:
            out[pid] = scenarios(pid).get("name") or f"Товар {pid[:8]}"
        except ApiError:
            out[pid] = f"Товар {pid[:8]}"
    return out


try:
    with st.spinner("Загружаем товары…"):
        labels = demo_labels()
except ApiError as e:
    st.error(str(e))
    st.stop()

ids = list(labels)
start = st.session_state.get("pricing_product")
idx = ids.index(start) if start in ids else 0
pid = st.selectbox("Товар", ids, index=idx, format_func=lambda p: labels[p])

try:
    data = scenarios(pid)
except ApiError as e:
    st.error(str(e))
    st.stop()

df = pd.DataFrame(data["scenarios"])
df["multiplier"] = df["multiplier"].round(2)
mult_text = lambda m: f"×{m:.2f}".replace(".", ",")

st.write(f"Категория: {category_label(data['category'])}. "
         f"Текущая цена: **{money(data['current_price'])}**")

# ---------- Ползунок и выбранный сценарий ----------
mults = df["multiplier"].tolist()
sel = st.select_slider("Множитель цены", options=mults, value=1.0, format_func=mult_text)
row = df[df["multiplier"] == sel].iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric("Цена", money(row["price"]))
c2.metric("Прогноз продаж, шт./нед.", f"{row['forecast_qty']:.2f}".replace(".", ","),
          delta=f"{row['qty_change'] * 100:+.1f}%")
c3.metric("Прогноз выручки", money(row["forecast_revenue"]),
          delta=f"{row['revenue_change'] * 100:+.1f}%")

# ---------- Таблица ----------
table = pd.DataFrame({
    "Множитель": df["multiplier"].map(mult_text),
    "Цена, BYN": df["price"].round(2),
    "Прогноз продаж, шт./нед.": df["forecast_qty"].round(2),
    "Прогноз выручки, BYN": df["forecast_revenue"].round(2),
    "Изменение продаж, %": (df["qty_change"] * 100).round(1),
    "Изменение выручки, %": (df["revenue_change"] * 100).round(1),
})
st.dataframe(table, hide_index=True, use_container_width=True)

# ---------- График ----------
st.markdown("**Прогноз выручки по сценариям**")
chart = pd.DataFrame({"Выручка, BYN": df["forecast_revenue"].values},
                     index=df["multiplier"].map(mult_text).values)
st.bar_chart(chart)

# ---------- Вспомогательная кнопка ----------
if st.button("Максимум выручки (в пределах ±10%)"):
    near = df[(df["multiplier"] >= 0.9) & (df["multiplier"] <= 1.1)]
    best = near.loc[near["forecast_revenue"].idxmax()]
    st.write(f"Среди сценариев ±10% наибольший прогноз выручки при {mult_text(best['multiplier'])}: "
             f"цена {money(best['price'])}, выручка {money(best['forecast_revenue'])} "
             f"({best['revenue_change'] * 100:+.1f}% к текущей).")
    st.caption("Вспомогательная функция, не оптимизатор. Модель слабо использует цену, "
               "оценка наблюдательная.")
else:
    st.caption("Вспомогательная функция, не оптимизатор. Модель слабо использует цену, "
               "оценка наблюдательная.")

# note из API всегда на виду
st.info(data["note"])
footer()