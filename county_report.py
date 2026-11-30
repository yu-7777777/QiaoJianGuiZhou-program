"""Build a self-contained PDF from the observations shown in the county workspace."""

from io import BytesIO
from os import getenv
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import pandas as pd

from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from county_workspace import METHOD

PALETTE = ["#17675d", "#a15d31", "#3771a0", "#823b66", "#4e6735", "#645690"]
INK = colors.HexColor("#15323b")
MUTED = colors.HexColor("#405e65")


def report_font():
    path = Path(getenv("QIAO_PDF_FONT", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"))
    name = "QiaoChinese" if path.exists() else "STSong-Light"
    if name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(name, str(path)) if path.exists() else UnicodeCIDFont(name))
    return name


def draw_observations(series, width, font, opening=None):
    drawing = Drawing(width, 200)
    left, right, floor, top = 57, width-16, 50, 168
    years = sorted({year for _, points in series for year, _ in points})
    values = [value for _, points in series for _, value in points]
    lo, hi = min(values), max(values)
    pad = (hi-lo)*.10 or max(abs(hi)*.05, 1.)
    lo, hi = lo-pad, hi+pad

    def x(year):
        if len(years) == 1:
            return (left+right)/2
        return left+(year-years[0])/(years[-1]-years[0])*(right-left)

    def y(value):
        return floor+(value-lo)/(hi-lo)*(top-floor)

    for index in range(4):
        value = lo+(hi-lo)*index/3
        height = y(value)
        drawing.add(Line(left, height, right, height, strokeColor=colors.HexColor("#d3e2df"), strokeWidth=.6))
        drawing.add(String(left-7, height-3, f"{value:,.3g}", fontName=font, fontSize=8,
                           textAnchor="end", fillColor=MUTED))
    ticks = list(dict.fromkeys(years[::max(1, (len(years)+5)//6)] + [years[-1]]))
    for year in ticks:
        drawing.add(String(x(year), floor-15, str(year), fontName=font, fontSize=8,
                           textAnchor="middle", fillColor=MUTED))
    if opening is not None and years[0] <= opening <= years[-1] and len(years)>1:
        drawing.add(Line(x(opening), floor, x(opening), top, strokeColor=MUTED, strokeDashArray=[3, 3]))

    for index, (label, points) in enumerate(series):
        color = colors.HexColor(PALETTE[index % len(PALETTE)])
        coords = [(x(year), y(value)) for year, value in points]
        if len(coords)>1:
            drawing.add(PolyLine([item for coord in coords for item in coord], strokeColor=color, strokeWidth=1.15))
        for horizontal, height in coords:
            drawing.add(Circle(horizontal, height, 2.7, strokeColor=None, fillColor=color))
        legend_x = left+(index%3)*(right-left)/3
        legend_y = 18-(index//3)*12
        drawing.add(Circle(legend_x, legend_y+2, 3, strokeColor=None, fillColor=color))
        drawing.add(String(legend_x+8, legend_y-1, label[:13], fontName=font, fontSize=8, fillColor=INK))
    return drawing


def make_report(observations, source, bridge=None, opening=None, effects=None, cohort=None, travel=None):
    font = report_font()
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, leftMargin=38, rightMargin=38,
                                 topMargin=38, bottomMargin=39, title="桥见贵州 · 县域数据分析报告")
    width = document.width
    styles = {
        name: ParagraphStyle(name, fontName=font, fontSize=size, leading=leading, textColor=color,
                             wordWrap="CJK", spaceAfter=space)
        for name, size, leading, color, space in (
            ("eyebrow", 10, 15, MUTED, 7), ("title", 23, 31, INK, 8), ("body", 10, 16, INK, 7),
            ("heading", 13, 19, INK, 6), ("cell", 8, 12, INK, 0),
        )
    }

    def paragraph(content, style="body"):
        return Paragraph(escape(str(content)), styles[style])

    def table(rows, widths):
        result = LongTable([[paragraph(value, "cell") for value in row] for row in rows],
                           colWidths=widths, repeatRows=1, hAlign="LEFT")
        result.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dcece8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f7f6")]),
            ("LINEBELOW", (0, 0), (-1, -1), .25, colors.HexColor("#d9e6e3")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return result

    indicator, unit = observations.iloc[0][["indicator", "unit"]]
    first, last = observations["year"].min(), observations["year"].max()
    area = bridge or "跨县比较"
    selection = "、".join(sorted(observations["county"].unique()))
    story = [
        paragraph("桥见贵州——从山地通达性到县域内需", "eyebrow"),
        paragraph("县域数据分析报告", "title"),
        paragraph(f"{area} · {indicator}（{unit}） · {source}"),
        paragraph(f"展示县域　{selection}"),
        paragraph(f"观测范围　{first}—{last} 年 · {len(observations)} 条有出处的观测" +
                  (f" · 通车年 {opening}" if opening else "")),
        paragraph("年度观测与主要发现", "heading"),
    ]
    series = []
    for county, data in observations.sort_values("year").groupby("county", sort=True):
        points = list(zip(data["year"], data["value"]))
        series.append((county, points))
        year_a, value_a = points[0]
        year_b, value_b = points[-1]
        if year_a == year_b:
            story.append(paragraph(f"{county} {year_a} 年为 {value_a:,.2f} {unit}。"))
        else:
            story.append(paragraph(f"{county} {year_a} 年为 {value_a:,.2f} {unit}，"
                                   f"{year_b} 年为 {value_b:,.2f} {unit}。"))
    for index in range(0, len(series), 6):
        story.append(draw_observations(series[index:index+6], width, font, opening))
    story.append(paragraph("图中圆点代表原始观测，连线连接已发布年份。县域年度变化作描述性比较，通车年可能包含通车前月份。"))

    sources = observations
    if travel:
        story.extend([paragraph("通车前后 · 通达性", "heading"),
                      paragraph(f"{travel['journey']}约由 {travel['before_minutes']} 分钟缩短至 "
                                f"{travel['after_minutes']} 分钟。采用同一公开报道口径。")])
        reference = f'<link href={quoteattr(travel["url"])} color="#17675d">{escape(travel["source_name"])}</link>'
        story.append(Paragraph(reference, styles["body"]))
    if effects is not None and cohort is not None:
        story.extend([paragraph("双重差分 · 逐期估计", "heading"), paragraph(METHOD)])
        for group, data in cohort.groupby("group"):
            label = {"node": "节点县", "hinterland": "腹地县", "control": "可比县"}[group]
            story.append(paragraph(label + "　" + "、".join(sorted(data["county"].unique()))))
        story.append(draw_observations([(column, list(effects[column].items())) for column in effects],
                                       width, font, 0))
        story.append(table([list(effects.reset_index().columns),
                            *[[year, *[f"{value:,.4g}" for value in row]] for year, row in effects.iterrows()]],
                           [width/4]*4))
        sources = pd.concat([observations, cohort], ignore_index=True)
    story.extend([Spacer(1, 8), paragraph("数据出处与统计口径", "heading")])
    for (name, url), covered in sources.groupby(["publication", "url"], sort=False):
        counties = "、".join(sorted(covered["county"].unique()))
        reference = f'<link href={quoteattr(url)} color="#17675d">{escape(name)}</link>'
        story.append(Paragraph(reference + "　" + escape(counties) + "　" + escape(url), styles["cell"]))
        story.append(Spacer(1, 5))
    story.append(table([["县域", "年度", f"观测值（{unit}）", "资料名称"],
                        *[[row.county, row.year, f"{row.value:,.6g}", row.publication]
                          for row in observations.itertuples(index=False)]],
                       [width*.24, width*.12, width*.20, width*.44]))

    def footer(canvas, doc):
        canvas.setFont(font, 9)
        canvas.setFillColor(MUTED)
        canvas.drawString(38, 22, "桥见贵州 · 内需扩容提质发展成果")
        canvas.drawRightString(A4[0]-38, 22, str(doc.page))

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
