"""Native Streamlit views for the bridge catalog, public evidence and AI."""

import csv
from pathlib import Path

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st
from streamlit.components.v1 import iframe

from county_workspace import analysis_export, observed_workspace
from integrations import DISTRICTS, ask_deepseek, provider_link, search_bridges, setting

DATA = Path(__file__).resolve().parent / "data"


@st.cache_data(show_spinner=False)
def read_rows(file):
    with (DATA / file).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def bridge_point_layer(points):
    locations = pd.DataFrame(points).astype({"latitude": float, "longitude": float})
    with st.expander(f"已收录坐标 · {len(locations)} 座", expanded=True):
        st.caption("公开资料 WGS84 参考点。点击点位查看档案，详细底图由高德提供。")
        layer = pdk.Layer(
            "ScatterplotLayer",
            locations,
            id="bridge-centers",
            get_position="[longitude, latitude]",
            get_fill_color=[113, 222, 203, 220],
            get_line_color=[231, 255, 246],
            radius_min_pixels=7,
            radius_max_pixels=14,
            pickable=True,
            auto_highlight=True,
        )
        picked = st.pydeck_chart(
            pdk.Deck(
                layers=[layer], initial_view_state=pdk.ViewState(latitude=26.65, longitude=105.95, zoom=6.7),
                map_style=None, tooltip={"text":"{name}"},
            ),
            height=370, on_select="rerun", selection_mode="single-object", key="bridge_points",
        )
        selected = picked.selection.objects.get("bridge-centers", [])
        name = selected[0]["name"] if selected else None
        if name and name != st.session_state.get("last_bridge_point"):
            st.session_state.chart_bridge = name
        st.session_state.last_bridge_point = name


def bridge_map():
    st.subheader("贵州大桥地图")
    st.caption("高德在线地图与地点搜索。POI 按高德收录及查询范围返回，名录会扩充，覆盖率待交通桥梁台账核验。")
    catalog = read_rows("bridge_catalog.csv")
    by_name = {row["name"]: row for row in catalog}
    points = read_rows("bridge_points.csv")
    point_by_name = {row["name"]: row for row in points}
    engineering_by_name = {row["name"]: row for row in read_rows("bridge_details.csv")}
    connections = {row["bridge"]: row for row in read_rows("bridge_connections.csv")}
    bridge_point_layer(points)
    left, right = st.columns([2, 1])
    with left:
        name = st.selectbox(f"桥梁名录 · {len(catalog)} 座", list(by_name), key="chart_bridge")
    with right:
        region_label = st.selectbox("高德检索区域", list(DISTRICTS))
    district = DISTRICTS[region_label]
    with st.container(border=True):
        record = by_name[name]
        st.markdown(f"**{name}**")
        st.write(record["area"] + (f" · {record['highway']}" if record["highway"] else " · 通道字段待核验"))
        connection = connections.get(name)
        if connection and connection["counties"]:
            st.caption("桥址及通道县域　" + connection["counties"].replace("|", " · "))
        details = engineering_by_name.get(name)
        if details:
            st.write(f"结构为{details['structure']} · 最大主跨 {details['span_m']} 米")
            st.link_button("工程资料", details["engineering_source"])
        point = point_by_name.get(name)
        if point:
            st.caption(f"WGS84 参考坐标　{point['latitude']}°N · {point['longitude']}°E")
            st.link_button("坐标出处", point["coordinate_source"])
            st.link_button("在高德标注桥梁位置", provider_link(
                "https://uri.amap.com/marker",
                position=f"{point['longitude']},{point['latitude']}", name=name,
                coordinate="wgs84", callnative=0,
            ))
        st.link_button("按桥名在高德查看及核对周边", provider_link(
            "https://uri.amap.com/search", keyword=name, view="map", callnative=0,
        ))
        show_area = st.toggle("查看所选区域内的多座大桥", value=True)
        keyword = "大桥" if show_area else name
        iframe(provider_link(
            "https://www.amap.com/ssr/embed/search",
            keyword=keyword, lng="106.7", lat="26.6", platform="pc",
            **({"city": district} if show_area and district != "520000" else {}),
            **({"geoobj": "103.55|24.55|109.65|29.25"} if show_area else {}),
        ), height=510)
    api_key = setting("AMAP_WEB_KEY")
    if not api_key:
        st.caption("高德嵌入地图可用。扩展区域 POI 查询待配置服务端 Web 服务 Key。")
        return
    with st.form("amap_places"):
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
        for start in range(0, len(pois), 10):
            batch = pois[start:start+10]
            with st.expander(f"高德多点图 · 第 {start//10+1} 组（{len(batch)} 座）"):
                st.link_button("在高德查看这组桥梁点位", provider_link(
                    "https://uri.amap.com/marker", markers="|".join(poi["id"] for poi in batch),
                    src="桥见贵州", callnative=0,
                ))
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
    with st.container(border=True):
        st.subheader("这座桥连接哪里")
        st.markdown(" **·** ".join(counties) if counties else "县域归属待核对")
        st.write(case["scope"])
        if opening:
            st.caption(f"通车年　{opening}")
        if case["source"]:
            st.link_button("区位与通道出处", case["source"])
    travel_comparison(bridge)
    st.subheader("县域面板 · 公开年度观测")
    st.caption("选择指标查看桥址及通道沿线县域。GDP 为现价；消费、旅游和居民收入保持来源定义。")
    observations, analysis_data = observed_workspace(DATA / "county_observations.csv", counties)
    if observations.empty:
        st.info("当前桥梁和指标的县域观测尚未收齐，可在上方补充有出处的 CSV。")
        return
    with st.container(border=True):
        county_comparison(observations, counties, opening)
        if observations["year"].nunique() > 1:
            st.line_chart(observations, x="year", y="value", color="county")
        else:
            st.bar_chart(observations, x="county", y="value", color="county")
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
    for index, row in enumerate(read_rows("sources.csv"), 1):
        with st.container(border=True):
            st.markdown(f"**[{index}] {row['title']}**")
            st.write(row["summary"])
            st.link_button("查看原文", row["url"])


def ai_view():
    st.subheader("DeepSeek 资料问答")
    st.caption("仅将你主动提交的问题和系统公开资料发往 DeepSeek。县域文件不发送给 DeepSeek。")
    key = setting("DEEPSEEK_API_KEY")
    if not key:
        st.info("在线问答待配置服务端密钥。下方可使用离线知识库。")
        return
    with st.form("deepseek"):
        question = st.text_area("向 DeepSeek 提问", max_chars=500,
                                placeholder="例如：22 亿元工程造价和旅游综合收入来自哪里？")
        submitted = st.form_submit_button("查询公开资料")
    if submitted and question.strip():
        sources = read_rows("sources.csv")
        context = "\n".join(f"[{i}] {row['title']}：{row['summary']}"
                            for i, row in enumerate(sources, 1))
        try:
            with st.spinner("DeepSeek 正在检索资料"):
                st.session_state.deepseek_answer = ask_deepseek(question.strip(), context, key)
        except (requests.RequestException, ValueError, KeyError, IndexError) as error:
            st.session_state.pop("deepseek_answer", None)
            st.error(str(error) if isinstance(error, ValueError) and not isinstance(error, requests.RequestException)
                     else "DeepSeek 暂时无法响应，请稍后再试。")
    if answer := st.session_state.get("deepseek_answer"):
        st.write(answer)
        with st.expander("资料编号与原文链接"):
            for i, row in enumerate(read_rows("sources.csv"), 1):
                st.link_button(f"[{i}] {row['title']}", row["url"])
