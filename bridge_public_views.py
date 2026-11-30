"""Native Streamlit views for the bridge catalog, public evidence and AI."""

from base64 import b64encode
from html import escape
import csv
import json
from pathlib import Path
from urllib.parse import urlparse

import altair as alt
import pandas as pd
import requests
import streamlit as st
from streamlit.components.v1 import html

from county_report import make_report
from county_workspace import analysis_export, imported_observations, parse_observations
from integrations import DISTRICTS, ask_qwen, provider_link, search_bridges, search_public_sources, setting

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
        key, host = "", ""
    config = {
        "key": key,
        "serviceHost": host,
        "coordinates": {name: {"latitude": float(point["latitude"]), "longitude": float(point["longitude"])}
                        for name, point in points.items()},
    }
    return "<script>window.bridgeAmapConfig=" + json.dumps(config).replace("<", r"\u003c") + ";</script>"


def bridge_timeline(catalog, points, connections, engineering, comparisons, home=False):
    label_sides = {
        "北盘江第一桥": "right", "花江峡谷大桥": "left", "关兴公路北盘江大桥": "down",
        "六广河大桥": "down", "息黔高速六广河特大桥": "left",
        "金烽乌江大桥": "up", "乌江江界河大桥": "left", "平塘特大桥": "right",
        "六枝特大桥": "up", "牂牁江特大桥": "left", "阿志河大桥": "down",
        "乌蒙山特大桥": "up", "白水河特大桥": "up", "峰林特大桥": "left",
        "沪昆高铁北盘江特大桥": "left", "古金赤水河大桥": "right",
        "赫章特大桥": "up", "马岭河大桥": "left",

    }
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
    }, ensure_ascii=False).replace("<", r"\u003c")
    root = DATA.parent
    style = (root / "bridge-location.css").read_text(encoding="utf-8")
    script = (root / "bridge-location.js").read_text(encoding="utf-8")
    template = template.replace('<link rel="stylesheet" href="bridge-location.css">', f"<style>{style}</style>")
    template = template.replace('<script src="bridge-location.js"></script>',
                                amap_config_script(points) + f"<script>{script}</script>")
    layout = (root / "page-layout.js").read_text(encoding="utf-8")
    template = template.replace("</html>", f"<style>html{{overflow:clip}}</style><script>{layout}</script></html>")
    if home:
        template = template.replace("</html>", """<style>
        html,body,main,.atlas{height:100%;margin:0}
        .atlas{display:flex;flex-direction:column}
        .map-layout{flex:1;min-height:0;position:relative;display:block}
        #map,#amapDirect,#amapView,.amap-embed{height:100%;width:100%}
        .details{position:absolute;right:12px;bottom:12px;z-index:5;width:min(270px,42%);max-height:55%;overflow:auto;border:1px solid #43626a;border-radius:12px;background:#142a32ed}
        .controls{flex-shrink:0}
        .foot{display:none}
        @media(max-width:730px){.details{width:min(230px,65%);max-height:40%;padding:8px}}
        </style><script>setAll(true);render();selectMode(true);</script></html>""")
    with st.container(key="channel_map"):
        html(template.replace("__BRIDGE_DATA__", payload), height=800 if home else 790, scrolling=False, tab_index=0)



@st.cache_data(ttl=600, show_spinner=False, max_entries=128)
def amap_live(endpoint, params, key):
    key = str(key or "").strip()
    if not key:
        raise ValueError("尚未配置高德服务密钥，暂时无法查询。")
    try:
        response = requests.get("https://restapi.amap.com/" + endpoint,
                                params={**params, "key": key}, timeout=(4, 12))
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        raise ValueError("高德网络请求失败，请稍后重试。") from None
    if data.get("status") != "1":
        code = str(data.get("infocode", ""))
        messages = {
            "10001": "高德服务密钥无效或已过期（10001），暂时无法查询。请管理员更新服务密钥。",
            "10002": "高德服务尚未开通相应接口权限（10002）。",
            "10003": "高德今日调用额度已用完（10003），请稍后再试。",
            "10004": "高德请求过于频繁（10004），请稍后再试。",
            "10005": "高德 IP 白名单限制了当前服务器（10005），请管理员检查配置。",
            "10009": "高德密钥类型不匹配（10009），服务端查询需要 Web 服务类型的 Key。",
        }
        raise ValueError(messages.get(code, "高德查询暂时失败（错误码：" +
                                      (code if code.isdigit() else "未知") + "），请稍后再试。"))
    return data


