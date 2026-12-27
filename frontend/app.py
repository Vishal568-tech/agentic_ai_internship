"""Streamlit UI. Talks to the FastAPI backend. Run: streamlit run frontend/app.py"""
import html
import os

import httpx
import pandas as pd
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
COMPARE_MAX = 4

st.set_page_config(page_title="ShopMate AI", page_icon="🛍️", layout="wide")


def api(method: str, path: str, **kwargs):
    response = httpx.request(method, API_URL + path, timeout=120, **kwargs)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=300)
def meta():
    return api("GET", "/meta")


def new_chat():
    st.session_state.update(session_id=None, messages=[])


if "messages" not in st.session_state:
    new_chat()
    st.session_state.history = []  # earlier conversations in this browser session

try:
    options = meta()
except httpx.HTTPError:
    st.error(f"The ShopMate API at {API_URL} is not reachable. Start it with: uvicorn src.api:app")
    st.stop()

with st.sidebar:
    st.header("Filters")
    category = st.selectbox("Category", ["Any", *options["categories"]])
    brands = st.multiselect("Brands", options["brands"])
    low = st.number_input("Minimum price (₹)", min_value=0, value=None, step=1000)
    high = st.number_input("Maximum price (₹)", min_value=0, value=None, step=1000)
    rating = st.slider("Minimum rating", 0.0, 5.0, 0.0, 0.5)
    in_stock = st.checkbox("In stock only")

    st.header("Conversation history")
    if st.button("➕ New chat", width="stretch"):
        if st.session_state.messages:
            st.session_state.history.append((st.session_state.session_id, st.session_state.messages))
        new_chat()
    for i, (sid, messages) in enumerate(st.session_state.history):
        if st.button(messages[0]["content"][:40], key=f"history-{i}", width="stretch"):
            current = st.session_state.history.pop(i)
            if st.session_state.messages:
                st.session_state.history.append((st.session_state.session_id, st.session_state.messages))
            st.session_state.update(session_id=current[0], messages=current[1])
            st.rerun()

filters = {"category": None if category == "Any" else category, "brands": brands, "min_price": low,
           "max_price": high, "min_rating": rating or None, "in_stock": in_stock}
if low is not None and high is not None and low > high:
    st.sidebar.warning("Minimum price is above maximum price.")


def product_cards(products: list[dict], turn: int):
    for start in range(0, len(products), 3):
        for column, p in zip(st.columns(3), products[start:start + 3]):
            with column.container(border=True):
                if p["image_url"]:
                    st.image(p["image_url"], width="stretch")
                st.markdown(f"**{html.escape(p['name'])}**")
                discount = f"  ~~₹{p['mrp']:,.0f}~~" if p["mrp"] > p["price"] else ""
                st.markdown(f"### ₹{p['price']:,.0f}{discount}")
                st.caption(f"⭐ {p['rating']} ({p['review_count']} reviews)" if p["rating"] else "No reviews yet")
                if p["available_qty"]:
                    st.success(f"In stock ({p['available_qty']})")
                else:
                    st.error("Out of stock")
                with st.expander("Specifications"):
                    for key, value in p["specs"].items():
                        st.write(f"{key.replace('_', ' ').title()}: {value}")
                if st.checkbox("Compare", key=f"cmp-{turn}-{p['id']}"):
                    selected.add(p["code"])


def show(message: dict, turn: int):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        for notice in message.get("notices", []):
            st.caption(f"ℹ️ {notice}")
        if message.get("comparison"):
            table = pd.DataFrame(message["comparison"]).set_index("Product").T.astype(str)
            st.dataframe(table, width="stretch")
        if message.get("products"):
            product_cards(message["products"], turn)


def send(prompt: str):
    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        with st.spinner("Searching the catalogue..."):
            reply = api("POST", "/chat", json={"message": prompt, "session_id": st.session_state.session_id,
                                               "filters": filters})
    except httpx.HTTPError:
        st.session_state.messages.append({"role": "assistant", "content": "I couldn't reach the server. Please try again."})
        return
    st.session_state.session_id = reply["session_id"]
    st.session_state.messages.append({"role": "assistant", "content": reply["answer"], **{
        k: reply[k] for k in ("products", "comparison", "notices")}})


st.title("🛍️ ShopMate AI")
st.caption("All products, brands and reviews are fictional sample data.")

prompt = st.chat_input("Try: Recommend a laptop under ₹60,000", max_chars=1000)
if prompt:
    send(prompt)
selected: set[str] = set()  # rebuilt on every rerun from the ticked boxes
for turn, message in enumerate(st.session_state.messages):
    show(message, turn)

if len(selected) >= 2:
    chosen = sorted(selected)[:COMPARE_MAX]
    if st.button(f"Compare {len(chosen)} selected products", type="primary"):
        send("Compare " + " and ".join(chosen))
        for key in [k for k in st.session_state if str(k).startswith("cmp-")]:
            del st.session_state[key]
        st.rerun()
