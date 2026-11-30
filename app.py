"""Streamlit navigation for the local bridge data visualizations."""

from base64 import b64encode
from pathlib import Path
import re

import streamlit as st
from streamlit.components.v1 import html

from public_views import ai_view, amap_config_script, bridge_map, bridge_timeline, county_evidence, evidence_library, read_rows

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
    for stylesheet in ("atlas.css", "bridge-location.css", "study-findings.css"):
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


st.set_page_config(page_title=TITLE, layout="wide", initial_sidebar_state="collapsed")

 
# Independent welcome screen; internal navigation is rendered only after entry.
if not st.session_state.get("entered_system", False):
    background = b64encode((ROOT / "static" / "qiao-landing-background.png").read_bytes()).decode("ascii")
    st.html("""
    <style>
    .stApp:has(.qiao-welcome) [data-testid="stMain"] {background:#101e25;overflow:auto}
    .stApp:has(.qiao-welcome) [data-testid="stHeader"] {display:none}
    .stApp:has(.qiao-welcome) [data-testid="stMainBlockContainer"] {padding:0;max-width:none;width:100%;min-height:100dvh}
    .stApp:has(.qiao-welcome) [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap:0}
    .qiao-welcome {position:relative;min-height:100dvh;display:flex;flex-direction:column;align-items:center;text-align:center;color:#fff;isolation:isolate;background:#101e25}
    .qiao-welcome img {position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:-2}
    .qiao-welcome::before {content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,rgba(9,24,32,.55),transparent 34%,transparent 56%,rgba(9,24,32,.75))}
    .qiao-welcome h1 {font-size:clamp(1.65rem,3.2vw,3.5rem);line-height:1.2;margin:0;padding:0;color:white;font-weight:750;text-shadow:0 2px 12px #142832}
    .qiao-intro {padding:clamp(1.6rem,5vh,3.2rem) 1rem 0;max-width:95%}
    .qiao-intro p {font-size:clamp(.85rem,1.15vw,1.2rem);line-height:1.7;margin:.45rem 0;color:#f3f8fa;text-shadow:0 2px 6px #10242d}
    .qiao-stats {margin-top:auto;margin-bottom:clamp(6rem,15vh,9rem);display:grid;grid-template-columns:repeat(3,1fr);width:min(85%,44rem);text-shadow:0 2px 8px #10242d}
    .qiao-stats div+div {border-left:1px solid #ffffff55}
    .qiao-stats strong {display:block;font-size:clamp(1.8rem,3.4vw,3.5rem);font-weight:500;line-height:1.15}
    .qiao-stats small {font-size:clamp(.7rem,1vw,1rem)}
    .qiao-stats span {display:block;font-size:clamp(.72rem,1vw,1rem);margin-top:.6rem}
    .st-key-enter_landing {position:fixed;bottom:clamp(1rem,4vh,2.5rem);left:50%;transform:translateX(-50%);width:min(80vw,24rem);z-index:20}
    .st-key-enter_landing button {width:100%;min-height:3.2rem;background:#16343dee;color:#fff;border:1px solid #80c9cf;border-radius:10px;font-size:1.15rem}
    .st-key-enter_landing button:hover {background:#24535d;color:white;border-color:#b1f1ed}
    </style>
    <div class="qiao-welcome">
      <img alt="" src="data:image/png;base64,__BACKGROUND__">
      <div class="qiao-intro">
        <h1>桥见贵州——从山地通达性到县域内需</h1>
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
        st.session_state.section = "桥梁图鉴"
    with st.container(key="enter_landing"):
        st.button("探索桥梁结构 →", on_click=enter_system, key="enter_system", width="stretch")
    st.stop()

st.html("""
<style>
[data-testid="stMainBlockContainer"] {
    width:100%;max-width:none;padding:3.1rem clamp(.65rem,2vw,2rem) 1.2rem
}
[data-testid="stButtonGroup"] {
    width:100%;padding:.35rem;background:#13262e;border:1px solid #34535a;border-radius:14px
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
    background:#8be0cd;color:#0b3033;border-color:#8be0cd
}
.home-lead {
    max-width:62rem;color:#c5d9d7;font-size:clamp(.76rem,1.18vw,1rem);
    line-height:1.5;margin:0;
}
.home-lead strong {color:#a4ecdc;margin-right:.55em}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#36545c;border-radius:14px}
.st-key-county_radar [data-testid="stVegaLiteChart"] {max-width:440px;margin-inline:auto}
.section-lead {color:#b8d0d0;line-height:1.75;max-width:62rem;margin:.15rem 0 1.25rem}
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
    position:sticky;top:0;z-index:40;background:#101e25;padding:.35rem 0 .45rem;
}
.stApp:has(.module-screen) [data-testid="stHeader"] {background:transparent;pointer-events:none}
.stApp:has(.module-screen) [data-testid="stToolbar"] {pointer-events:auto}
.stApp:has(.module-screen) .stElementContainer:has(.module-screen) {display:none}
[data-testid="stMain"] {scroll-padding-top:6.5rem}
.county-jumps {display:flex;flex-wrap:wrap;gap:.45rem .75rem}
.county-jumps a {
    border:1px solid #42676d;border-radius:999px;padding:.3rem .78rem;color:#a4ecdc;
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
    background:#1b3a43;color:#e3f6ef;font-weight:650;
}
.st-key-module_advance button:hover,.st-key-module_advance button:focus-visible {
    background:#a1e7d6;color:#123036;border-color:#a1e7d6;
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
if st.session_state.section == "首页总览":
    with st.container(key="home_intro"):
        st.html('<span class="home-screen" aria-hidden="true"></span>')
        st.title(TITLE)
else:
    st.html('<span class="module-screen" aria-hidden="true"></span>')
with st.container(key="site_nav"):
    section = st.segmented_control("系统导航", list(PAGES), key="section", required=True,
                                   selection_mode="single", label_visibility="collapsed", width="stretch")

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
    bridge_timeline(
        read_rows("bridge_catalog.csv"),
        {row["name"]: row for row in read_rows("bridge_points.csv")},
        {row["bridge"]: row for row in read_rows("bridge_connections.csv")},
        {row["name"]: row for row in read_rows("bridge_details.csv")},
        {row["bridge"]: row for row in read_rows("travel_comparisons.csv")},
        home=True,
    )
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