def amap_geocode(address, key):
    data = amap_live("v3/geocode/geo", {"address": address}, key)
    results = data.get("geocodes") or []
    if not results:
        raise ValueError("未找到地址，请输入完整省市县及地点。")
    return results[0]


def live_route_view():
    st.html("""<style>
    .st-key-live_route_panel {
        background:linear-gradient(145deg,#f5fcff,#d5edf9)!important;
        border:1px solid #8fc9e0!important;border-radius:16px;padding:1rem;
    }
    .st-key-live_route_panel [data-testid="stAlert"] {
        background:#fff4d6!important;color:#654500!important;
        border:1px solid #ddb658;border-radius:10px;
    }
    .stApp:has(.module-screen) [data-testid="stMain"] .st-key-live_route_panel [data-testid="stAlert"] :is(p,span,svg) {
        color:#654500!important;
    }
    </style>""")
    with st.container(border=True, key="live_route_panel"):
        st.subheader("当前交通可达性 · 高德路径规划")
        st.caption("当前预计驾车时间与历史报道车程口径可能不同，不直接计算通车效应。")
        key = str(setting("AMAP_WEB_KEY") or "").strip()
        if not key:
            st.info("尚未配置高德服务密钥，暂时无法在本页查询驾车时间。")
            st.link_button("打开高德地图查询", "https://www.amap.com/")
            return
        with st.form("live_route"):
            a, b = st.columns(2)
            origin = a.text_input("起点（完整地址）", "贵州省安顺市关岭布依族苗族自治县人民政府")
            destination = b.text_input("终点（完整地址）", "贵州省黔西南州贞丰县人民政府")
            submitted = st.form_submit_button("查询当前驾车路线")
        if submitted:
            st.session_state.pop("live_route_result", None)
            try:
                with st.spinner("查询高德路线…"):
                    start, end = amap_geocode(origin, key), amap_geocode(destination, key)
                    data = amap_live("v3/direction/driving", {"origin": start["location"],
                                     "destination": end["location"], "strategy": 0}, key)
                    paths = data.get("route", {}).get("paths") or []
                    if not paths:
                        raise ValueError("未找到可用驾车路线。")
                    st.session_state.live_route_result = (start, end, paths[0])
            except (ValueError, KeyError) as exc:
                st.warning(str(exc) if isinstance(exc, ValueError) else "高德返回的数据不完整，请稍后重试。")
                st.link_button("前往高德地图手动查询", "https://www.amap.com/")
        if "live_route_result" in st.session_state:
            start, end, path = st.session_state.live_route_result
            a, b = st.columns(2)
            a.metric("预计驾车时间", f"{float(path['duration'])/60:.1f} 分钟")
            b.metric("行驶距离", f"{float(path['distance'])/1000:.1f} 公里")
            st.write(start.get("formatted_address", ""), "→", end.get("formatted_address", ""))
            st.link_button("在高德查看路线", provider_link("https://uri.amap.com/navigation",
                           **{"from": start["location"], "to": end["location"], "mode": "car", "coordinate": "gaode", "callnative": 0}))
            st.caption("来源：高德 Web 服务路径规划；预计值，非实测车程；接口缓存最长10分钟。")


