"""Soi Score merchant demo with classified business income and verified business bills.

Run:  python -m streamlit run app.py
Phone on the same Wi-Fi:  python -m streamlit run app.py --server.address 0.0.0.0
"""
from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Soi Score", page_icon=":material/verified_user:", layout="centered",
                   initial_sidebar_state="collapsed")

from views import merchant_ui  # noqa: E402
from views.i18n import t  # noqa: E402
from views.theme import inject_css  # noqa: E402

inject_css()

TABS = {"Home": ":material/home:", "Evidence": ":material/description:", "Report": ":material/summarize:",
        "Profile": ":material/person:", "Settings": ":material/settings:"}

# A deep link selects a profile and a tab. Every profile loads its own documents.
if st.session_state.get("persona") not in merchant_ui.PROFILE_IDS:
    requested = st.query_params.get("persona", "demo01")
    st.session_state.persona = requested if requested in merchant_ui.PROFILE_IDS else "demo01"
    requested_tab = st.query_params.get("tab", "Home").capitalize()
    st.session_state.tab = requested_tab if requested_tab in TABS else "Home"
    st.session_state.lang = "th" if st.query_params.get("lang") == "th" else "en"
if st.session_state.get("tab") not in TABS:
    last = st.session_state.get("last_tab")
    st.session_state.tab = last if last in TABS else "Home"
st.session_state.last_tab = st.session_state.tab

profile_id = st.session_state.persona
result = merchant_ui.assessment(profile_id)
{"Home": merchant_ui.home, "Evidence": merchant_ui.evidence, "Report": merchant_ui.report,
 "Profile": merchant_ui.profile, "Settings": merchant_ui.settings}[st.session_state.tab](profile_id, result)

st.selectbox(merchant_ui.label("Demo profile", "โปรไฟล์สาธิต"), merchant_ui.PROFILE_IDS,
             key="persona", format_func=merchant_ui.profile_name)

if st.session_state.tab == "Settings":
    st.markdown('<div class="soi-credits" role="contentinfo">'
                '<img src="app/static/branding/soi-score-home.png" width="256" height="96" alt="Soi Score">'
                '<span>by Karma, Yash, Diya, Adi, Rishabh</span></div>', unsafe_allow_html=True)

with st.container(key="tabbar"):
    st.segmented_control("Navigation", list(TABS), key="tab", format_func=lambda k: f"{TABS[k]} {t(k)}",
                         label_visibility="collapsed")

# Tab bar behaviour Streamlit can't express: collapse to a circle on scroll-down,
# expand on scroll-up or when the circle is tapped. Runs once per page in the parent document.
NAV_JS = """<script>
(() => {
  const w = window.parent, doc = w.document;
  const screen = __SCREEN__;
  if (w.__vcScreen !== screen) {
    doc.querySelector('[data-testid="stMain"]')?.scrollTo(0, 0);
    doc.querySelector('.st-key-tabbar')?.classList.remove('vc-collapsed');
    w.__vcScreen = screen;
  }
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
    screen = json.dumps(f"{profile_id}/{st.session_state.tab}")
    components.html(NAV_JS.replace("__SCREEN__", screen), height=0)
