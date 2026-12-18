"""Streamlit app: streamlit run app.py"""
import pandas as pd
import streamlit as st
from src.assistant import answer
from src.profile import column_kinds, schema_text

st.set_page_config(page_title="Natural-Language Analytics Assistant", layout="wide")
st.title("Natural-Language Analytics Assistant")
st.caption("Ask questions in plain English. SQL runs read-only on DuckDB, with a rule-based fallback.")

up = st.sidebar.file_uploader("Upload a CSV (or use the sample)", type="csv")
df = pd.read_csv(up) if up else pd.read_csv("data/sample_sales.csv")
for c in df.columns:
    if "date" in c.lower():
        df[c] = pd.to_datetime(df[c], errors="coerce")
if not up:
    st.sidebar.info("Using SYNTHETIC sample sales data.")

with st.expander("Data preview and schema"):
    st.dataframe(df.head(20)); st.code(schema_text(df))

q = st.text_input("Your question", "top 3 regions by revenue")
if st.button("Ask") and q.strip():
    out = answer(q, df)
    for n in out["notes"]:
        st.warning(n)
    if out["ok"]:
        st.subheader("Answer"); st.write(out["summary"]); st.caption(f"Source: {out['source']}")
        st.code(out["sql"], language="sql")
        res = out["result"]; st.dataframe(res)
        if res.shape[1] == 2 and pd.api.types.is_numeric_dtype(res.iloc[:, 1]) and len(res) > 1:
            st.bar_chart(res.set_index(res.columns[0]))
