"""VendorCredit: merchant and lender workspaces.

Run:  python -m streamlit run app.py
Phone on the same Wi-Fi:  python -m streamlit run app.py --server.address 0.0.0.0
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="VendorCredit", page_icon=":material/shield:", layout="wide",
                   initial_sidebar_state="collapsed")

from views import lender, merchant  # noqa: E402
from views.components import app_bar  # noqa: E402
from views.data import USING_SAMPLE, assessment, get_demo  # noqa: E402
from views.theme import inject_css  # noqa: E402

inject_css()
demo = get_demo(seed=42, as_of="2026-10-31")

ids = demo.roster.vendor_id.tolist()
names = dict(zip(demo.roster.vendor_id, demo.roster.store_name))
st.session_state.setdefault("vendor_id", "S01" if "S01" in ids else ids[0])
st.session_state.setdefault("workspace", "Merchant")

app_bar(USING_SAMPLE)

c1, c2 = st.columns([1, 1.3], gap="small")
with c1:
    ws = st.segmented_control("Workspace", ["Merchant", "Lender"], key="workspace",
                              label_visibility="collapsed")
    if ws is None:  # segmented control can be deselected; keep one active
        st.session_state.workspace = ws = "Merchant"
with c2:
    st.selectbox("Store", ids, key="vendor_id", format_func=lambda v: names[v],
                 label_visibility="collapsed")

a = assessment(demo, st.session_state.vendor_id)
(merchant if ws == "Merchant" else lender).render(demo, a)
