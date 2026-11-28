"""VendorCredit: build a credit score from bills, housing payments and what you own.

Run:  python -m streamlit run app.py
Phone on the same Wi-Fi:  python -m streamlit run app.py --server.address 0.0.0.0
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="VendorCredit", page_icon=":material/verified_user:", layout="centered",
                   initial_sidebar_state="collapsed")

from views import screens  # noqa: E402
from views.theme import inject_css  # noqa: E402

inject_css()

if "persona" not in st.session_state:
    screens.set_persona("somchai")
st.session_state.setdefault("tab", "Home")

TABS = {"Home": ":material/home:", "Evidence": ":material/description:", "Profile": ":material/person:"}

{"Home": screens.home, "Evidence": screens.evidence, "Profile": screens.profile}[st.session_state.tab]()

# Seen the score animate once; later reruns start from the current value.
st.session_state.prev_score = screens.score(st.session_state.evidence).score

with st.container(key="tabbar"):
    st.segmented_control("Navigation", list(TABS), key="tab", format_func=lambda t: f"{TABS[t]} {t}",
                         label_visibility="collapsed")
if st.session_state.tab is None:  # a tab can't be deselected
    st.session_state.tab = "Home"
    st.rerun()