def live_poi_view():
    with st.container(border=True):
        st.subheader("桥梁周边消费与旅游设施")
        st.caption("高德地点样本仅反映地图收录设施，不代表实际消费额或完整商户普查。")
        key = setting("AMAP_WEB_KEY")
        if not key:
            st.info("请配置 AMAP_WEB_KEY 后使用。")
            return
        names = [row["name"] for row in read_rows("bridge_points.csv")]
        categories = {"餐饮": "050000", "购物": "060000", "住宿": "100000", "景区": "110000"}
        with st.form("live_poi"):
            bridge = st.selectbox("桥梁", names)
            radius = st.select_slider("检索半径（米）", [1000, 3000, 5000, 10000], value=5000)
            submitted = st.form_submit_button("查询周边设施")
        if submitted:
            st.session_state.pop("live_poi_result", None)
            try:
                with st.spinner("查询高德周边设施…"):
                    center = amap_geocode("贵州省" + bridge, key)
                    rows = []
                    for category, code in categories.items():
                        data = amap_live("v5/place/around", {"location": center["location"],
                                         "radius": radius, "types": code, "page_size": 25, "page_num": 1}, key)
                        for poi in data.get("pois") or []:
                            rows.append({"类别": category, "名称": poi.get("name", ""),
                                         "地址": poi.get("address", ""), "高德坐标": poi.get("location", "")})
                    st.session_state.live_poi_result = (bridge, radius, center, rows)
            except (ValueError, KeyError) as exc:
                st.warning(str(exc))
        if "live_poi_result" in st.session_state:
            bridge, radius, center, rows = st.session_state.live_poi_result
            st.caption(f"{bridge} · {radius} 米 · 中心：{center.get('formatted_address', '')}；请核对定位。")
            counts = pd.DataFrame({"类别": list(categories), "返回样本数": [sum(r["类别"] == c for r in rows) for c in categories]})
            chart = alt.Chart(counts).mark_bar(color="#159bc3", cornerRadiusEnd=5).encode(
                x="类别:N", y="返回样本数:Q", tooltip=["类别", "返回样本数"]).properties(height=180).configure(background="#eaf7ff").configure_axis(labelColor="#164e73", titleColor="#164e73")
            st.altair_chart(chart, theme=None, width="stretch")
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True)
            st.caption("来源：高德周边搜索，每类最多25条，未分页；样本数不是设施总量。")



@st.cache_data(ttl=86400, max_entries=64, show_spinner=False)
def open_bridge_lookup(name):
    import re
    if not re.fullmatch(r"[\w\u4e00-\u9fff ·-]{1,60}", name):
        raise ValueError("桥名格式不支持")
    headers = {"User-Agent": "QiaoJianGuiZhou/1.0 (https://github.com/yu-7777777/QiaoJianGuiZhou-program)"}
    rows, errors = [], []
    try:
        query = '[out:json][timeout:15];nwr["bridge"]["name"="' + name + '"](24.5,103.5,29.3,109.6);out center 25;'
        response = requests.post("https://overpass-api.de/api/interpreter", data={"data": query}, headers=headers, timeout=25)
        response.raise_for_status()
        for item in response.json().get("elements", []):
            tags = item.get("tags", {})
            center = item.get("center", item)
            rows.append({"来源": "OpenStreetMap", "名称": tags.get("name", name),
                         "属性": str({k: tags[k] for k in ("bridge", "highway", "length", "maxheight") if k in tags}),
                         "坐标（WGS84）": f"{center.get('lat', '')}, {center.get('lon', '')}",
                         "原文": f"https://www.openstreetmap.org/{item['type']}/{item['id']}"})
    except (requests.RequestException, ValueError, KeyError):
        errors.append("OpenStreetMap 暂不可用")
    try:
        endpoint = "https://www.wikidata.org/w/api.php"
        response = requests.get(endpoint, params={"action":"wbsearchentities","search":name,"language":"zh","format":"json","limit":5}, headers=headers, timeout=15)
        response.raise_for_status()
        hits = response.json().get("search", [])
        ids = [h["id"] for h in hits if re.fullmatch(r"Q\d+", h.get("id",""))]
        if ids:
            response = requests.get(endpoint, params={"action":"wbgetentities","ids":"|".join(ids),"props":"claims","format":"json"}, headers=headers, timeout=15)
            response.raise_for_status()
            entities = response.json().get("entities", {})
            for hit in hits:
                claims = entities.get(hit["id"], {}).get("claims", {})
                fields = []
                for prop, label in [("P2043","长度"),("P2048","高度"),("P571","创建时间"),("P1619","正式开放时间")]:
                    for claim in claims.get(prop, [])[:2]:
                        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value", {})
                        if isinstance(value, dict):
                            fields.append(label + "：" + str(value.get("amount", value.get("time", ""))) + (" [单位 " + value.get("unit","").split("/")[-1] + "]" if "unit" in value else ""))
                rows.append({"来源":"Wikidata（候选）","名称":hit.get("label",name),"属性":hit.get("description","") + "；" + "；".join(fields),"坐标（WGS84）":"","原文":"https://www.wikidata.org/wiki/"+hit["id"]})
    except (requests.RequestException, ValueError, KeyError):
        errors.append("Wikidata 暂不可用")
    return rows, errors


