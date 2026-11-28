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

TABS = {"Home": ":material/home:", "Evidence": ":material/description:", "Profile": ":material/person:"}

# Demo links: open straight into a state, e.g. ?persona=nok&tab=Evidence&add=rent
# Applied once per browser session, so tapping around afterwards works normally.
if "persona" not in st.session_state:
    qp = st.query_params
    persona = qp.get("persona", "somchai")
    screens.set_persona(persona if persona in screens.PERSONAS else "somchai")
    for eid in qp.get_all("add"):
        if eid in screens.CATALOGUE:
            screens.add_evidence(eid)
    tab = qp.get("tab", "Home").capitalize()
    st.session_state.tab = tab if tab in TABS else "Home"
    st.session_state.still = qp.get("still") == "1"  # screenshots: final values, no motion
st.session_state.setdefault("tab", "Home")
# Re-tapping the selected tab deselects the segmented control (value None): stay where we were
if st.session_state.tab not in TABS:
    st.session_state.tab = st.session_state.get("last_tab", "Home")
st.session_state.last_tab = st.session_state.tab
if st.session_state.get("still"):
    st.markdown("<style>.vc-count,.vc-ring,.vc-delta{animation:none!important}"
                ".vc-count{--vc-n:var(--to)!important}.vc-ring{--vc-fill:var(--fill)!important}</style>",
                unsafe_allow_html=True)

{"Home": screens.home, "Evidence": screens.evidence, "Profile": screens.profile}[st.session_state.tab]()

# Seen the score animate once; later reruns start from the current value.
st.session_state.prev_score = screens.score(st.session_state.evidence).score

with st.container(key="tabbar"):
    st.segmented_control("Navigation", list(TABS), key="tab", format_func=lambda t: f"{TABS[t]} {t}",
                         label_visibility="collapsed")
