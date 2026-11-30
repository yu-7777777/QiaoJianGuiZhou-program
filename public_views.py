"""Native Streamlit views for the bridge catalog, public evidence and AI."""

import csv
import json
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
import streamlit as st
from streamlit.components.v1 import html

from county_report import make_report
from county_workspace import analysis_export, imported_observations, parse_observations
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


def travel_comparison(record):
    with st.container(border=True, height="stretch"):
        st.subheader("通车前后 · 通达性")
        before, after = (int(record[field]) for field in ("before_minutes", "after_minutes"))
        old, new, saving = st.columns(3)
        old.metric("通车前", f"约 {before} 分钟")
        new.metric("通车后", f"约 {after} 分钟")
        saving.metric("单程用时变化", f"少约 {before-after} 分钟")
        st.caption(f"{record['journey']}。数值采用同一报道的口径。")
        st.link_button(record["source_name"], record["url"])


def county_comparison(observations, opening):
    if not opening:
        return
    rows = []
    for county, data in observations.groupby("county"):
        before = data[data["year"] < opening]
        after = data[data["year"] > opening]
        if before.empty or after.empty:
            continue
        old, new = before.iloc[-1], after.iloc[0]
        rows.append({
            "县域": county,
            "最近通车前年份": f"{old['year']} 年 · {old['value']:,.2f} {old['unit']}",
            "最早通车后年份": f"{new['year']} 年 · {new['value']:,.2f} {new['unit']}",
        })
    if rows:
        st.dataframe(rows, hide_index=True)
        st.caption("按同一指标的实际发布年份对比。通车当年仍列在年度图中，跨年度变化作描述性解读。")


def county_evidence():
    system = "使用系统数据"
    source = st.radio("数据来源", [system, "上传 CSV"], horizontal=True)
    if source == system:
        frame = parse_observations(DATA / "county_observations.csv")
    else:
        frame = imported_observations()
        if frame is None:
            return
    counties = set(frame["county"])
    comparisons = {row["bridge"]: row for row in read_rows("travel_comparisons.csv")}
    cases = {row["bridge"]: row for row in read_rows("bridge_connections.csv")
             if counties.intersection(row["counties"].split("|")) or row["bridge"] in comparisons}
    options = ["跨县比较", *cases]
    bridge = st.selectbox("桥梁或比较范围", options, index=1 if source == system and cases else 0,
                          key=f"county_bridge_{source}")
    case = cases.get(bridge)
    related = case["counties"].split("|") if case else []
    opening = int(case["opening"]) if case and case["opening"] else None
    record = comparisons.get(bridge)
    if case:
        columns = st.columns([1, 1.4]) if record else [st.container()]
        with columns[0], st.container(border=True, height="stretch"):
            st.subheader("关联县域")
            st.write(case["scope"])
            if opening:
                st.caption(f"通车年　{opening}")
            if case["source"]:
                st.link_button("区位与通道出处", case["source"])
        if record:
            with columns[1]:
                travel_comparison(record)
    elif source != system:
        with st.expander("按通车年分析"):
            if st.checkbox("使用自定义通车年"):
                opening = st.number_input("通车年", 1900, 2199, 2025, step=1)

    focus = frame[frame["county"].isin(related)] if case else frame
    if focus.empty:
        return
    st.subheader("县域数据分析")
    st.caption("按同一指标和单位查看已发布年份，点击报告可保存当前选择。")
    key = f"county_{source}_{bridge}"
    indicators = st.columns(2)
    with indicators[0]:
        indicator = st.selectbox("统计指标", sorted(focus["indicator"].unique()), key=f"{key}_indicator")
    with indicators[1]:
        options = sorted(focus.loc[focus["indicator"] == indicator, "unit"].unique())
        unit = st.selectbox("单位", options, key=f"{key}_{indicator}_unit") if len(options)>1 else options[0]
    matching = frame[(frame["indicator"] == indicator) & (frame["unit"] == unit)]
    key = f"{key}_{indicator}_{unit}"
    all_counties = sorted(matching["county"].unique())
    selection = st.multiselect("展示县域", all_counties,
                               default=[county for county in all_counties if not case or county in related],
                               key=f"{key}_counties")
    current = matching[matching["county"].isin(selection)].sort_values(["county", "year"])
    if current.empty:
        return
    years = sorted(current["year"].unique())
    if len(years) > 1:
        first, last = st.select_slider("观测年份", years, value=(years[0], years[-1]), key=f"{key}_{selection}_years")
        current = current[current["year"].between(first, last)]
    st.caption(f"{indicator} · {unit} · {len(current)} 条实际观测")
    with st.container(border=True):
        if current["year"].nunique() > 1:
            st.line_chart(current, x="year", y="value", color="county", x_label="年份", y_label=unit)
        else:
            st.bar_chart(current, x="county", y="value", color="county", y_label=unit)
        county_comparison(current, opening)
        with st.expander("观测与原始出处"):
            st.dataframe(current, hide_index=True, column_config={
                "county": "县域", "year": st.column_config.NumberColumn("年份", format="%d"),
                "indicator": "指标", "value": "数值", "unit": "单位",
                "publication": "资料名称", "url": st.column_config.LinkColumn("原始出处"),
            })
    effects, cohort = analysis_export(matching, opening, key)
    pdf, csv = st.columns(2)
    with pdf:
        st.download_button("下载分析报告（PDF）",
                           lambda: make_report(current, source, bridge if case else None, opening,
                                               effects, cohort, record),
                           "桥见贵州-县域数据分析报告.pdf", "application/pdf", on_click="ignore")
    with csv:
        st.download_button("下载当前观测 CSV", current.to_csv(index=False).encode("utf-8-sig"),
                           "县域公开观测.csv", "text/csv", on_click="ignore")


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
        st.info("本次线上部署尚未启用 DeepSeek。可先使用下方离线知识库。")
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
