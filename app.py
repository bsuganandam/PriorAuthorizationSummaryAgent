import json
from pathlib import Path

import streamlit as st

from engine import evaluate, render_markdown

DATA = Path(__file__).parent / "data"
criteria = json.loads((DATA / "criteria.json").read_text())
cases = json.loads((DATA / "cases.json").read_text())

st.set_page_config(page_title="PA Summarizer", page_icon="📋", layout="centered")
st.title("📋 Prior Authorization Summarizer")
st.caption("Synthetic data only. Decision support demo, not a coverage determination.")

tab1, tab2 = st.tabs(["Sample cases", "Paste your own (synthetic) JSON"])

with tab1:
    pick = st.selectbox("PA request", cases,
                        format_func=lambda c: f"{c['case_id']} · {c['drug']} · {c['dx']}")
    with st.expander("Raw request"):
        st.json(pick)
    result = evaluate(pick, criteria)
    md = render_markdown(result)
    st.markdown(md)
    st.download_button("Download summary (.md)", md, file_name=f"{pick['case_id']}_summary.md")

with tab2:
    txt = st.text_area("Case JSON", json.dumps(cases[0], indent=2), height=300)
    try:
        st.markdown(render_markdown(evaluate(json.loads(txt), criteria)))
    except Exception as e:
        st.error(f"Could not parse case: {e}")

with st.sidebar:
    st.subheader("Criteria on file")
    for k, v in criteria.items():
        st.write(f"**{v['display']}** — {v['indication']}")
