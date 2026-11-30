"""Prepare observed county data and explicit cohort exports."""

from io import BytesIO
from math import isfinite, sqrt

import pandas as pd
import streamlit as st

COLUMNS = ["county", "year", "indicator", "value", "unit", "publication", "url"]
IDENTITY = ["county", "year", "indicator", "unit"]


def parse_observations(source):
    """Validate the public ledger schema for an additional data file."""
    data = pd.read_csv(source, dtype="string", encoding="utf-8-sig")
    if list(data.columns) != COLUMNS or data.empty:
        raise ValueError("请使用账本导出的七列表头，并至少填写一条观测。")
    for column in COLUMNS:
        data[column] = data[column].str.strip()
    if data.isna().any().any() or data.eq("").any().any():
        raise ValueError("每条观测都需填写县域、年份、指标、数值、单位、资料名称和出处。")
    if not data["year"].str.fullmatch(r"\d{4}").all():
        raise ValueError("年份必须为四位数字。")
    data["year"] = data["year"].astype(int)
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    if not data["value"].map(isfinite).all():
        raise ValueError("数值列必须为有限数值。")
    if not data["url"].str.match(r"^https?://[^\s]+$", case=False).all():
        raise ValueError("出处需填写有效的 HTTP 或 HTTPS 链接。")
    if data.duplicated(IDENTITY).any():
        raise ValueError("文件内有重复县域、年份、指标和单位的观测。")
    return data


def prepare_cohorts(frame, treated, controls, role, opening, window):
    if set(treated) & set(controls):
        raise ValueError("处理组与可比县不能重叠。")
    if min(len(treated), len(controls)) < 2:
        raise ValueError("处理组和可比县各需至少两个县。")
    years = range(opening-window, opening+window+1)
    selected = frame[frame["county"].isin(treated+controls) & frame["year"].isin(years)]
    missing = set((county, year) for county in treated+controls for year in years)
    missing.difference_update(zip(selected["county"], selected["year"]))
    if missing:
        examples = "、".join(f"{county} {year}" for county, year in sorted(missing)[:4])
        raise ValueError(f"缺少 {len(missing)} 条县年观测，例如 {examples}。")
    analysis = selected[["county", "year", "value"]].assign(
        group=selected["county"].map(lambda county: role if county in treated else "control")
    )
    return analysis[["county", "group", "year", "value"]].sort_values(["county", "year"])


def cohort_effects(data, opening):
    """Equal-weight county changes and pointwise conservative Welch intervals."""
    panel = data.pivot(index=["group", "county"], columns="year", values="value")
    changes = panel.sub(panel[opening-1], axis=0)
    ref = changes.xs("control")
    treatment = changes.loc[changes.index.get_level_values("group") != "control"]
    effect = treatment.mean() - ref.mean()
    standard_error = (treatment.var()/len(treatment) + ref.var()/len(ref)).map(sqrt)
    criticals = [12.7063, 4.3027, 3.1825, 2.7765, 2.5706, 2.4470, 2.3647, 2.3061, 2.2622, 2.2282]
    critical = criticals[min(len(treatment)-1, len(ref)-1, len(criticals))-1]
    margin = standard_error * critical
    result = pd.DataFrame({"差分估计": effect, "95% 区间下界": effect-margin, "95% 区间上界": effect+margin})
    result.index = result.index - opening
    result.index.name = "相对通车年"
    return result


def analysis_export(observations, opening=None):
    with st.expander("配置县域面板与处理组"):
        st.caption("选定同一口径的指标和分组。请先核实可比县的同期交通投资与通车前趋势。")
        counties = sorted(observations["county"].unique())
        left, right = st.columns(2)
        with left:
            treated = st.multiselect("处理组县域", counties)
            year = st.number_input("通车年", 1900, 2100, opening or 2025)
        with right:
            controls = st.multiselect("可比县", counties)
            window = st.selectbox("前后年度窗口", [3, 4, 5], index=1)
        role = st.radio("处理组类型", ["节点县", "腹地县"], horizontal=True)
        if not (treated or controls):
            return
        try:
            data = prepare_cohorts(observations, treated, controls,
                                   "node" if role == "节点县" else "hinterland", year, window)
        except ValueError as error:
            st.warning(str(error))
            return
        effects = cohort_effects(data, year)
        st.line_chart(effects)
        st.caption("基期为通车前一年。区间为逐期保守近似，2025 年之类的通车年度可能包含通车前月份。")
        st.download_button("下载当前分析的分组面板",
                           data.to_csv(index=False).encode("utf-8-sig"),
                           "县域研究面板.csv", "text/csv")


def observed_workspace(path, focus_counties=None):
    frame = parse_observations(path)
    with st.expander("补充有出处的县域观测"):
        st.caption("文件在当前会话读取，用于本页分析，不会发送给 DeepSeek。")
        uploaded = st.file_uploader("县域面板 CSV", type="csv")
        if uploaded:
            try:
                if uploaded.size > 5 * 1024 * 1024:
                    raise ValueError("文件大小上限为 5 MiB。")
                extra = parse_observations(BytesIO(uploaded.getvalue()))
                merged = pd.concat([frame, extra], ignore_index=True)
                if merged.duplicated(IDENTITY).any():
                    raise ValueError("上传数据与已收录观测存在重复县年指标，请先核对版本。")
                frame = merged
                st.success(f"已在当前会话接入 {len(extra)} 条补充观测。")
            except (ValueError, UnicodeError) as error:
                st.error(f"无法接入该文件。{error}")
    focused = frame[frame["county"].isin(focus_counties)] if focus_counties is not None else frame
    if focused.empty:
        return focused, focused
    indicator = st.selectbox("统计指标", focused["indicator"].unique())

    matching = frame[frame["indicator"] == indicator]
    units = matching["unit"].unique()
    unit = units[0] if len(units) == 1 else st.selectbox("单位", units)
    matching = matching[matching["unit"] == unit]
    counties = sorted(matching["county"].unique())
    defaults = [county for county in counties if focus_counties is None or county in focus_counties]
    selected = st.multiselect("展示县域", counties, default=defaults)
    return matching[matching["county"].isin(selected)].sort_values(["county", "year"]), matching
