"""Streamlit navigation for the local bridge data visualizations."""

from base64 import b64encode
from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html

from public_views import ai_view, bridge_map, county_evidence, evidence_library, read_rows

TITLE = "桥见贵州——从山地通达性到县域内需"
ECONOMY = "桥通县域"
PURPOSE = "作品导读"
EVIDENCE = "数据来源与发现"

ROOT = Path(__file__).resolve().parent
PAGES = {
    "首页总览": (3, 820),
    PURPOSE: None,
    "桥梁图鉴": (0, 820),
    "通道地图": None,
    ECONOMY: (2, 900),
    "桥梁问答": (4, 520),
    EVIDENCE: (5, 700),
}


def asset_revision():
    assets = [ROOT / "index.html", ROOT / "atlas.css", ROOT / "huajiang-reference.jpg"]
    assets.extend(sorted(ROOT.glob("*.js")))
    return tuple(asset.stat().st_mtime_ns for asset in assets)


@st.cache_data(show_spinner=False)
def load_visualizations(revision: tuple[int, ...]) -> str:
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
    reference = b64encode((ROOT / "huajiang-reference.jpg").read_bytes()).decode("ascii")
    document = document.replace('src="huajiang-reference.jpg"', f'src="data:image/jpeg;base64,{reference}"')
    css = (ROOT / "atlas.css").read_text(encoding="utf-8")
    document = document.replace('<link rel="stylesheet" href="atlas.css">', f"<style>{css}</style>")
    return document.replace(
        "</html>",
        """<style>
        body {min-height:0}
        header, footer {display:none}
        main {width:100%;max-width:none;padding:0 2px 16px}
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
    document = load_visualizations(asset_revision()).replace(
        "</html>",
        f"<script>openView({index});</script></html>",
    )
    if home:
        document = document.replace("<main>", '<main class="home-visual">', 1)
        document = document.replace(
            '<div id="heroDock"></div>',
            f"""<div id="heroDock"></div><div class="home-specs">
            <div><strong>{len(read_rows("bridge_catalog.csv"))} 座</strong><span>桥梁名录</span></div>
            <div><strong>1,420 米</strong><span>花江峡谷大桥主跨</span></div>
            <div><strong>{len(read_rows("county_observations.csv"))} 条</strong><span>县域公开观测</span></div>
            </div>""",
            1,
        )
    html(document, height=height, scrolling=not home, tab_index=0)


st.set_page_config(page_title=TITLE, layout="wide", initial_sidebar_state="collapsed")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {
    width:100%;max-width:none;padding:3.1rem clamp(.65rem,2vw,2rem) 1.2rem
}
[data-testid="stButtonGroup"] {
    padding:.30rem .38rem;background:#142a32;border:1px solid #34535a;border-radius:12px
}
[data-testid="stButtonGroup"] button {
    font-weight:600;white-space:nowrap;letter-spacing:.025em
}
[data-testid="stButtonGroup"] button[aria-pressed="true"] {
    background:#8be0cd;color:#0b3033;border-color:#8be0cd
}
.home-lead {color:#bed3d2;font-size:clamp(.79rem,1.27vw,1rem);line-height:1.45;margin:0}
.purpose-card {
    min-height:min(54vh,32rem);display:grid;align-content:center;gap:clamp(1rem,3vw,2rem);
    background:radial-gradient(ellipse at 85% 30%,#265760 0,transparent 52%),#152c34;
    border:1px solid #40636c;border-radius:18px;padding:clamp(1.25rem,5vw,5rem);
}
.purpose-card h2 {
    font-family:"Noto Serif CJK SC","Songti SC",serif;font-weight:650;
    font-size:clamp(2.2rem,5.3vw,5.4rem);letter-spacing:-.04em;line-height:1.12;padding:0
}
.purpose-card p {max-width:47rem;color:#d0e4df;font-size:clamp(1rem,1.4vw,1.23rem);margin:0;line-height:1.8}
.purpose-card strong {color:#a4ecdc}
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
    .stApp:has(.home-screen) [data-testid="stButtonGroup"] button{font-size:.78rem;min-height:1.72rem}
}

</style>
""")
st.html('<p class="contest-track">贵州高校统计信息可视化大赛 · 内需扩容提质发展成果</p>')
st.title(TITLE)
if "section" not in st.session_state:
    st.session_state.section = "首页总览"
section = st.segmented_control("系统导航", list(PAGES), key="section",
                               selection_mode="single", label_visibility="collapsed") or "首页总览"

if section == "首页总览":
    st.html('<span class="home-screen" aria-hidden="true"></span>')
    st.html('<p class="home-lead">一座桥让两岸更近。路变短之后，沿线县的出行、消费和就业发生了什么变化？</p>')
elif section == PURPOSE:
    st.html("""
    <article class="purpose-card">
      <h2>越过峡谷之后</h2>
      <p>北盘江把两岸隔成一段漫长的山路。花江峡谷大桥通车后，按公开报道的跨谷路段口径，约两小时的车程缩短到了约两分钟。<strong>这段省下的时间，会怎样改变县城和乡镇的一天？</strong></p>
      <p>《桥见贵州》从一座桥的结构和建设出发，沿着它接通的道路追踪出行、物流、旅游消费和居民收入。我们把桥址、通车时间和县域公开统计放在一起，看看基础设施投资如何改变人的出行选择，又是否给沿线带来新的消费与就业机会。</p>
    </article>
    """)
elif section == ECONOMY:
    st.header("桥通县域 · 内需效应观察")
    st.html('<p class="section-lead">以桥梁为单位追踪两岸及通道沿线。先比较同一路段的出行时间，再对照各县在通车前后的消费、旅游和收入。图表标明数据出处，并区分已观察到的变化和待检验的影响。</p>')
else:
    st.header(section)

native_views = {"通道地图": bridge_map, ECONOMY: county_evidence,
                "桥梁问答": ai_view, EVIDENCE: evidence_library}
if section in native_views:
    native_views[section]()

if page := PAGES[section]:
    render_page(*page)


def go_to_next(target):
    st.session_state.section = target


pages = list(PAGES)
next_page = pages[(pages.index(section) + 1) % len(pages)]
_, advance = st.columns([1, 1], vertical_alignment="center")
with advance:
    with st.container(horizontal=True, horizontal_alignment="right"):
        st.button("返回首页 ↗" if next_page == pages[0] else f"下一模块 · {next_page} →",
                  on_click=go_to_next, args=(next_page,), type="secondary", key="advance")
