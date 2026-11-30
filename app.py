"""Streamlit navigation for the local bridge data visualizations."""

from base64 import b64encode
from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html

from public_views import ai_view, amap_config_script, bridge_map, bridge_timeline, county_evidence, evidence_library, read_rows, open_bridge_view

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
    background = b64encode((ROOT / "huajiang-reference.jpg").read_bytes()).decode("ascii")
    st.html("""
    <style>
    .stApp:has(.qiao-welcome) [data-testid="stMain"] {background:#101e25;overflow:auto}
    .stApp:has(.qiao-welcome) [data-testid="stHeader"], .stApp:has(.qiao-welcome) [data-testid="stSidebar"] {display:none}
    .stApp:has(.qiao-welcome) [data-testid="stMainBlockContainer"] {padding:0;max-width:none;width:100%;min-height:100dvh}
    .stApp:has(.qiao-welcome) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap:0}
    .qiao-welcome {position:relative;min-height:100dvh;display:flex;flex-direction:column;align-items:center;text-align:center;color:#fff;isolation:isolate;background:#101e25}
    .qiao-welcome img {position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2}
    .qiao-welcome::before {content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,rgba(9,24,32,.55),transparent 34%,transparent 56%,rgba(9,24,32,.75))}
    .qiao-welcome .qiao-motion {position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:0;pointer-events:none;overflow:hidden}
    .qiao-intro,.qiao-stats {position:relative;z-index:1}
    @media(prefers-reduced-motion:reduce){.qiao-welcome .qiao-motion{display:none}}
    .qiao-welcome h1 {font-family:"Noto Serif SC","Noto Serif CJK SC","Source Han Serif SC","Songti SC","STSong","SimSun",serif;font-size:clamp(.85rem,3.3vw,3.8rem);white-space:nowrap;line-height:1.12;margin:0;padding:0;color:#fff;font-weight:900;letter-spacing:.045em;text-shadow:0 2px 4px #10242d,0 4px 16px #10242d}
    .qiao-brand {display:block;font-size:1.22em;letter-spacing:.14em}
    .qiao-subtitle {display:block;font-size:.57em;letter-spacing:.06em;margin-top:.3em}
    .st-key-enter_landing button p {font-size:1.35rem;font-weight:750;line-height:1.3}
    @media(max-height:650px){.qiao-brand{font-size:1em}.qiao-intro p{font-size:clamp(.85rem,1.35vw,1.2rem)}}
    .qiao-intro {padding:clamp(.55rem,2vh,1.35rem) 1rem 0;max-width:95%}
    .qiao-intro p {font-size:clamp(1rem,1.55vw,1.65rem);font-weight:700;line-height:1.5;margin:.45rem 0;color:#fff;text-shadow:0 2px 4px #10242d,0 0 12px #10242d}
    .qiao-stats {margin-top:auto;margin-bottom:clamp(6rem,15vh,9rem);display:grid;grid-template-columns:repeat(3,1fr);width:min(85%,44rem);text-shadow:0 2px 8px #10242d}
    .qiao-stats div+div {border-left:1px solid #ffffff55}
    .qiao-stats strong {display:block;font-size:clamp(2rem,3.8vw,4rem);font-weight:800;line-height:1.15;color:#b9f4ff;text-shadow:0 2px 6px #10242d,0 0 12px #10242d}
    .qiao-stats small {font-size:clamp(.9rem,1.3vw,1.3rem);font-weight:700}
    .qiao-stats span {display:block;font-size:clamp(.9rem,1.3vw,1.3rem);font-weight:700;color:#fff;margin-top:.6rem;text-shadow:0 2px 5px #10242d,0 0 9px #10242d}
    .st-key-enter_landing {position:fixed;bottom:clamp(1rem,4vh,2.5rem);left:50%;transform:translateX(-50%);width:min(80vw,calc(24rem - 4cm));z-index:20}
    .st-key-enter_landing button {width:100%;min-height:3.2rem;background:#16343dee;color:#fff;border:1px solid #80c9cf;border-radius:10px;font-size:1.35rem;font-weight:750}
    .st-key-enter_landing button:hover {background:#24535d;color:white;border-color:#b1f1ed}
    </style>
    <div class="qiao-welcome">
      <img alt="" src="data:image/jpeg;base64,__BACKGROUND__">
      
      <div class="qiao-intro">
        <h1><span class="qiao-brand">桥见贵州</span><span class="qiao-subtitle">从山地通达性到县域内需</span></h1><svg width="220" height="30" viewBox="0 0 220 30" aria-hidden="true"><path d="M0 24H220M0 24L40 3Q110 38 180 3L220 24M40 1V28M180 1V28M66 13V24M92 19V24M128 19V24M154 13V24" fill="none" stroke="#ffe1a2" stroke-width="2"/></svg>
        <p>3.2 万座公路桥，世界前 100 座高桥近半。</p>
        <p>但桥的价值不在高度，而在它如何改变一个县的可达性、要素流向与发展机会。</p>
      </div>
      <div class="qiao-stats">
        <div><strong>625<small> 米</small></strong><span>世界第一高桥</span></div>
        <div><strong>3.2<small> 万座</small></strong><span>全省公路桥梁</span></div>
        <div><strong>近半</strong><span>世界前 100 座高桥</span></div>
      </div>
    </div>
    """.replace("__BACKGROUND__", background))
    def enter_system():
        st.session_state.entered_system = True
        st.session_state.section = "首页总览"
    with st.container(key="enter_landing"):
        st.button("探索桥梁结构 →", on_click=enter_system, key="enter_system", width="stretch")
    st.stop()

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
module_image = ROOT / "static" / module_assets[section]
module_background = b64encode(module_image.read_bytes()).decode("ascii") if module_image.is_file() else ""
st.html("""
<style>
.stApp:has(.module-screen) [data-testid="stMain"]{background: linear-gradient(180deg,rgba(15,65,100,.25),rgba(215,242,255,.20)),url("data:image/png;base64,__MODULE_IMAGE__") center center/cover fixed,#d9eff9!important;color:#103e60}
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
