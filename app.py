"""Streamlit navigation for the local bridge data visualizations."""

from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html

from public_views import ai_view, bridge_map, county_evidence, evidence_library

TITLE = "桥见贵州——从山地通达性到县域内需"
ECONOMY = "桥通县域"

ROOT = Path(__file__).resolve().parent
PAGES = {
    "首页总览": (3, 820),
    "桥梁图鉴": (0, 820),
    "通道地图": (1, 740),
    ECONOMY: (2, 900),
    "桥梁问答": (4, 520),
    "数据与结论": (5, 700),
}


@st.cache_data(show_spinner=False)
def load_visualizations() -> str:
    """Inline bundled assets so the component needs no separate static server."""
    document = (ROOT / "index.html").read_text(encoding="utf-8")

    def inline_script(match: re.Match[str]) -> str:
        source = (ROOT / match[1]).read_text(encoding="utf-8")
        safe_source = re.sub(r"</script", lambda item: r"<\/" + item[0][2:], source,
                             flags=re.IGNORECASE)
        return f"<script>{safe_source}</script>"

    document = re.sub(
        r"""<script src=["']([\w.-]+\.js)["']></script>""",
        inline_script,
        document,
    )
    css = (ROOT / "atlas.css").read_text(encoding="utf-8")
    document = document.replace('<link rel="stylesheet" href="atlas.css">', f"<style>{css}</style>")
    return document.replace(
        "</html>",
        """<style>
        body {min-height:0}
        header, footer {display:none}
        main {padding:0 14px 16px}
        .dashboard {padding-top:20px}
        .dashboard .moduleGrid, .heroCopy [data-view], .heroCopy h1 {display:none}
        </style>
        </html>""",
    )


def render_page(index: int, height: int) -> None:
    document = load_visualizations().replace(
        "</html>",
        f"<script>openView({index});</script></html>",
    )
    html(document, height=height, scrolling=True, tab_index=0)


st.set_page_config(page_title=TITLE, layout="wide", initial_sidebar_state="collapsed")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {max-width:84rem;padding-top:3.1rem}
[data-testid="stSegmentedControl"] {padding:.5rem .6rem;background:#142a32;border:1px solid #284b53;border-radius:14px}
[data-testid="stSegmentedControl"] button {font-weight:600}
.section-lead {color:#b8d0d0;line-height:1.75;max-width:62rem;margin:.15rem 0 1.25rem}
.contest-track {color:#8de2d2;font-size:.92rem;letter-spacing:.07em;margin:0}
</style>
""")
st.html('<p class="contest-track">贵州高校统计信息可视化大赛 · 内需扩容提质发展成果</p>')
st.title(TITLE)
section = st.segmented_control("系统导航", list(PAGES), default="首页总览",
                               selection_mode="single", label_visibility="collapsed") or "首页总览"

if section == "首页总览":
    st.markdown("从一座桥的结构与通行改善出发，对照沿线县域的消费、旅游与居民收入数据。")
    for column, (value, label) in zip(
        st.columns(3),
        [("23 座", "桥梁名录"), ("1,420 米", "花江峡谷大桥主跨"), ("24 条", "离线问答")],
        strict=True,
    ):
        column.metric(label, value, border=True)
elif section == ECONOMY:
    st.header("桥通县域 · 内需效应观察")
    st.html('<p class="section-lead">以桥梁为单位追踪两岸及通道沿线。先比较同一路段的通行成本，再看县域消费、旅游和收入的年度变化。公开报道能回答哪些路程缩短，统计面板则帮助判断哪些变化值得进一步检验。</p>')
else:
    st.header(section)

native_views = {"通道地图": bridge_map, ECONOMY: county_evidence,
                "桥梁问答": ai_view, "数据与结论": evidence_library}
if section in native_views:
    native_views[section]()

code, viewport_height = PAGES[section]
render_page(code, viewport_height)
