"""Streamlit navigation for the local bridge data visualizations."""

from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html

from public_views import ai_view, bridge_map, county_evidence, evidence_library

ROOT = Path(__file__).resolve().parent
PAGES = {
    "首页总览": (3, 820),
    "桥梁图鉴": (0, 820),
    "通道地图": (1, 740),
    "经济账本": (2, 900),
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
        </style>
        </html>""",
    )


def render_page(index: int, height: int) -> None:
    document = load_visualizations().replace(
        "</html>",
        f"<script>openView({index});</script></html>",
    )
    html(document, height=height, scrolling=True, tab_index=0)


st.set_page_config(page_title="桥见贵州——从山地通达性到县域内需", layout="wide")
st.sidebar.title("桥见贵州")
section = st.sidebar.radio("系统导航", tuple(PAGES))
st.sidebar.caption("贵州高校统计信息可视化大赛 · 内需扩容提质发展成果")

if section == "首页总览":
    st.title("桥见贵州——从山地通达性到县域内需")
    st.caption("贵州高校统计信息可视化大赛 · 内需扩容提质发展成果")
    for column, (value, label) in zip(
        st.columns(3),
        [("6 座", "桥梁档案"), ("1,420 米", "花江峡谷大桥主跨"), ("24 条", "离线问答")],
        strict=True,
    ):
        column.metric(label, value, border=True)
else:
    st.title(section)

native_views = {
    "通道地图": bridge_map,
    "经济账本": county_evidence,
    "桥梁问答": ai_view,
    "数据与结论": evidence_library,
}
if section in native_views:
    native_views[section]()

code, viewport_height = PAGES[section]
render_page(code, viewport_height)
