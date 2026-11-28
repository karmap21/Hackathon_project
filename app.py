"""VendorCredit: build a credit score from bills, housing payments and what you own.

Run:  python -m streamlit run app.py
Phone on the same Wi-Fi:  python -m streamlit run app.py --server.address 0.0.0.0
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="VendorCredit", page_icon=":material/verified_user:", layout="centered",
                   initial_sidebar_state="collapsed")

from views import screens  # noqa: E402
from views.i18n import t  # noqa: E402
from views.theme import inject_css  # noqa: E402

inject_css()

TABS = {"Home": ":material/home:", "Evidence": ":material/description:", "Report": ":material/summarize:",
        "Profile": ":material/person:", "Settings": ":material/settings:"}

# Demo links: open straight into a state, e.g. ?persona=nok&tab=Evidence&add=rent
# Applied once per browser session, so tapping around afterwards works normally.
if "persona" not in st.session_state:
    qp = st.query_params
    persona = qp.get("persona", "somchai")
    screens.set_persona(persona if persona in screens.PERSONAS else "somchai")
    for eid in qp.get_all("add"):
        if eid in screens.CATALOGUE:  # demo links still need proof: attach it as a document on file
            screens._proofs().append(screens.verify.on_file(eid, screens.CATALOGUE[eid][5]))
            screens.add_evidence(eid)
    tab = qp.get("tab", "Home").capitalize()
    st.session_state.tab = tab if tab in TABS else "Home"
    st.session_state.still = qp.get("still") == "1"  # screenshots: final values, no motion
    st.session_state.lang = "th" if qp.get("lang") == "th" else "en"
st.session_state.setdefault("tab", "Home")
# Re-tapping the selected tab deselects the segmented control (value None): stay where we were
if st.session_state.tab not in TABS:
    st.session_state.tab = st.session_state.get("last_tab", "Home")
st.session_state.last_tab = st.session_state.tab
if st.session_state.get("still"):
    st.markdown("<style>.vc-count,.vc-ring,.vc-delta{animation:none!important}"
                ".vc-count{--vc-n:var(--to)!important}.vc-ring{--vc-fill:var(--fill)!important}</style>",
                unsafe_allow_html=True)

if st.session_state.get("signed_out"):
    screens.signed_out()
    st.stop()

{"Home": screens.home, "Evidence": screens.evidence, "Report": screens.report,
 "Profile": screens.profile, "Settings": screens.settings}[st.session_state.tab]()

# Seen the score animate once; later reruns start from the current value.
st.session_state.prev_score = screens.score(st.session_state.evidence).score

with st.container(key="tabbar"):
    st.segmented_control("Navigation", list(TABS), key="tab", format_func=lambda k: f"{TABS[k]} {t(k)}",
                         label_visibility="collapsed")

# Tab bar behaviour Streamlit can't express: collapse to a circle on scroll-down,
# expand on scroll-up or when the circle is tapped. Runs once per page in the parent document.
NAV_JS = """<script>
(() => {
  const w = window.parent, doc = w.document;
  if (w.__vcNav) return; w.__vcNav = true;
  const bar = () => doc.querySelector('.st-key-tabbar');
  let last = 0;
  doc.addEventListener('scroll', (e) => {
    const m = e.target; if (!m.matches || !m.matches('[data-testid="stMain"]')) return;
    const b = bar(); if (!b) return;
    const y = m.scrollTop, dy = y - last;
    if (y < 60) b.classList.remove('vc-collapsed');
    else if (dy > 8) b.classList.add('vc-collapsed');
    else if (dy < -8) b.classList.remove('vc-collapsed');
    if (Math.abs(dy) > 8 || y < 60) last = y;
  }, { capture: true, passive: true });
  doc.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('.st-key-tabbar');
    if (b && b.classList.contains('vc-collapsed')) { e.preventDefault(); e.stopPropagation(); b.classList.remove('vc-collapsed'); }
  }, true);
})();
</script>"""
with st.container(key="navjs"):
    components.html(NAV_JS, height=0)
