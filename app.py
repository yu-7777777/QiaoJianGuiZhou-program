"""Streamlit navigation for the local bridge data visualizations."""

from base64 import b64encode
from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html



TITLE = "桥见贵州——从山地通达性到县域内需"
ECONOMY = "桥通县域"
EVIDENCE = "数据来源与发现"

ROOT = Path(__file__).resolve().parent
PAGES = {
    "首页总览": None,
    "桥梁图鉴": (0, 820),
    "通道地图": None,
    ECONOMY: None,
    "桥梁问答": (4, 520),
    EVIDENCE: None,
}


def asset_revision():
    assets = [ROOT / "index.html", ROOT / "huajiang-reference.jpg", *sorted(ROOT.glob("*.css"))]
    assets.extend(sorted(ROOT.glob("*.js")))
    return tuple(asset.stat().st_mtime_ns for asset in assets)


@st.cache_data(show_spinner=False)
def load_visualizations(revision: tuple[int, ...]) -> str:
    """Inline bundled assets so the component needs no separate static server."""
    document = (ROOT / "index.html").read_text(encoding="utf-8")

    def inline_script(match: re.Match[str]) -> str:
        if match[1] in {"echarts.min.js", "economy.js"}:
            return ""
        source = (ROOT / match[1]).read_text(encoding="utf-8")
        safe_source = re.sub(r"</script", lambda item: r"<\/" + item[0][2:], source,
                             flags=re.IGNORECASE)
        return f"<script>{safe_source}</script>"

    document = re.sub(
        r"""<script src=["']([\w.-]+\.js)["']></script>""",
        inline_script,
        document,
    )
    document = document.replace('"static/bridge-photos/', '"app/static/bridge-photos/')
    reference = b64encode((ROOT / "huajiang-reference.jpg").read_bytes()).decode("ascii")
    document = document.replace('src="huajiang-reference.jpg"', f'src="data:image/jpeg;base64,{reference}"')
    for stylesheet in ("atlas.css", "bridge-location.css", "study-findings.css", "exhibit.css"):
        css = (ROOT / stylesheet).read_text(encoding="utf-8")
        document = document.replace(f'<link rel="stylesheet" href="{stylesheet}">', f"<style>{css}</style>")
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
    points = {row["name"]: row for row in read_rows("bridge_points.csv")}
    document = load_visualizations(asset_revision()).replace(
        "</html>",
        amap_config_script(points) + f"<script>openView({index});</script></html>",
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
    if not home:
        layout = (ROOT / "page-layout.js").read_text(encoding="utf-8")
        document = document.replace("</html>", f"<style>html{{overflow:clip}}</style><script>{layout}</script></html>")
    html(document, height=height, scrolling=False, tab_index=0)


st.set_page_config(page_title=TITLE, layout="wide", initial_sidebar_state="expanded")

 
# Independent welcome screen; internal navigation is rendered only after entry.
if not st.session_state.get("entered_system", False):
    wordmark = b64encode((ROOT / "static" / "bridge-wordmark.svg").read_bytes()).decode("ascii")
    st.html("""
    <style>
    .stApp:has(.qiao-welcome) :is([data-testid="stHeader"],[data-testid="stSidebar"]){display:none}
    .stApp:has(.qiao-welcome) [data-testid="stMain"]{background:#f1f3ee}
    .stApp:has(.qiao-welcome) [data-testid="stMainBlockContainer"]{max-width:none;padding:6px;width:100%}
    .st-key-cover{box-sizing:border-box;min-height:calc(100svh - 12px);border-radius:6px;
      padding:clamp(52px,12vh,120px) 6.8vw 60px;
      background:linear-gradient(90deg,#09292fed 0%,#102e36bd 36%,#102d3638 74%),url("app/static/backdrops/huajiang-reference.jpg") center 30%/cover}
    .qiao-welcome{color:#fff}.qiao-welcome small{font:600 clamp(14px,1.5vw,19px)/1.6 "Songti SC",SimSun,serif;letter-spacing:.16em}
    .qiao-welcome{display:grid;align-content:space-between;min-height:55svh}
    .qiao-welcome h1{margin:0;padding:0;line-height:1}
    .qiao-welcome .wordmark{display:block;width:min(52vw,730px);height:auto;filter:drop-shadow(0 3px 8px #08232980)}
    .qiao-welcome p{color:#fff;font-size:clamp(21px,2.2vw,32px);margin:0;letter-spacing:.04em}
    .st-key-cover_actions{margin-top:clamp(12px,3vh,35px)}
    @media(max-width:680px){.qiao-welcome .wordmark{width:84vw}.qiao-welcome{min-height:51svh}
      .st-key-cover{padding:8svh 6vw 42px;background-position:62% center}}
    .st-key-cover_actions button{border-radius:40px;padding:9px 21px;min-height:50px;background:#f7eac5;color:#12383c;border:1px solid #f7eac5}
    .st-key-cover_actions button p{font-size:clamp(16px,1.55vw,23px);font-weight:700}
    .st-key-cover_actions .st-key-enter_county button{color:white;background:#153a40;border-color:#b3d2cc}
    .st-key-cover_actions .st-key-enter_county button p:before{content:"关岭 ━ 贞丰";display:block;color:#ffda94;font:600 13px/1.4 sans-serif;letter-spacing:.12em}
    .st-key-cover_actions button:hover{box-shadow:0 0 0 2px #ffda94}
    </style>""")
    def enter_system(section):
        st.session_state.entered_system = True
        st.session_state.section = section

    with st.container(key="cover"):
        st.html('<div class="qiao-welcome"><small>贵州山地交通　·　花江峡谷大桥</small>'
                f'<h1 class="qiao-brand"><img class="wordmark" alt="桥见贵州" src="data:image/svg+xml;base64,{wordmark}"></h1>' 
                '<p>从山地通达性到县域内需</p></div>')
        with st.container(key="cover_actions", horizontal=True, vertical_alignment="center"):
            st.button("探索六座大桥", on_click=enter_system, args=("桥梁图鉴",), key="enter_system")
            st.button("打开桥通县域", on_click=enter_system, args=(ECONOMY,), key="enter_county")
    st.stop()

from bridge_public_views import ai_view, amap_config_script, bridge_map, bridge_timeline, county_evidence, evidence_library, read_rows, open_bridge_view

st.html("""
<style>
.stApp, [data-testid="stMain"] {background:linear-gradient(145deg,#101E2B,#142B3B);color:#EDF8FF}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#172F40,#101E2B)}
[data-testid="stVerticalBlockBorderWrapper"] {background:#172F40;border:1px solid #36596D;border-radius:14px}
[data-testid="stMetric"] {background:linear-gradient(145deg,#244657,#172F40)}
[data-testid="stMetricValue"] {color:#65DCEB}
[data-testid="stSidebar"] label:has(input:checked) {border-left:3px solid #65DCEB;color:#EDF8FF}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3 {color:#EDF8FF}
[data-testid="stMain"] button[kind="secondary"] {background:#244657;color:#EDF8FF;border-color:#527F94}
[data-testid="stMain"] button[kind="secondary"]:hover {border-color:#65DCEB;color:#65DCEB}

[data-testid="stMainBlockContainer"] {
    width:100%;max-width:none;padding:3.1rem clamp(.65rem,2vw,2rem) 1.2rem
}
[data-testid="stButtonGroup"] {
    width:100%;padding:.35rem;background:#172F40;border:1px solid #34535a;border-radius:14px
}
[data-testid="stButtonGroup"] [role="radiogroup"] {
    display:grid;grid-template-columns:repeat(6,minmax(0,1fr));width:100%;gap:.25rem;
}
[data-testid="stButtonGroup"] button {
    justify-content:center;border:1px solid transparent;border-radius:9px!important;
    font-weight:600;white-space:nowrap;letter-spacing:.025em
}
@media(max-width:640px) {
    [data-testid="stButtonGroup"] [role="radiogroup"] {grid-template-columns:repeat(3,minmax(0,1fr))}
}

[data-testid="stButtonGroup"] button[aria-checked="true"] {
    background:#65DCEB;color:#0b3033;border-color:#65DCEB
}
.home-lead {
    max-width:62rem;color:#D6E8F2;font-size:clamp(.76rem,1.18vw,1rem);
    line-height:1.5;margin:0;
}
.home-lead strong {color:#65DCEB;margin-right:.55em}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#36545c;border-radius:14px}
.st-key-county_radar [data-testid="stVegaLiteChart"] {max-width:440px;margin-inline:auto}
.section-lead {color:#B9D1E1;line-height:1.75;max-width:62rem;margin:.15rem 0 1.25rem}
.contest-track {
    color:#a5ebdd;font-size:clamp(.76rem,1.2vw,.96rem);line-height:1.6;
    display:flex;flex-wrap:wrap;column-gap:.5em;margin:0;
}
.contest-track span + span::before {content:"·";margin-right:.5em}
.st-key-home_intro {gap:.28rem}
.st-key-home_intro, .st-key-home_intro [data-testid="stHtml"] {overflow:visible}
.stApp:has(.module-screen) [data-testid="stMainBlockContainer"] {
    padding-top:3rem;
}
.stApp:has(.module-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
    > :is(.st-key-site_nav,:has(.st-key-site_nav)) {
    position:sticky;top:0;z-index:40;background:#101E2B;padding:.35rem 0 .45rem;
}
.stApp:has(.module-screen) [data-testid="stHeader"] {background:transparent;pointer-events:none}
.stApp:has(.module-screen) [data-testid="stToolbar"] {pointer-events:auto}
.stApp:has(.module-screen) .stElementContainer:has(.module-screen) {display:none}
[data-testid="stMain"] {scroll-padding-top:6.5rem}
.county-jumps {display:flex;flex-wrap:wrap;gap:.45rem .75rem}
.county-jumps a {
    border:1px solid #42676d;border-radius:999px;padding:.3rem .78rem;color:#65DCEB;
    text-decoration:none;font-size:.875rem;
}
.county-jumps a:is(:hover,:focus-visible) {background:#25464f;color:#e5fcf4}
@media(max-width:550px) {
    [data-testid="stMain"] {scroll-padding-top:8.5rem}
    [data-testid="stButtonGroup"] button {padding-inline:.25rem;font-size:.82rem}
}

.st-key-module_advance {width:min(100%,35rem);margin:0 auto}
.st-key-module_advance button {
    width:100%;min-height:3rem;border-radius:12px;border-color:#527f83;
    background:#244657;color:#EDF8FF;font-weight:650;
}
.st-key-module_advance button:hover,.st-key-module_advance button:focus-visible {
    background:#65DCEB;color:#123036;border-color:#65DCEB;
}
.stApp:has(.home-screen) .st-key-module_advance button {min-height:2.35rem}
@media(max-width:760px) {
    .contest-track {font-size:.76rem}
}
.stApp:has(.home-screen) [data-testid="stHeader"] {background:transparent;pointer-events:none}
.stApp:has(.home-screen) [data-testid="stMain"] {height:100dvh;overflow:hidden}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] {
    width:100%;max-width:none;height:100%;padding:clamp(2.1rem,5.1vh,3.05rem) clamp(.7rem,2.8vw,3rem) clamp(.6rem,2vh,1.2rem);
}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {
    height:100%;gap:clamp(.3rem,1.3vh,1rem);
}
.stApp:has(.home-screen) [data-testid="stHeading"] h1 {
    font-size:clamp(1.55rem,3.1vw,3.4rem);line-height:1.13;letter-spacing:-.045em;padding:.05em 0;
}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
    > :not(:has(iframe[title="st.iframe"])) {flex-shrink:0}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
    > :has(iframe[title="st.iframe"]) {flex:1 1 0;min-height:0}
.stApp:has(.home-screen) iframe[title="st.iframe"] {height:100%!important;display:block}
@media(max-width:550px){
    .stApp:has(.home-screen) [data-testid="stButtonGroup"]{padding:.12rem}
    .stApp:has(.home-screen) [data-testid="stButtonGroup"] button{font-size:.78rem;min-height:1.72rem}
}

 .stElementContainer:has(.home-screen) {display:none}
.stApp:has(.home-screen) [data-testid="stMain"] {overflow:auto}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] {height:auto;min-height:100dvh}
.stApp:has(.home-screen) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {height:auto}
.stApp:has(.home-screen) iframe[title="st.iframe"] {height: max(420px, calc(100dvh - 13rem))!important}
</style>
""")
if st.session_state.get("section") not in PAGES:
    st.session_state.section = "首页总览"
st.html("""<style>
[data-testid="stSidebar"] {background:#172F40;border-right:1px solid #36596D}
[data-testid="stSidebar"] [role="radiogroup"] {gap:.55rem}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:.55rem .4rem;border-radius:8px}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#244657}
[data-testid="stMetric"] {background:#244657;border:1px solid #36596D;border-radius:10px;padding:1rem}
[data-testid="stMetricValue"] {color:#65DCEB}
</style>""")

with st.sidebar:
    st.title("桥见贵州")
    st.caption("从山地通达性到县域内需")
    section = st.radio("系统导航", list(PAGES), key="section", label_visibility="collapsed")
st.html('<span class="module-screen" aria-hidden="true"></span>')
module_assets = {"首页总览":"qiao-mountain-city.png","桥梁图鉴":"qiao-bridge-design.png","通道地图":"qiao-transport-map.png",ECONOMY:"qiao-rural-bridge.png","桥梁问答":"qiao-ai-technology.png",EVIDENCE:"qiao-data-analysis.png"}
module_background = "app/static/backdrops/" + Path(module_assets[section]).stem + ".jpg"
st.html("""
<style>
.stApp:has(.module-screen) [data-testid="stMain"]{background: linear-gradient(180deg,rgba(15,65,100,.25),rgba(215,242,255,.20)),url("__MODULE_IMAGE__") center center/cover fixed,#d9eff9!important;color:#103e60}
.stApp:has(.module-screen) [data-testid="stMainBlockContainer"]{padding:1.8rem 1.6rem 1rem}
.stApp:has(.module-screen) [data-testid="stSidebar"]{background:linear-gradient(155deg,#154e73,#277ca4 65%,#164f76)!important;border-right:1px solid #a0eaff}
.stApp:has(.module-screen) [data-testid="stSidebar"] h1{font-family:SimSun,serif;color:#fff4d8;font-size:2.5rem}
.stApp:has(.module-screen) [data-testid="stSidebar"] [role="radiogroup"]{width:100%;gap:.6rem}
.stApp:has(.module-screen) [data-testid="stSidebar"] label{width:100%;box-sizing:border-box;color:white!important;font-size:1.15rem;font-weight:700;padding:.8rem .6rem;border-radius:10px}
.stApp:has(.module-screen) [data-testid="stSidebar"] label p{font-size:1.15rem;color:white}
.stApp:has(.module-screen) [data-testid="stSidebar"] label:has(input:checked){background:linear-gradient(110deg,#169dc8,#236d92);border:1px solid #a4f5ff;box-shadow:0 0 10px #4ce5ff}
.stApp:has(.module-screen) [data-testid="stMain"] :is(h1,h2,h3,p,label){color:#103e60!important}
.stApp:has(.module-screen) [data-testid="stMain"] h1{font-family:SimSun,serif;font-size:2.7rem}
.stApp:has(.module-screen) [data-testid="stMain"] :is([data-testid="stVerticalBlockBorderWrapper"],[data-testid="stMetric"],[data-testid="stVerticalBlock"][style*="border"],[data-testid="stVerticalBlockBorderWrapper"] > div){background:linear-gradient(145deg,#f5fcff,#d5edf9)!important;border-radius:16px;color:#103e60}
.stApp:has(.module-screen) [data-testid="stMetric"]{padding:1rem;border:2px solid #fff;box-shadow:0 0 9px #67d9ef,0 4px 12px #103d6622}
.stApp:has(.module-screen) [data-testid="stMetricValue"]{color:#007cab!important;font-weight:800}
.stApp:has(.module-screen) [data-testid="stMain"] :is(button,[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="textarea"],input,textarea){background:#eaf7ff!important;color:#103e60!important;border-color:#8fc9e0!important}
.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stVegaLiteChart"]{background:#eaf7ff;border-radius:12px;padding:.5rem}

.stApp:has(.module-screen) [data-testid="stMain"] h1{color:white!important;text-shadow:0 2px 6px #164e73}
.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stVerticalBlock"][style*="border"],.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(145deg,#f7fdff,#cceafa)!important;border:2px solid #e9fcff!important;box-shadow:0 0 12px #54d8f088;padding:1rem}
.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stMetric"]{background:linear-gradient(145deg,#f3fcff,#c2e9f8)!important}
.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stVegaLiteChart"]{background:#eaf7ff!important}
.stApp:has(.module-screen) [data-testid="stMain"] [data-baseweb="select"] *{color:#103e60!important}
.qiao-path{display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.qiao-path span{flex:1;min-width:110px;text-align:center;padding:14px 8px;background:linear-gradient(120deg,#e9fbff,#9edff5);border:1px solid white;border-radius:8px;font-weight:800;color:#073b60}
.qiao-path b{color:#159bc3;font-size:1.5rem}

.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stMainBlockContainer"]{background:rgba(244,250,248,.52);width:calc(100% - clamp(16px,4vw,80px));max-width:1800px;margin:clamp(8px,1.5vw,24px) auto;padding:clamp(1rem,2.5vw,2.5rem);border-radius:16px}
.stApp:has(.module-screen) [data-testid="stMain"] :is(p,label,summary,textarea,input,.stCaptionContainer p){font-size:clamp(17px,1.1vw,20px)!important;line-height:1.55;color:#183945!important}
.stApp:has(.module-screen) [data-testid="stMain"] :is(textarea,input)::placeholder{color:#455e69!important;opacity:1}
.stApp:has(.module-screen) [data-testid="stMain"] .study-findings :is(p,h2,h3,h4,small,span){color:#edf7f7!important}
.stApp:has(.module-screen) [data-testid="stMain"] a[data-testid="stBaseLinkButton-secondary"]{background:#edf6f4;color:#123d44!important}
.stApp:has(.module-screen) [data-testid="stSidebar"] p{color:#fff!important}
.time-track{height:22px;border-radius:3px;background:repeating-linear-gradient(90deg,#3c6c72 0 calc(8.333% - 2px),#e3eeeb calc(8.333% - 2px) 8.333%);margin:.75rem 0}.time-track i{display:block;height:100%;background:#ba591c}
.change-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px}.change-cards article{background:#eef6f1;border-top:3px solid #40786d;padding:18px;color:#163f3c}.change-cards strong{display:block;font:700 32px Georgia}.change-cards svg{display:block;width:100%;height:90px}.change-cards span{font-size:16px}.density-viewport{overflow-x:auto;background:#f6faf9;padding:12px 0;border-radius:8px}.density-viewport img{display:block;width:100%;min-width:1060px;max-width:1420px;height:auto;margin:auto}.stApp:has(.module-screen) [data-testid="stMain"] [data-testid="stExpander"]:has(.density-viewport) summary{background:#e2eeeb!important;color:#173d41!important}.source-distribution{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:12px 0}.source-distribution section{background:#eff6f2;color:#193e3a;padding:14px;border-top:3px solid #427967}.source-distribution section div{display:flex;gap:4px;flex-wrap:wrap;align-content:flex-start;margin:12px 0;min-height:38px}.source-distribution i{height:10px;width:10px;background:#357b6c;border-radius:2px}.source-distribution small{font-size:15px}.ride-replay{display:grid;gap:12px;background:#f5faf7;padding:18px;color:#143c42}.ride-replay section{padding:6px 12px}.ride-track{height:6px;background:#cbdad5;margin:14px 0;border-radius:3px}.ride-track i{position:relative;display:block;height:100%;border-radius:3px}.ride-track i:after{content:"";position:absolute;right:-6px;top:-4px;width:14px;height:14px;border-radius:50%;background:inherit}.ride-replay strong{float:right}.arrival-board,.visit-ledger{padding:18px;background:#f4f8f5;color:#193f42;border-top:3px solid #477f75}.arrival-board>div{display:grid;grid-template-columns:1fr auto 1fr;gap:12px;align-items:center;border-bottom:1px solid #c1d3cb;padding:12px 0}.arrival-board b{font:600 clamp(22px,2.6vw,38px) monospace}.arrival-board em{text-align:right;font-style:normal}.visit-ledger section{margin-bottom:14px}.visit-tiles{display:grid;grid-template-columns:repeat(18,1fr);gap:3px;margin-top:6px}.visit-tiles i{height:9px;background:linear-gradient(to right,#286e65 var(--fill),#dde7e3 var(--fill))}.visit-ledger small,.arrival-board small{font-size:15px}
.journey-ledger{padding:18px;background:#f2f7f4;color:#153d43}

.stApp:has(.module-screen) [data-testid="stMain"] :is([data-testid="stCaptionContainer"],.stCaptionContainer,.section-lead){opacity:1;color:#243f4b!important}
.stApp:has(.module-screen) [data-testid="stMain"] :is(.stCaptionContainer,[data-testid="stCaptionContainer"]) p{color:#243f4b!important;opacity:1}
.stApp:has(.module-screen) [data-testid="stMain"] :is(.stMarkdown a,.stCaptionContainer a,.section-lead a){color:#07526a!important;text-decoration:underline;text-underline-offset:.17em}
.stApp:has(.module-screen) [data-testid="stMain"] .study-findings a{color:#abf2e4!important}
.stApp:has(.module-screen) [data-testid="stMain"] :is([data-testid="stForm"],[data-testid="stExpander"]){background:rgba(249,253,252,.94);border-radius:12px}
</style>
""".replace("__MODULE_IMAGE__", module_background))


if st.session_state.get("displayed_section") != section:
    st.session_state.displayed_section = section
    st.session_state.navigation_revision = st.session_state.get("navigation_revision", 0) + 1
revision = st.session_state.navigation_revision
st.html(f"""<script>
(() => {{
  const revision = {revision};
  if (window.qiaoNavigationRevision === revision) return;
  window.qiaoNavigationRevision = revision;
  requestAnimationFrame(() => {{
    document.querySelector('[data-testid="stMain"]')?.scrollTo({{top:0,behavior:'instant'}});
    window.scrollTo({{top:0,behavior:'instant'}});
  }});
}})();
</script>""", unsafe_allow_javascript=True)

if section == "首页总览":
    st.title("贵州内需发展总览")
    st.html('<p style="color:white;font-weight:700;text-shadow:0 1px 4px #164e70">基础设施 · 交通通达性 · 县域经济 · 民生发展</p>')
    observations = read_rows("county_observations.csv")
    travel = next(row for row in read_rows("travel_comparisons.csv") if row["bridge"] == "花江峡谷大桥")
    def observation(indicator, year):
        return next((float(row["value"]) for row in observations if row["county"] == "贞丰县" and row["year"] == str(year) and row["indicator"] == indicator), None)
    cards = st.columns(4)
    cards[0].metric("花江峡谷跨谷车程", f"{travel['before_minutes']} → {travel['after_minutes']} 分钟")
    cards[1].metric("贞丰县旅游总收入 · 2025", f"{observation('旅游总收入', 2025):,.2f} 亿元")
    cards[2].metric("接待游客", f"{observation('接待游客', 2025):,.2f} 万人次" if observation('接待游客', 2025) is not None else "暂无数据")
    cards[3].metric("农村居民收入", f"{observation('农村常住居民人均可支配收入', 2025):,.0f} 元")
    with st.container(border=True):
        st.subheader("从交通基础设施到内需发展的研究逻辑")
        st.html('<div class="qiao-path"><span>桥梁建设</span><b>→</b><span>通达性改善</span><b>→</b><span>要素流动加速</span><b>→</b><span>消费与投资提升</span><b>→</b><span>居民增收</span></div>')
        st.caption("研究机制示意，不代表已识别的因果效应。")
    import pandas as pd
    left, right = st.columns([1.35, 1])
    with left:
        with st.container(border=True):
            st.subheader("县域经济发展趋势")
            indicator = st.selectbox("统计指标", ["地区生产总值（现价）", "接待游客", "农村常住居民人均可支配收入", "社会消费品零售总额同比"])
            rows = [row for row in observations if row["county"] == "贞丰县" and row["indicator"] == indicator]
            frame = pd.DataFrame({"年份": [row["year"] for row in rows], rows[0]["unit"]: [float(row["value"]) for row in rows]})
            import altair as alt
            unit = rows[0]["unit"]
            base = alt.Chart(frame).encode(x=alt.X("年份:O", axis=alt.Axis(labelAngle=0)), y=alt.Y(f"{unit}:Q", scale=alt.Scale(zero=False)), tooltip=["年份",unit])
            chart = (base.mark_area(color="#69cde9", opacity=.23) + base.mark_line(color="#079ac7", point=True, strokeWidth=3) + base.mark_text(dy=-13,color="#164e73").encode(text=alt.Text(f"{unit}:Q",format=".2f"))).properties(height=245).configure(background="#eaf7ff").configure_axis(labelColor="#164e73",titleColor="#164e73",gridColor="#c4dfed").configure_view(stroke=None)
            st.altair_chart(chart,theme=None,width="stretch")
    with right:
        with st.container(border=True):
            st.subheader("贞丰县旅游收入 · 亿元")
            import altair as alt
            base = alt.Chart(pd.DataFrame({"年份": ["2024", "2025"], "亿元": [observation("旅游总收入", 2024), observation("旅游总收入", 2025)]})).encode(x=alt.X("年份:O",axis=alt.Axis(labelAngle=0)),y="亿元:Q",tooltip=["年份","亿元"])
            chart = (base.mark_bar(cornerRadiusEnd=8).encode(color=alt.Color("年份:N",scale=alt.Scale(range=["#27b5d7","#e4b65f"]),legend=None)) + base.mark_text(dy=-12,color="#164e73").encode(text=alt.Text("亿元:Q",format=".2f"))).properties(height=245).configure(background="#eaf7ff").configure_axis(labelColor="#164e73",titleColor="#164e73",gridColor="#c4dfed").configure_view(stroke=None)
            st.altair_chart(chart,theme=None,width="stretch")
    with st.container(border=True):
        st.subheader("典型案例与研究发现")
        c1, c2, c3 = st.columns(3)
        c1.markdown("**交通改善**")
        c1.write("花江峡谷跨谷车程由约120分钟缩短至约2分钟。")
        c2.markdown("**消费潜力**")
        c2.write("贞丰县旅游总收入由42亿元增至45.26亿元。")
        c3.markdown("**居民增收**")
        c3.write("贞丰县农村居民人均可支配收入由14990元增至15814元。")
        st.caption("县域年度变化不等于桥梁建设的因果效应。")
        st.link_button("通车报道", travel["url"])
        st.link_button("县域统计公报资料", next(row["url"] for row in observations if row["county"] == "贞丰县" and row["year"] == "2025"))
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

if section == "桥梁图鉴":
    open_bridge_view()


def go_to_next(target):
    st.session_state.section = target


pages = list(PAGES)
next_page = pages[(pages.index(section) + 1) % len(pages)]
NEXT_LABELS = {
    "桥梁图鉴": "探索桥梁结构 →",
    "通道地图": "沿地图看桥 →",
    ECONOMY: "对照县域数据 →",
    "桥梁问答": "问一问贵州的桥 →",
    EVIDENCE: "查阅数据与发现 →",
    "首页总览": "返回总览 ↑",
}
with st.container(key="module_advance"):
    st.button(NEXT_LABELS[next_page], on_click=go_to_next, args=(next_page,),
              type="secondary", key="advance", width="stretch")

if section in native_views:
    st.html("""<script>
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const candidates = [
    '.st-key-county_travel', '.st-key-county_radar', '.st-key-county_charts', '.st-key-channel_map',
    '.findings-grid section', '.st-key-module_advance'
  ];
  const observer = new IntersectionObserver(entries => {
    for (const {target,isIntersecting} of entries) {
      if (!isIntersecting) continue;
      target.animate([{opacity:.45,transform:'translateY(12px)'},{opacity:1,transform:'translateY(0)'}],
                     {duration:440,easing:'ease-out'});
      observer.unobserve(target);
    }
  }, {threshold:.1});
  document.querySelectorAll(candidates.join(',')).forEach(card => {
    if (card.dataset.revealObserved) return;
    card.dataset.revealObserved = 'true';
    observer.observe(card);
  });
})();
</script>""", unsafe_allow_javascript=True)
