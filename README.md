# 桥见贵州——从山地通达性到县域内需

贵州高校统计信息可视化大赛「内需扩容提质发展成果」方向。作品通过六座山地桥梁观察基础设施投资、出行成本与沿线消费，并展示如何评估节点县和腹地县的变化。

## 运行

推荐使用 Python 3.11 或以上版本。进入仓库根目录后运行：

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit 在同一页提供顶部导航和首页指标，交互视图继续使用本地 Three.js 与 ECharts。面板 CSV 由视图在浏览器内读取。高德查桥和来源链接需要联网。部署到 Streamlit Community Cloud 时，入口文件为 `app.py`。

比赛离线演示也可以在支持 WebGL 的浏览器里直接打开根目录的 `index.html`。该入口所需的模型、脚本、样式和图表库均随仓库提供。

## 演示顺序

1. 首页可在同一屏切换花江峡谷全景、地貌剖面、构件近景和传力演示，也可打开实桥照片。通过首页下方按钮进入桥梁图鉴，在同一个 Three.js 查看器中比较另外五座代表桥梁，并播放主跨排行时间轴。旅程模块的「查看桥体构造」打开可点选构件的三维弹窗。四类桥型提供独立的可旋转和缩放的模型，代表桥梁弹窗可展开实拍照片。
2. 通道地图使用九市州轮廓按通车年累计显示 21 座桥位。全部桥位还包含 2 座年份待核对的桥，时间地图支持按市州筛选、滚轮缩放。可在同一个地图区域切换高德在线底图。点击时间地图桥点或选择桥梁档案，在本页查看区位、县域、结构和已收录的通行变化。「查看桥址」在当前页面弹出高德小窗，关闭后保留地图状态。
3. 在「桥通县域」查看车程前后对比、贞丰县四维雷达、同指标年度趋势、同年跨县比较及 PDF 报告，并在具备完整的处理组及可比县年度面板时查看逐期差分。
4. 在数据来源与发现查看统计口径及 Blender、SketchUp、Revit、Unity 的接入路径。离线问答收录 24 个问题。

## 县域面板

「桥通县域」默认提供系统已收录的真实观测，也可切换到上传 CSV。新文件使用 `county,year,indicator,value,unit,publication,url` 七列，可附加 `group`。旧版 `county,group,year,value` 四列表头可在上传后补填指标、单位和出处。每行一个县年观测。县名不得包含逗号，数值不加千位分隔符。组别使用 `node`、`hinterland` 或 `control`。一次导入只分析同一指标与同一通车批次。所选分析组与可比县每组至少两个县，每县覆盖完整的前后 3–5 年窗口。上传数据用于当前 Streamlit 会话。PDF 报告使用当前筛选的实际观测，可直接下载。

计算以通车前一年为基准，先求每县各期变化，再求分析组与可比县的平均变化差。置信区间为逐期 Welch 标准误配合保守 t 临界值的近似区间，依赖县之间独立的假设。带协变量的固定效应回归、联合平行趋势检验与跨县空间相关的处理留待正式估计。面板来源与匹配质量由数据提供者核验，平台按实际发布年份展示原始观测。

## 文件与来源

- `economy.js` 保存公开经济指标及报道链接，并绘制现有图表。
- `bridge-stats.js` 保存逐桥主跨出处及高德查询入口。
- `county_workspace.py` 校验县域数据并计算符合条件的逐期差分。
- `county_report.py` 生成中文 PDF 报告。Streamlit Cloud 通过 `packages.txt` 安装嵌入用字体。
- `huajiang.glb` 是 Blender 生成的疏密比例与构件示意。页面内嵌相同模型以支持直接离线打开。
- 首页实拍为 Glabb 的 [Huajiang Canyon Bridge2](https://commons.wikimedia.org/wiki/File:Huajiang_Canyon_Bridge2.JPG)，按 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 授权缩放展示。花江模型外观参考新华社通车图集和中国钢结构协会公开工程资料，剖面为示意，图中高度和主跨采用通车报道口径。其余五座使用程序化结构复原，塔型、缆系和梁体按桥型区分，颜色及地形为示意。
- 九市州轮廓来自 [DataV.GeoAtlas](https://datav.aliyun.com/portal/school/atlas/area_selector) 的 520000 市州级数据，项目展示用。高德采用[全省视野](https://developer.amap.com/api/uri-api/guide/embedded-map/map-view)与[按坐标标注桥址](https://developer.amap.com/api/uri-api/guide/embedded-map/single-location)。
- Three.js 与 Apache ECharts 的许可随仓库附带。

## 在线地图和 通义千问

Streamlit Cloud 中从应用的 Settings 或部署页面的 Advanced settings 管理 Secrets。配置使用以下名称：

- `DASHSCOPE_API_KEY`。服务端问答使用该凭据，配置后由提交按钮触发。
- `QWEN_MODEL`。可选，默认 `qwen-plus`。
- `QWEN_BASE_URL`。可选，默认 `https://dashscope.aliyuncs.com/compatible-mode/v1`，国际站密钥请配置对应区域的兼容接口地址。
- `BRAVE_SEARCH_API_KEY`。可选，用户勾选「同时检索公开网页」时调用。
- `AMAP_JSAPI_KEY` 和 `AMAP_SERVICE_HOST`。可选，分别为高德 Web JS API 公钥和按高德文档部署的 HTTPS `/_AMapService` 安全代理地址。两项就绪后，高德地图和桥址小窗支持直接滚轮缩放。安全密钥保留在代理端。缺少配置时，高德嵌入页通过本系统的滚轮模式按比例级别重新加载视图。点击「拖动 / 卫星」可切回高德原生操作。
- `AMAP_WEB_KEY`。可选。需在高德开放平台选择「Web 服务 API」类型，用于在服务端查询、去重并展示 POI。JS API 的 Key 与安全密钥适用于另一种接口。嵌入高德地图和地图查询链接可独立使用。

运行时也可通过同名环境变量配置。问答仅传送主动提交的问题与公开资料摘要，应用对外部 API 请求实施进程级限流。POI 按所选区划分页检索，以高德收录为准。坐标名录 `data/bridge_points.csv` 保存公开资料的 WGS84 参考点及出处；高德标注入口显式指定坐标系。贵州全量桥梁覆盖仍依赖主管部门提供的带坐标桥梁台账。

`data/county_observations.csv` 记录已接入的公开县域观测，适用于描述性比较。可补充同结构县域数据，选择处理组和可比县后直接计算事件期差分及近似区间。覆盖所选通车窗口且两组县域齐全时提供差分图表与分组导出。`data/sources.csv` 记录每项经济或工程证据的用途和出处。

`data/bridge_connections.csv` 按桥关联县区，区分跨界桥址与沿线通道节点。`data/travel_comparisons.csv` 记录同一来源的通车前后车程，跨谷时间和整条高速车程分别解释。县域年度描述对比单列通车当年，保留每一项数据的来源。
