"""Native Streamlit views for the bridge catalog, public evidence and AI."""

import csv
import json
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
import streamlit as st
from streamlit.components.v1 import html

from county_workspace import analysis_export, observed_workspace
from integrations import DISTRICTS, ask_deepseek, provider_link, search_bridges, search_public_sources, setting

DATA = Path(__file__).resolve().parent / "data"


def read_rows(file):
    path = DATA / file
    return read_csv(path, path.stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def read_csv(path, modified_at):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def amap_config_script(points):
    key = str(setting("AMAP_JSAPI_KEY")).strip()
    host = str(setting("AMAP_SERVICE_HOST")).strip()
    address = urlparse(host)
    if not key or address.scheme != "https" or not address.hostname or not address.path.endswith("/_AMapService"):
        return ""
    config = {
        "key": key,
        "serviceHost": host,
        "coordinates": {name: {"latitude": float(point["latitude"]), "longitude": float(point["longitude"])}
                        for name, point in points.items()},
    }
    return "<script>window.bridgeAmapConfig=" + json.dumps(config).replace("<", r"\u003c") + ";</script>"


def bridge_timeline(catalog, points, connections, engineering, comparisons):
    label_sides = {
        "北盘江第一桥": "right", "花江峡谷大桥": "left", "关兴公路北盘江大桥": "down",
        "六广河大桥": "down", "息黔高速六广河特大桥": "left",
        "金烽乌江大桥": "up", "乌江江界河大桥": "left", "平塘特大桥": "right",
        "六枝特大桥": "up", "牂牁江特大桥": "left", "阿志河大桥": "down",
        "乌蒙山特大桥": "up", "白水河特大桥": "up", "峰林特大桥": "left",

    }
    center = {"lng": "106.7", "lat": "26.6", "platform": "pc", "src": "qiaojian-guizhou"}
    embed_endpoint = "https://www.amap.com/ssr/embed/search"
    entries = []
    for record in catalog:
        name = record["name"]
        connection = connections.get(name, {})
        details = engineering.get(name)
        comparison = comparisons.get(name)
        point = points.get(name)
        entry = {
            **record,
            "year": int(connection["opening"]) if connection.get("opening") else None,
            "labelSide": label_sides.get(name, "right"),
            "counties": connection.get("counties", "").replace("|", "、"),
            "scope": connection.get("scope", ""),
            "engineering": f"{details['structure']} · 主跨 {details['span_m']} 米" if details else "",
            "engineeringSource": details["engineering_source"] if details else "",
            "record": connection.get("source", ""),
            "travel": (f"{comparison['journey']} · 约 {comparison['before_minutes']} → "
                       f"{comparison['after_minutes']} 分钟（通车报道口径）") if comparison else "",
            "embed": provider_link(embed_endpoint, keyword=name, **center),
        }
        if point:
            entry.update(
                latitude=float(point["latitude"]), longitude=float(point["longitude"]),
                coordinate_source=point["coordinate_source"],
                prefectures=point["prefectures"].split("|"),
            )
        entries.append(entry)
    if not any(entry["year"] and "latitude" in entry for entry in entries):
        st.info("地图暂无同时具有坐标和通车年份的记录。")
        return
    template = (DATA.parent / "bridge-timeline.html").read_text(encoding="utf-8")
    payload = json.dumps({
        "bridges": entries,
        "prefectures": json.loads((DATA / "guizhou_prefectures.json").read_text(encoding="utf-8")),
        "overview": provider_link(embed_endpoint, keyword="大桥", city="520000",
                                  geoobj="103.55|24.55|109.65|29.25", **center),
    }, ensure_ascii=False).replace("<", r"\u003c")
    root = DATA.parent
    style = (root / "bridge-location.css").read_text(encoding="utf-8")
    script = (root / "bridge-location.js").read_text(encoding="utf-8")
    template = template.replace('<link rel="stylesheet" href="bridge-location.css">', f"<style>{style}</style>")
    template = template.replace('<script src="bridge-location.js"></script>',
                                amap_config_script(points) + f"<script>{script}</script>")
    with st.container(key="channel_map"):
        html(template.replace("__BRIDGE_DATA__", payload), height=557, scrolling=True, tab_index=0)


def bridge_map():
    st.caption("播放年份看桥梁如何逐年入列，点名称直接查区位和结构。切换高德可浏览周边道路和更多桥梁。")
    catalog = read_rows("bridge_catalog.csv")
    points = {row["name"]: row for row in read_rows("bridge_points.csv")}
    engineering = {row["name"]: row for row in read_rows("bridge_details.csv")}
    connections = {row["bridge"]: row for row in read_rows("bridge_connections.csv")}
    comparisons = {row["bridge"]: row for row in read_rows("travel_comparisons.csv")}
    bridge_timeline(catalog, points, connections, engineering, comparisons)
    api_key = setting("AMAP_WEB_KEY")
    if not api_key:
        return
    with st.form("amap_places"):
        region_label = st.selectbox("高德检索区域", list(DISTRICTS))
        district = DISTRICTS[region_label]
        keyword = st.text_input("检索更多桥梁并查看地址", "大桥", max_chars=50)
        pages = st.selectbox("每市州查询页数", [1, 2, 3], help="每页最多返回 25 条；搜索可能只返回部分桥梁。")
        submitted = st.form_submit_button("查询高德 POI")
    if submitted and keyword.strip():
        with st.spinner("正在查询高德地点"):
            st.session_state.bridge_pois = search_bridges(keyword.strip(), district, api_key, pages)
    if "bridge_pois" in st.session_state:
        pois, warnings = st.session_state.bridge_pois
        if warnings:
            st.warning("部分查询未完成。高德返回状态：" + "、".join(warnings))
        if not pois:
            st.info("本次查询未返回带坐标的桥梁。")
            return
        st.caption(f"本次检索返回 {len(pois)} 个高德桥梁地点。可点表中任一行打开详情。")
        table = pd.DataFrame(pois)
        selection = st.dataframe(
            table, column_order=["name", "city", "district", "location"], hide_index=True,
            column_config={"name": "桥梁", "city": "城市", "district": "区县", "location": "高德坐标"},
            on_select="rerun", selection_mode="single-row", key="poi_rows",
        )
        selected = st.selectbox(
            "桥梁详情", pois,
            index=selection.selection.rows[0] if selection.selection.rows and selection.selection.rows[0] < len(pois) else 0,
            format_func=lambda poi: f"{poi['name']} · {poi['city']} {poi['district']}",
        )
        st.markdown(f"**{selected['name']}**")
        st.caption("位置坐标（GCJ-02） "+selected["location"])
        address = selected["address"]
        st.write(address if isinstance(address, str) and address else "高德未提供详细地址。")
        st.link_button("查看高德坐标标注", provider_link(
            "https://uri.amap.com/marker", position=selected["location"],
            name=selected["name"], coordinate="gaode", callnative=0,
        ))


def travel_comparison(bridge):
    comparisons = {row["bridge"]: row for row in read_rows("travel_comparisons.csv")}
    with st.container(border=True):
        st.subheader("通车前后 · 通达性")
        record = comparisons.get(bridge)
        if not record:
            st.caption("该桥的同路段通车前后车程尚未收录。")
            return
        before, after = (int(record[field]) for field in ("before_minutes", "after_minutes"))
        old, new, saving = st.columns(3)
        old.metric("通车前", f"约 {before} 分钟")
        new.metric("通车后", f"约 {after} 分钟")
        saving.metric("单程用时变化", f"少约 {before-after} 分钟")
        st.caption(f"{record['journey']}。数值采用同一报道的口径，跨谷路段和高速全通道分别解读。")
        st.link_button(record["source_name"], record["url"])


def county_comparison(observations, counties, opening):
    if not opening:
        st.caption("该桥通车年尚待核对，先展示公开年度观测。")
        return
    rows = []
    for name in counties:
        data = observations[observations["county"] == name]
        before = data[data["year"] < opening]
        after = data[data["year"] > opening]
        during = data[data["year"] == opening]
        rows.append({
            "县域": name,
            "最近通车前年份": observation_label(before.iloc[-1]) if not before.empty else "待收录",
            "通车当年": observation_label(during.iloc[-1]) if not during.empty else "待收录",
            "最早通车后年份": observation_label(after.iloc[0]) if not after.empty else "待收录",
        })
    st.dataframe(rows, hide_index=True)
    st.caption("同一指标，按来源年份摘录。通车当年单独列示。前后年度可能相隔多年，变化仅作描述。")


def observation_label(row):
    return f"{row['year']} 年 · {row['value']:,.2f} {row['unit']}"


def county_evidence():
    cases = {row["bridge"]: row for row in read_rows("bridge_connections.csv")}
    bridge = st.selectbox("选择要观察的桥梁", list(cases),
                          index=list(cases).index(st.session_state.chart_bridge)
                          if st.session_state.get("chart_bridge") in cases else 0)
    case = cases[bridge]
    counties = case["counties"].split("|") if case["counties"] else []
    opening = int(case["opening"]) if case["opening"] else None
    corridor, travel = st.columns([1, 1.45])
    with corridor, st.container(border=True, height="stretch"):
        st.subheader("这座桥连接哪里")
        st.markdown(" **·** ".join(counties) if counties else "县域归属待核对")
        st.write(case["scope"])
        if opening:
            st.caption(f"通车年　{opening}")
        if case["source"]:
            st.link_button("区位与通道出处", case["source"])
    with travel:
        travel_comparison(bridge)
    st.subheader("县域面板 · 公开年度观测")
    st.caption("选择指标查看桥址及通道沿线县域。GDP 为现价；消费、旅游和居民收入保持来源定义。")
    observations, analysis_data = observed_workspace(DATA / "county_observations.csv", counties)
    if observations.empty:
        st.info("当前桥梁和指标的县域观测尚未收齐，可在上方补充有出处的 CSV。")
        return
    with st.container(border=True):
        if observations["year"].nunique() > 1:
            st.line_chart(observations, x="year", y="value", color="county")
        else:
            st.bar_chart(observations, x="county", y="value", color="county")
        county_comparison(observations, counties, opening)
        with st.expander("每条数据的来源与口径"):
            st.dataframe(observations, hide_index=True, column_config={
                "county": "县域", "year": st.column_config.NumberColumn("年份", format="%d"),
                "indicator": "指标", "value": "数值", "unit": "单位",
                "publication": "资料名称", "url": st.column_config.LinkColumn("原始出处"),
            })
        st.download_button("导出当前县域观测", observations.to_csv(index=False).encode("utf-8-sig"),
                           "县域公开观测.csv", "text/csv")
    analysis_export(analysis_data, opening)


def evidence_library():
    root = DATA.parent
    document = (root / "index.html").read_text(encoding="utf-8")
    findings = document.split("<!-- study-findings:start -->", 1)[1].split("<!-- study-findings:end -->", 1)[0]
    styles = (root / "study-findings.css").read_text(encoding="utf-8")
    st.html(f"<style>{styles}</style>{findings}")
    with st.expander("公开资料与核验记录"):
        for index, row in enumerate(read_rows("sources.csv"), 1):
            with st.container(border=True):
                st.markdown(f"**[{index}] {row['title']}**")
                st.write(row["summary"])
                st.link_button("查看原文", row["url"])
    source_section = document.split('<section id="sources"', 1)[1].split("</section></main>", 1)[0]
    notes = source_section.partition("<details>")[2]
    st.html("<details>" + notes)


def ai_view():
    st.subheader("DeepSeek 资料问答")
    st.caption("提交的问题与公开资料会发送给 DeepSeek。县域上传文件仅用于当前会话分析。")
    key = setting("DEEPSEEK_API_KEY")
    if not key:
        st.info("在线问答待配置服务端密钥。下方可查离线知识库。")
        return
    search_key = setting("BRAVE_SEARCH_API_KEY")
    with st.form("deepseek"):
        question = st.text_area("向 DeepSeek 提问", max_chars=300,
                                placeholder="例如，花江峡谷大桥通车后，公开报道记录了哪些变化？")
        include_web = st.checkbox("同时检索公开网页", disabled=not search_key,
                                  help="会把本次问题发送给网页搜索服务。需要配置 BRAVE_SEARCH_API_KEY。")
        submitted = st.form_submit_button("查资料")
    if submitted and question.strip():
        sources = read_rows("sources.csv")
        if include_web and search_key:
            try:
                with st.spinner("正在查找公开网页"):
                    sources += search_public_sources(question.strip(), search_key)
            except (requests.RequestException, ValueError):
                st.warning("网页检索暂时不可用，本次使用系统收录资料。")
        context = "\n".join(f"[{i}] {row['title']}：{row['summary']}"
                            for i, row in enumerate(sources, 1))
        try:
            with st.spinner("DeepSeek 正在整理资料"):
                answer = ask_deepseek(question.strip(), context, key)
            st.session_state.deepseek_result = (answer, sources)
        except (requests.RequestException, ValueError, KeyError, IndexError) as error:
            st.session_state.pop("deepseek_result", None)
            st.error(str(error) if isinstance(error, ValueError) and not isinstance(error, requests.RequestException)
                     else "DeepSeek 暂时无法响应，请稍后再试。")
    if result := st.session_state.get("deepseek_result"):
        answer, sources = result
        st.write(answer)
        with st.expander("资料编号与原文链接"):
            for i, row in enumerate(sources, 1):
                st.link_button(f"[{i}] {row['title']}", row["url"])
