(() => {
  const mint = '#7ce3cf';
  const gold = '#edba80';
  const muted = '#adc8cb';
  const grid = '#38545b';
  const publicData = {
    investment: {amount:22, url:'https://asrbs.net/site1/asrb/page/1/2024-11/13/01/2024111301_pdf.pdf'},
    travel: {minutes:[120,2], url:'https://news.cctv.cn/2025/09/28/ARTIlYZXtEaNOb5XdC5r7o0N250928.shtml'},
    tourism: {visits:94, revenue:1, url:'https://www.yp.gov.cn/contents/2025/12/15/receive-12470c53-732a-4d28-a97f-5c81d567440f.html'},
    income: {values:[46289,16764], url:'https://kjt.guizhou.gov.cn/xwzx/mtjj/202601/t20260122_89325017.html'}
  };
  const observed = $('observed');
  function source(url,name) {
    return '<a class="darklink" target="_blank" rel="noopener" href="'+url+'">'+name+'</a>';
  }
  observed.innerHTML = `
    <article class="econCard"><h4>基础设施投资</h4><strong class="econMetric">约 ${publicData.investment.amount} 亿元</strong><p>2024 年公开报道披露的花江峡谷大桥工程造价。</p>${source(publicData.investment.url,'安顺日报 · 2024-11-13')}</article>
    <article class="econCard"><h4>通行条件改善</h4><p>花江峡谷两岸车行用时 · 分钟 · 报道口径</p><div id="travelPlot" class="observedPlot" role="img" aria-label="通车前约120分钟，通车后约2分钟"></div>${source(publicData.travel.url,'央视网 · 2025-09-28')}</article>
    <article class="econCard"><h4>桥旅消费与客流</h4><strong class="econMetric">超 ${publicData.tourism.revenue} 亿元</strong><p>花江峡谷大桥旅游区在 2025 年国庆中秋假期的旅游综合收入。自通车至 11 月 30 日，累计接待游客超 ${publicData.tourism.visits} 万人次，两项数据的统计期不同。</p>${source(publicData.tourism.url,'人民日报报道 · 玉屏网转载')}</article>
    <article class="econCard"><h4>居民收入 · 贵州省背景</h4><p>2025 年城镇与农村常住居民人均可支配收入 · 元</p><div id="incomePlot" class="observedPlot" role="img" aria-label="贵州城镇居民46289元，农村居民16764元"></div>${source(publicData.income.url,'贵州省 2025 年经济运行发布会')}</article>`;
  const charts = {};
  function render(id, option) {
    charts[id] ??= echarts.init($(id));
    charts[id].setOption({color:[mint,gold],textStyle:{color:muted},animationDurationUpdate:350,...option},true);
  }
  const valueAxis = {type:'value',splitLine:{lineStyle:{color:grid}},axisLabel:{color:muted}};
  const categoryAxis = {type:'category',axisLabel:{color:muted},axisLine:{lineStyle:{color:grid}}};
  const tooltip = {trigger:'axis'};

  function bar(id, labels, values, unit) {
    render(id,{grid:{top:6,bottom:24,left:85,right:72},tooltip:{...tooltip,valueFormatter:v=>v.toLocaleString()+' '+unit},
      xAxis:valueAxis,yAxis:{...categoryAxis,data:labels,inverse:true},
      series:[{type:'bar',barMaxWidth:20,data:values,label:{show:true,position:'right',color:mint,formatter:({value})=>value.toLocaleString()}}]});
  }
  const observer=new ResizeObserver(()=>{
    if($('econ').hidden)return;
    if(!charts.travelPlot) {
      bar('travelPlot',['通车前','通车后'],publicData.travel.minutes,'分钟');
      bar('incomePlot',['城镇','农村'],publicData.income.values,'元');
    } else {
      Object.values(charts).forEach(chart=>chart.resize());
    }
  });
  observer.observe($('econ'));
})();
