"""Validate dated economic observations and show estimates for complete panels."""

from io import BytesIO
from math import isfinite, sqrt
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

COLUMNS = ["county", "year", "indicator", "value", "unit", "publication", "url"]
IDENTITY = ["county", "year", "indicator", "unit"]
LEGACY = {"county", "group", "year", "value"}
GROUPS = {"node", "hinterland", "control"}
METHOD = "以通车前一年为基期，按县等权计算各期变化与可比县同期变化之差。95% 区间为逐期 Welch 近似。需结合平行趋势及同期政策解读。"


def parse_observations(source, metadata=None):
    data = pd.read_csv(source, dtype="string", encoding="utf-8-sig")
    fields = set(data.columns)
    if fields == LEGACY and metadata:
        data = data.assign(**metadata)
        fields = set(data.columns)
    if data.empty or fields not in (set(COLUMNS), {*COLUMNS, "group"}):
        raise ValueError("请使用公开观测 CSV 的七列表头，可附加 group。旧版四列表头须填写下方的数据出处。")
    data = data.apply(lambda values: values.str.strip())
    if data[COLUMNS].isna().any().any() or data[COLUMNS].eq("").any().any():
        raise ValueError("每行须填写县域、年份、指标、数值、单位、资料名称和网址。")
    if not data["year"].str.fullmatch(r"(?:19|20|21)\d{2}").all():
        raise ValueError("年份须在 1900—2199 范围内，使用四位数字。")
    data["year"] = data["year"].astype(int)
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    if not data["value"].map(isfinite).all():
        raise ValueError("数值列须填写有限数字。")
    for url in data["url"].unique():
        address = urlparse(url)
        if address.scheme not in {"http", "https"} or not address.hostname or any(char.isspace() for char in url):
            raise ValueError("出处须填写有效的 HTTP 或 HTTPS 网址。")
    if data.duplicated(IDENTITY).any():
        raise ValueError("文件内有重复县年记录，请合并相同县域、年份、指标和单位的观测。")
    if "group" in data:
        data["group"] = data["group"].fillna("")
        if not data["group"].isin(GROUPS | {""}).all():
            raise ValueError("group 可填写 node、hinterland 或 control。")
    return data[[*COLUMNS, *([] if "group" not in data else ["group"])]]


def completed_counties(frame, opening, window):
    years = range(opening-window, opening+window+1)
    counts = frame[frame["year"].isin(years)].groupby("county")["year"].nunique()
    return sorted(counts[counts == len(years)].index)


def prepare_cohorts(frame, treated, controls, role, opening, window):
    if set(treated) & set(controls) or min(len(treated), len(controls)) < 2:
        return None
    complete = completed_counties(frame, opening, window)
    if not set(treated+controls) <= set(complete):
        return None
    years = range(opening-window, opening+window+1)
    selected = frame[frame["county"].isin(treated+controls) & frame["year"].isin(years)].copy()
    selected["group"] = selected["county"].map(lambda county: role if county in treated else "control")
    return selected.sort_values(["county", "year"])


def cohort_effects(data, opening):
    """Equal-weight county changes with pointwise conservative Welch intervals."""
    panel = data.pivot(index=["group", "county"], columns="year", values="value")
    changes = panel.sub(panel[opening-1], axis=0)
    reference = changes.xs("control")
    treatment = changes.loc[changes.index.get_level_values("group") != "control"]
    effect = treatment.mean() - reference.mean()
    standard_error = (treatment.var()/len(treatment) + reference.var()/len(reference)).map(sqrt)
    criticals = [12.7063, 4.3027, 3.1825, 2.7765, 2.5706, 2.4469, 2.3646, 2.306, 2.2622, 2.2281]
    critical = criticals[min(len(treatment)-1, len(reference)-1, len(criticals))-1]
    margin = standard_error * critical
    result = pd.DataFrame({"差分估计": effect, "95% 区间下界": effect-margin, "95% 区间上界": effect+margin})
    result.index = result.index - opening
    result.index.name = "相对通车年"
    return result


def analysis_export(observations, opening, key):
    if opening is None:
        return None, None
    available = {window: completed_counties(observations, opening, window) for window in (3, 4, 5)}
    windows = [window for window, counties in available.items() if len(counties) >= 4]
    if not windows:
        return None, None
    with st.expander("同口径县域面板 · 双重差分"):
        st.caption(METHOD)
        window = st.selectbox("前后年度窗口", windows, key=f"{key}_window")
        counties = available[window]
        prefilled = {}
        if "group" in observations:
            labels = (observations[observations["year"].between(opening-window, opening+window)]
                      .groupby("county")["group"].agg(set))
            prefilled = {county: next(iter(values)) for county, values in labels.items()
                         if county in counties and len(values) == 1}
        role = st.radio("处理组类型", ["节点县", "腹地县"], horizontal=True, key=f"{key}_role")
        code = "node" if role == "节点县" else "hinterland"
        assignment_key = f"{key}_{window}_{code}"
        treated = st.multiselect("处理组县域", counties,
                                 default=[c for c in counties if prefilled.get(c) == code],
                                 key=f"{assignment_key}_treated")
        remaining = [c for c in counties if c not in treated]
        controls = st.multiselect("可比县", remaining,
                                  default=[c for c in remaining if prefilled.get(c) == "control"],
                                  key=f"{assignment_key}_ref_{'|'.join(treated)}")
        data = prepare_cohorts(observations, treated, controls, code, opening, window)
        if data is None:
            return None, None
        effects = cohort_effects(data, opening)
        st.line_chart(effects)
        st.download_button("下载分组观测 CSV", data.to_csv(index=False).encode("utf-8-sig"),
                           "县域研究面板.csv", "text/csv", on_click="ignore")
        return effects, data


def imported_observations():
    st.caption("CSV 使用 county,year,indicator,value,unit,publication,url 七列，可附加 group。")
    file = st.file_uploader("上传带出处的县域 CSV", type="csv", max_upload_size=5)
    if file is None:
        return None
    raw = file.getvalue()
    metadata = None
    try:
        header = set(pd.read_csv(BytesIO(raw), nrows=0, encoding="utf-8-sig").columns)
        if header == LEGACY:
            st.caption("已识别旧版四列 CSV。请补齐整个文件统一使用的指标、单位和出处。")
            labels = (("indicator", "指标名称"), ("unit", "单位"), ("publication", "资料名称"), ("url", "资料网址"))
            metadata = {field: st.text_input(label) for field, label in labels}
            if not all(str(value).strip() for value in metadata.values()):
                return None
        return parse_observations(BytesIO(raw), metadata)
    except (ValueError, UnicodeError) as error:
        st.error(f"无法读取上传文件。{error}")
        return None
