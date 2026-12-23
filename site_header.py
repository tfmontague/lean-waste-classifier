"""The portfolio site's header, shown at the top of the app for easy navigation."""
import streamlit as st

SITE = "https://portfolio.lean6.org"

_HTML = f"""
<style>
.pf-header {{ display:flex; align-items:center; justify-content:space-between; gap:16px;
  margin:-3.2rem 0 1.6rem; padding:14px 0 16px; border-bottom:1px solid #2A3454; }}
.pf-brand {{ display:flex; align-items:center; gap:10px; text-decoration:none !important;
  color:#F4F6FB !important; font-family:Jost, "Century Gothic", sans-serif; font-weight:600; font-size:1.25rem; }}
.pf-mark {{ width:28px; height:28px; border-radius:7px; display:inline-grid; place-items:center;
  background:linear-gradient(90deg,#3D7BFF,#2EC4B6); color:#081026; font:600 13px "IBM Plex Mono", monospace; }}
.pf-nav {{ display:flex; align-items:center; gap:24px; }}
.pf-nav a {{ color:#B8C4E0 !important; text-decoration:none !important; font-size:15px; }}
.pf-nav a:hover {{ color:#F4F6FB !important; }}
.pf-nav a.pf-btn {{ background:#306BAC; color:#fff !important; padding:7px 16px; border-radius:8px; font-weight:600; }}
.pf-brand {{ white-space:nowrap; }}
@media (max-width: 640px) {{ .pf-nav .pf-hide {{ display:none; }} .pf-nav {{ gap:14px; }} .pf-brand {{ font-size:1.05rem; }} }}
</style>
<div class="pf-header">
  <a class="pf-brand" href="{SITE}/app/lean-waste-analyzer/" target="_blank" rel="noopener"><span class="pf-mark">LW</span>Lean Waste Analyzer</a>
  <nav class="pf-nav">
    <a href="{SITE}/app/lean-waste-analyzer/" target="_blank" rel="noopener">← Back to the app</a>
    <a class="pf-hide" href="{SITE}/projects.html" target="_blank" rel="noopener">Projects</a>
    <a class="pf-hide" href="https://www.linkedin.com/in/topaz-montague/" target="_blank" rel="noopener">LinkedIn</a>
    <a class="pf-btn" href="{SITE}/assets/Topaz-Montague-Resume.pdf" target="_blank" rel="noopener">Resume</a>
  </nav>
</div>
"""


def site_header():
    st.markdown(_HTML, unsafe_allow_html=True)