def open_bridge_view():
    with st.expander("开放桥梁资料 · OpenStreetMap + Wikidata"):
        st.caption("按桥名查询贵州附近的 OSM 地物及 Wikidata 候选实体；结果需人工核对，不覆盖原工程数据库。")
        with st.form("open_bridge_lookup"):
            name = st.selectbox("选择桥梁", [row["name"] for row in read_rows("bridge_catalog.csv")])
            submitted = st.form_submit_button("检索开放数据")
        if submitted:
            with st.spinner("检索开放资料…"):
                st.session_state.open_bridge_result = (name, *open_bridge_lookup(name))
        if "open_bridge_result" in st.session_state:
            name, rows, errors = st.session_state.open_bridge_result
            st.write(name)
            for error in errors:
                st.warning(error)
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True, column_config={"原文":st.column_config.LinkColumn("原文")})
            else:
                st.info("未返回资料，不代表该桥不存在。")
        st.caption("© OpenStreetMap contributors · ODbL；Wikidata · CC0。公开服务有查询限制。")
        st.link_button("OSM 版权与许可", "https://www.openstreetmap.org/copyright")


def official_statistics_view():
    with st.expander("政府原始统计资料与核验"):
        records = read_rows("county_observations.csv")
        official = [r for r in records if (urlparse(r["url"]).hostname or "").endswith(".gov.cn")]
        st.caption("以下为政府域名来源记录（含公报、规划和环评引用），不等于全部已独立复核。")
        st.dataframe(pd.DataFrame(official), hide_index=True, column_config={"url":st.column_config.LinkColumn("政府原文")})
        st.link_button("国家统计局国家数据", "https://data.stats.gov.cn/")
        st.link_button("贵州省统计局", "https://stjj.guizhou.gov.cn/")
        st.link_button("开阳县统计信息", "https://www.kaiyang.gov.cn/zwgk/zfxxgk/fdzdgk/tjxx/")
        st.caption("县域公报采用人工核验后入库，并非实时统一 API。")


def bridge_map():
    st.caption("播放年份看桥梁如何逐年入列，点名称直接查区位和结构。切换高德可浏览周边道路和更多桥梁。")
    catalog = read_rows("bridge_catalog.csv")
    points = {row["name"]: row for row in read_rows("bridge_points.csv")}
    engineering = {row["name"]: row for row in read_rows("bridge_details.csv")}
    connections = {row["bridge"]: row for row in read_rows("bridge_connections.csv")}
    comparisons = {row["bridge"]: row for row in read_rows("travel_comparisons.csv")}
    bridge_timeline(catalog, points, connections, engineering, comparisons)
    live_route_view()
    open_bridge_view()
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


def chart_image(content,width,height,label):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="sans-serif" font-size="17" text-anchor="middle" fill="#173e43">{content}</svg>'
    data=b64encode(svg.encode()).decode()
    st.html(f'<img alt="{escape(label,quote=True)}" style="display:block;width:100%;max-height:265px" src="data:image/svg+xml;base64,{data}">')


def travel_comparison(record):
    with st.container(border=True, height="stretch", key="county_travel"):
        st.subheader("通车前后车程对比", anchor="county-travel")
        before, after = (int(record[field]) for field in ("before_minutes", "after_minutes"))
        st.markdown(f"**同一起点出发，跨谷单程少用约 {before-after} 分钟。**")
        limit=max(before,after,1)
        elapsed=st.slider("从出发起经过几分钟？",0,limit,min(after,limit),key="compare_elapsed")
        roads=[]
        for minutes,label,tone in [(before,"旧路绕行","#875233"),(after,"桥面直达","#116c62")]:
            progress=min(1,elapsed/max(1,minutes))
            state="已抵达" if elapsed>=minutes else f"还需 {minutes-elapsed} 分钟"
            roads.append(f'<section><b>{label}</b>　全程约 {minutes} 分钟'
                f'<div class="ride-track"><i style="width:{progress*100:.3f}%;background:{tone}"></i></div>'
                f'<small>起点</small><strong>{state}</strong></section>')
        st.html('<div class="ride-replay">'+"".join(roads)+'</div>')
        st.caption("线路等长，圆点按已用时间占全程的比例移动，表示时间进度。")
        st.caption(f"{record['journey']}。数值采用同一报道的口径。")
        st.link_button(record["source_name"], record["url"])


