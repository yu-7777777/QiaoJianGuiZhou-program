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
        .home-visual {width:100%;height:100dvh;max-width:none;padding:0}
        .home-visual #overview {height:100%;display:grid;grid-template: minmax(0,1fr) auto / minmax(0,1fr);gap:0;padding:0;align-items:stretch}
        .home-visual .heroCopy {display:none}
        .home-visual #heroDock,.home-visual .frame {height:100%;min-height:0}
        .home-visual .dashboard #hero,.home-visual .dashboard #scene {height:100%}
        .home-visual .frame {border-radius:18px 18px 0 0}
        .home-specs {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid #43626a;border-top:0;border-radius:0 0 18px 18px;background:#142a32}
        .home-specs div {display:flex;align-items:baseline;justify-content:center;gap:.8rem;padding:clamp(.4rem,1.6vh,1.05rem)}
        .home-specs div + div {border-left:1px solid #43626a}
        .home-specs strong {font-size:clamp(1rem,2vw,1.8rem);color:#9eedde;letter-spacing:-.02em}
        .home-specs span {font-size:clamp(.72rem,1.2vw,.95rem)}
        @media(max-width:620px){
          .home-specs div {flex-direction:column;gap:0;align-items:center;text-align:center}
          .home-visual .frame .caption {top:10px;left:13px}
          .home-visual .frame .caption h2{font-size:22px}
        }
        </style>
        </html>""",
    )


def render_page(index: int, height: int) -> None:
    home = index == 3
    document = load_visualizations().replace(
        "</html>",
        f"<script>openView({index});</script></html>",
    )
    if home:
        document = document.replace("<main>", '<main class="home-visual">', 1)
        document = document.replace(
            '<div id="heroDock"></div>',
            """<div id="heroDock"></div><div class="home-specs">
            <div><strong>23 座</strong><span>桥梁名录</span></div>
            <div><strong>1,420 米</strong><span>花江峡谷大桥主跨</span></div>
            <div><strong>60 条</strong><span>县域公开观测</span></div>
            </div>""",
            1,
        )
    html(document, height=height, scrolling=not home, tab_index=0)


st.set_page_config(page_title=TITLE, layout="wide", initial_sidebar_state="collapsed")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {max-width:84rem;padding-top:3.1rem}
[data-testid="stButtonGroup"] {padding:.5rem .6rem;background:#142a32;border:1px solid #284b53;border-radius:14px}
[data-testid="stButtonGroup"] button {font-weight:600}
.section-lead {color:#b8d0d0;line-height:1.75;max-width:62rem;margin:.15rem 0 1.25rem}
.contest-track {color:#8de2d2;font-size:.83rem;letter-spacing:.09em;margin:0}
.stApp:has(.home-screen) [data-testid="stHeader"] {background:transparent;pointer-events:none}
.stApp:has(.home-screen) [data-testid="stMain"] {height:100dvh;overflow:hidden}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] {
    width:100%;max-width:none;height:100%;padding:clamp(.6rem,2.3vh,1.6rem) clamp(.7rem,2.8vw,3rem);
}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {
    height:100%;gap:clamp(.3rem,1.3vh,1rem);
}
.stApp:has(.home-screen) [data-testid="stHeading"] h1 {
    font-size:clamp(1.55rem,3.1vw,3.4rem);line-height:1.13;letter-spacing:-.045em;padding:.05em 0;
}
.stApp:has(.home-screen) .stElementContainer:has(.home-screen) {display:none}
.stApp:has(.home-screen) .stElementContainer:has(iframe[title="st.iframe"]) {flex:1 1 0;min-height:0}
.stApp:has(.home-screen) iframe[title="st.iframe"] {height:100%!important;display:block}
@media(max-width:550px){
    .stApp:has(.home-screen) [data-testid="stButtonGroup"]{padding:.12rem}
    .stApp:has(.home-screen) [data-testid="stButtonGroup"] button{font-size:.82rem;min-height:2rem}
}

</style>
""")
st.html('<p class="contest-track">贵州高校统计信息可视化大赛 · 内需扩容提质发展成果</p>')
st.title(TITLE)
section = st.segmented_control("系统导航", list(PAGES), default="首页总览",
                               selection_mode="single", label_visibility="collapsed") or "首页总览"

if section == "首页总览":
    st.html('<span class="home-screen" aria-hidden="true"></span>')
elif section == ECONOMY:
    st.header("桥通县域 · 内需效应观察")
    st.html('<p class="section-lead">以桥梁为单位追踪两岸及通道沿线。先比较同一路段的通行成本，再看县域消费、旅游和收入的年度变化。公开报道能回答哪些路程缩短，统计面板则帮助判断哪些变化值得进一步检验。</p>')
else:
    st.header(section)

native_views = {"通道地图": bridge_map, ECONOMY: county_evidence,
                "桥梁问答": ai_view, "数据与结论": evidence_library}
if section in native_views:
    native_views[section]()

if section != "通道地图":
    code, viewport_height = PAGES[section]
    render_page(code, viewport_height)
