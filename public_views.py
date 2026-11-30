"""Native Streamlit views for the bridge catalog, public evidence and AI."""

import csv
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from streamlit.components.v1 import iframe

from integrations import DISTRICTS, ask_deepseek, provider_link, search_bridges, setting

DATA = Path(__file__).resolve().parent / "data"


@st.cache_data(show_spinner=False)
def read_rows(file):
    with (DATA / file).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def bridge_map():
    st.subheader("贵州大桥地图")
    st.caption("高德在线地图与地点搜索。POI 按高德收录及查询范围返回，名录会扩充，覆盖率待交通桥梁台账核验。")
    catalog = read_rows("bridge_catalog.csv")
    by_name = {row["name"]: row for row in catalog}
    left, right = st.columns([2, 1])
    with left:
        name = st.selectbox("桥梁名录", list(by_name))
    with right:
        region_label = st.selectbox("高德检索区域", list(DISTRICTS))
    district = DISTRICTS[region_label]
    with st.container(border=True):
        record = by_name[name]
        st.markdown(f"**{name}**")
        st.write(record["area"] + (f" · {record['highway']}" if record["highway"] else " · 通道字段待核验"))
        st.link_button("打开高德查看位置和周边", provider_link(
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
        return
    with st.form("amap_places"):
        keyword = st.text_input("检索更多桥梁并查看地址", "大桥", max_chars=50)
        submitted = st.form_submit_button("查询高德 POI")
    if submitted and keyword.strip():
        with st.spinner("正在查询高德地点"):
            st.session_state.bridge_pois = search_bridges(keyword.strip(), district, api_key)
    if "bridge_pois" in st.session_state:
        pois, warnings = st.session_state.bridge_pois
        if warnings:
            st.warning("部分查询未完成。高德返回状态：" + "、".join(warnings))
        if not pois:
            st.info("本次查询未返回带坐标的桥梁。")
            return
        selected = st.selectbox(
            f"本次检索返回 {len(pois)} 个桥梁地点", pois,
            format_func=lambda poi: f"{poi['name']} · {poi['city']} {poi['district']}",
        )
        address = selected["address"]
        st.write(address if isinstance(address, str) and address else "高德未提供详细地址。")
        st.link_button("查看高德坐标标注", provider_link(
            "https://uri.amap.com/marker", position=selected["location"],
            name=selected["name"], coordinate="gaode", callnative=0,
        ))


def county_evidence():
    st.subheader("已接入的县域公开数据")
    rows = read_rows("county_observations.csv")
    frame = pd.DataFrame(rows).astype({"year": int, "value": float})
    indicator = st.selectbox("统计指标", frame["indicator"].unique())
    observations = frame[frame["indicator"] == indicator]
    st.caption("按来源公开口径摘录，用于描述性比较；来源版本可能包含统计修订。")
    if observations["year"].nunique() > 1:
        st.line_chart(observations, x="year", y="value", color="county")
    else:
        st.bar_chart(observations, x="county", y="value", color="county")
    st.dataframe(observations, hide_index=True, column_config={
        "county": "县域", "year": st.column_config.NumberColumn("年份", format="%d"),
        "indicator": "指标", "value": "数值", "unit": "单位",
        "publication": "资料名称", "url": st.column_config.LinkColumn("原始出处"),
    })
    st.download_button("导出县域观测 CSV", observations.to_csv(index=False).encode("utf-8-sig"),
                       "县域公开观测.csv", "text/csv")
    st.info("花江大桥于 2025 年通车。现有公开观测不足以构成通车后完整窗口，正式差分请在下方导入同口径处理组与可比县面板。")


def evidence_library():
    for index, row in enumerate(read_rows("sources.csv"), 1):
        with st.container(border=True):
            st.markdown(f"**[{index}] {row['title']}**")
            st.write(row["summary"])
            st.link_button("查看原文", row["url"])


def ai_view():
    st.subheader("DeepSeek 资料问答")
    st.caption("仅将你主动提交的问题和系统公开资料发往 DeepSeek。县域上传文件保留在浏览器。")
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