def render_chart(chart):
    styled = chart.configure(background="#f7faf8").configure_view(stroke=None).configure_axis(
        labelColor="#183e43", titleColor="#183e43", labelFontSize=15, titleFontSize=16,
        gridColor="#d5e0db").configure_legend(labelColor="#183e43", titleColor="#183e43",labelFontSize=15)
    st.altair_chart(styled, theme=None, width="stretch")


def county_bar_chart(observations, unit, height=175):
    bars = alt.Chart(observations).encode(
        x=alt.X("value:Q", title=unit, scale=alt.Scale(zero=True)),
        y=alt.Y("county:N", sort="-x", title=None),
    )
    plot = bars.mark_rule(color="#719f9b",size=3).encode(x2=alt.value(0)) + bars.mark_circle(size=160,color="#08665d").encode(tooltip=["county:N","year:O","value:Q"]) + bars.mark_text(dx=-9,align="right",dy=-12,color="#173a40",fontSize=15).encode(text=alt.Text("value:Q",format=",.2f"))
    render_chart(plot.properties(height=height))



def flower_county_snapshot(frame, related, opening):
    indicator = "接待游客"
    visitors = frame.loc[frame["county"].isin(related) & (frame["indicator"] == indicator) &
                         (frame["unit"] == "万人次") & (frame["year"] < opening)]
    complete = visitors.groupby("year")["county"].nunique()
    year = max(complete.index[complete == len(related)], default=None)
    if year is None:
        return
    actual = visitors[visitors["year"] == year].sort_values("county")
    with st.container(border=True, height="stretch", key="county_snapshot"):
        st.subheader(f"{year} 年 · 两岸游客接待对比", anchor="county-visitor-comparison")
        ordered=actual.sort_values("value")
        low,high=ordered.iloc[0],ordered.iloc[-1]
        st.markdown(f"**两岸接待量相差 {high.value-low.value:,.2f} 万人次。**")
        tiles=[]
        unit_size=10
        for row in (high,low):
            cells=[]
            for idx in range(int((high.value+unit_size-1)//unit_size)+1):
                fill=max(0,min(100,(row.value/unit_size-idx)*100))
                cells.append(f'<i style="--fill:{fill:.2f}%"></i>')
            tiles.append(f'<section><b>{escape(str(row.county))}</b>　{row.value:,.2f} 万人次<div class="visit-tiles">{"".join(cells)}</div></section>')
        st.html('<div class="visit-ledger">'+"".join(tiles)+'<small>每个完整色格代表 10 万人次，末格按实际余量填充。</small></div>')
        values = "，".join(f"{row.county} {row.value:,.2f} 万人次" for row in actual.itertuples())
        st.caption(f"{values}。这是通车前的县域对照，各地数值按公开资料原口径列示。")
        st.caption("数据出处　" + " · ".join(f"[{row.county}]({row.url})" for row in actual.itertuples()))


def county_radar(frame):
    indicators = {
        "接待游客": ("游客接待", 0, 1),
        "旅游总收入": ("旅游收入", 1, 0),
        "城镇常住居民人均可支配收入": ("城镇居民收入", 0, -1),
        "农村常住居民人均可支配收入": ("农村居民收入", -1, 0),
    }
    records = frame.loc[
        (frame["county"] == "贞丰县") & frame["year"].isin([2024, 2025]) &
        frame["indicator"].isin(indicators)
    ].set_index(["indicator", "year"])
    if len(records) != 8:
        return
    table = []
    for indicator, (label, _, _) in indicators.items():
        old, recent = (records.loc[(indicator, year)] for year in (2024, 2025))
        if old["unit"] != recent["unit"] or old["value"] <= 0:
            return
        table.append({"指标":label,"2024":old["value"],"2025":recent["value"],"单位":old["unit"],
                      "增幅":recent["value"]/old["value"]-1})
    with st.container(border=True,key="county_radar"):
        st.subheader("贞丰县 · 四项指标的年度变化",anchor="county-radar")
        st.caption("以 2024 年为基期，按 2025 年增幅排序。每张图用相同的百分比刻度，并列出两年原值。")
        ranked=sorted(table,key=lambda row:row["增幅"],reverse=True)
        cards=[]
        for row in ranked:
            y=61-120*row["增幅"]
            cards.append(f'<article><b>{row["指标"]}</b><strong>{row["增幅"]:+.1%}</strong>'
                f'<svg viewBox="0 0 180 80" aria-hidden="true"><path d="M10 61H170" stroke="#abbbb6" stroke-dasharray="3 3"/>'
                f'<path d="M10 61L170 {y}V61Z" fill="#a8d4c8"/><path d="M10 61L170 {y}" stroke="#176956" stroke-width="3"/></svg>'
                f'<span>2024　{row["2024"]:,.2f}<br>2025　{row["2025"]:,.2f} {row["单位"]}</span></article>')
        def inline_graph(match):
            image=match.group().replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ',1)
            data=b64encode(image.encode()).decode()
            return f'<img style="width:100%;height:90px" alt="" src="data:image/svg+xml;base64,{data}">'
        import re
        st.html('<div class="change-cards">'+re.sub(r"<svg .*?</svg>",inline_graph,"".join(cards))+'</div>')
        with st.expander("两年原值与公报"):
            st.dataframe(table,hide_index=True)
            for year in (2024,2025):
                st.link_button(f"{year} 年贞丰县统计公报（转载）",records.loc[("接待游客",year)]["url"])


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
    official_statistics_view()
    live_poi_view()
    system = "使用系统数据"
    controls = st.columns([1, 1.3])
    with controls[0]:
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
    with controls[1]:
        bridge = st.selectbox("桥梁或比较范围", options, index=1 if source == system and cases else 0,
                              key=f"county_bridge_{source}")
    case = cases.get(bridge)
    related = case["counties"].split("|") if case else []
    opening = int(case["opening"]) if case and case["opening"] else None
    record = comparisons.get(bridge)
    spotlight = source == system and bridge == "花江峡谷大桥" and opening is not None
    show_radar = source == system and (spotlight or not case)
    links = []
    if record:
        links.append('<a href="#county-travel">车程前后对比</a>')
    if spotlight:
        links.append('<a href="#county-visitor-comparison">两岸游客接待对比</a>')
    if show_radar:
        links.append('<a href="#county-radar">四项指标增幅</a>')
    if links:
        st.html('<nav class="county-jumps" aria-label="数据图表索引">' +
                "".join(links) + '<a href="#county-trends">县域趋势与横向对比</a></nav>')
    if case:
        context = case["scope"] + (f" · {opening} 年通车" if opening else "")
        st.caption(context + (f"　[区位出处]({case['source']})" if case["source"] else ""))
    elif source != system:
        with st.expander("按通车年分析"):
            if st.checkbox("使用自定义通车年"):
                opening = st.number_input("通车年", 1900, 2199, 2025, step=1)

    if spotlight and record:
        travel, comparison = st.columns(2)
        with travel:
            travel_comparison(record)
        with comparison:
            flower_county_snapshot(frame, related, opening)
    elif record:
        travel_comparison(record)
    if show_radar:
        county_radar(frame)
    focus = frame[frame["county"].isin(related)] if case else frame
    if focus.empty:
        return
    st.subheader("县域数据分析", anchor="county-trends")
    st.caption("按同一指标和单位查看已发布年份，点击报告可保存当前选择。")
    key = f"county_{source}_{bridge}"
    indicators = st.columns(2)
    with indicators[0]:
        available = sorted(focus["indicator"].unique())
        default_indicator = available.index("接待游客") if bridge == "花江峡谷大桥" and "接待游客" in available else 0
        indicator = st.selectbox("统计指标", available, index=default_indicator, key=f"{key}_indicator")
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
    with st.container(border=True, key="county_charts"):
        common_years = sorted(current.groupby("year")["county"].nunique().loc[lambda counts: counts > 1].index)
        cross_section = common_years and st.radio(
            "观察方式", ["年度趋势", "同年横向对比"], horizontal=True, key=f"{key}_chart"
        ) == "同年横向对比"
        if cross_section:
            year = st.selectbox("比较年份", common_years, index=len(common_years) - 1, key=f"{key}_cross_year")
            county_bar_chart(current[current["year"] == year], unit, height=235)
        elif current["year"].nunique() > 1:
            timeline=current.sort_values(["county","year"]).copy()
            timeline["segment"]=timeline.groupby("county")["year"].transform(lambda years: years.diff().ne(1).cumsum())
            base=alt.Chart(timeline).encode(
                x=alt.X("year:O",title="观测年份",scale=alt.Scale(domain=list(range(int(timeline.year.min()),int(timeline.year.max())+1))),axis=alt.Axis(labelAngle=0)),
                y=alt.Y("value:Q",title=unit,scale=alt.Scale(zero=False)),
                tooltip=["county:N","year:O",alt.Tooltip("value:Q",title=unit,format=",.2f")])
            lower,upper=timeline["value"].min(),timeline["value"].max()
            pad=max((upper-lower)*.15,abs(upper)*.025,.01)
            for county,observations in timeline.groupby("county",sort=False):
                st.markdown(f"**{county}**")
                county_chart=alt.Chart(observations).encode(
                    x=base.encoding.x,
                    y=alt.Y("value:Q",title=unit,scale=alt.Scale(domain=[lower-pad,upper+pad])),
                    tooltip=base.encoding.tooltip)
                series=(county_chart.mark_line(color="#247368",strokeWidth=3).encode(detail="segment:N")+
                        county_chart.mark_point(filled=True,size=120,color="#17665b")+
                        county_chart.mark_text(dy=-12,fontSize=16,color="#143e3c").encode(text=alt.Text("value:Q",format=",.2f")))
                render_chart(series.properties(height=130))
            st.caption("各县共用纵轴刻度；圆点代表实际观测，仅连接相邻年份。单个圆点表示只有一年数据。")
        else:
            county_bar_chart(current, unit, height=235)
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
    frame=pd.DataFrame(read_rows("county_observations.csv"))
    st.subheader("县域公开观测覆盖哪些年份？")
    coverage=frame.groupby(["county","year"],as_index=False).agg(指标数=("indicator","nunique"))
    tile=alt.Chart(coverage).encode(x=alt.X("year:O",title="年份",axis=alt.Axis(labelAngle=0)),
        y=alt.Y("county:N",title="县域"),tooltip=["county:N","year:O","指标数:Q"])
    render_chart((tile.mark_rect(stroke="white",strokeWidth=3).encode(color=alt.Color("指标数:Q",legend=None,
        scale=alt.Scale(range=["#dcefea","#78b6a8"])))+tile.mark_text(fontSize=16,color="#113b39").encode(text="指标数:Q")).properties(height=max(110,45*coverage["county"].nunique())))
    st.caption("每格是该县该年有公开记录的指标种数。空白格表示当前资料库暂无记录。")
    st.subheader("哪些资料支撑这些观测？")
    sources=frame.groupby("publication",as_index=False).size().rename(columns={"size":"观测条数"})
    st.caption(f"{len(sources)} 份资料，共支撑 {len(frame)} 条观测。每个方块代表一份资料，按其支撑的观测条数分组。")
    groups=[]
    for n,items in sources.groupby("观测条数",sort=True):
        marks="".join(f'<i title="{escape(str(title),quote=True)}"></i>' for title in items["publication"])
        groups.append(f'<section><b>{int(n)} 条观测</b><div>{marks}</div><small>{len(items)} 份资料</small></section>')
    st.html('<div class="source-distribution">'+"".join(groups)+'</div>')
    title=st.selectbox("查阅资料及对应观测",sources.sort_values("观测条数",ascending=False)["publication"].tolist())
    rows=frame[frame["publication"]==title]
    st.dataframe(rows[["county","year","indicator","value","unit","url"]].rename(columns={
        "county":"县域","year":"年份","indicator":"指标","value":"观测值","unit":"单位","url":"原文"}),
        hide_index=True,column_config={"原文":st.column_config.LinkColumn("原文",display_text="查看出处")})
    st.subheader("名录中哪些桥有可核对的主跨？")
    spans=pd.DataFrame(read_rows("bridge_details.csv"))
    spans["span_m"]=pd.to_numeric(spans["span_m"],errors="coerce")
    spans=spans.dropna(subset=["span_m"])
    extent=alt.Chart(spans).mark_circle(size=130,opacity=.85).encode(
        x=alt.X("span_m:Q",title="主跨（米）"),y=alt.Y("structure:N",title=None),
        href="engineering_source:N",tooltip=["name:N","structure:N","span_m:Q"])
    render_chart(extent.properties(height=max(150,32*spans["structure"].nunique())))
    st.caption("每个点对应一座有主跨记录的桥。点击圆点可打开工程资料。")
    with st.expander("立体视图 · 年度观测密度", expanded=True):
        years=sorted(coverage["year"].unique())
        counties=sorted(coverage["county"].unique())
        maximum=max(coverage["指标数"])
        left=105+18*(len(counties)-1)
        shapes=[]
        for row in coverage.sort_values(["county","year"]).to_dict("records"):
            yi=years.index(row["year"])
            ci=counties.index(row["county"])
            x=left+yi*82-ci*18
            y=110+ci*38
            h=68*row["指标数"]/maximum
            shapes.append(f'<g><title>{escape(row["county"])} · {row["year"]} · {row["指标数"]} 项</title>'
                f'<path d="M{x} {y}v-{h}h29v{h}z" fill="#38776f"/>'
                f'<path d="M{x+29} {y}l10 -6v-{h}l-10 6z" fill="#265953"/>'
                f'<path d="M{x} {y-h}l10 -6h29l-10 6z" fill="#9ed2c5"/>'
                f'<text x="{x+18}" y="{y-h-10}" font-size="18" font-weight="650">{row["指标数"]}</text></g>')
        for i,county in enumerate(counties):
            shapes.append(f'<text x="{left-12-i*18}" y="{116+i*38}" text-anchor="end" font-size="18">{escape(county)}</text>')
        for i,year in enumerate(years):
            shapes.append(f'<text x="{left+18+i*82-(len(counties)-1)*18}" y="{146+(len(counties)-1)*38}" font-size="18" font-weight="650">{year}</text>')
        width=left+82*len(years)
        height=162+38*(len(counties)-1)
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="sans-serif" text-anchor="middle" fill="#123138">{"".join(shapes)}</svg>'
        image=b64encode(svg.encode()).decode()
        st.html(f'<div class="density-viewport" tabindex="0" aria-label="年度观测密度图，可横向滚动">'
                f'<img src="data:image/svg+xml;base64,{image}" alt="各县历年收录指标数，柱顶标注种数"></div>')
        st.caption("柱高代表收录指标种数，柱顶标出原值。各县沿纵深排列。")
    official_statistics_view()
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
    st.subheader("通义千问智能问答")
    st.caption("提交的问题与公开资料会发送给 通义千问。县域上传文件仅用于当前会话分析。")
    key = setting("DASHSCOPE_API_KEY") or setting("QWEN_API_KEY")
    if not key:
        st.info("本次线上部署尚未启用 通义千问。可先使用下方离线知识库。")
        return
    search_key = setting("BRAVE_SEARCH_API_KEY")
    with st.form("qwen"):
        question = st.text_area("向 通义千问 提问", max_chars=300,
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
            with st.spinner("通义千问 正在整理资料"):
                answer = ask_qwen(question.strip(), context, key)
            st.session_state.qwen_result = (answer, sources)
        except (requests.RequestException, ValueError, KeyError, IndexError) as error:
            st.session_state.pop("qwen_result", None)
            st.error(str(error) if isinstance(error, ValueError) and not isinstance(error, requests.RequestException)
                     else "通义千问 暂时无法响应，请稍后再试。")
    if result := st.session_state.get("qwen_result"):
        answer, sources = result
        st.write(answer)
        with st.expander("资料编号与原文链接"):
            for i, row in enumerate(sources, 1):
                st.link_button(f"[{i}] {row['title']}", row["url"])
