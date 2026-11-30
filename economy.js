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
  const scenarios = [
    {node:[92,73,82,66], hinterland:[78,61,69,60], nodeGain:14, hinterlandGain:9},
    {node:[92,84,95,77], hinterland:[78,42,29,39], nodeGain:22, hinterlandGain:-12}
  ];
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
  const legend = {bottom:0,textStyle:{color:muted}};

  function bar(id, labels, values, unit) {
    render(id,{grid:{top:6,bottom:24,left:85,right:72},tooltip:{...tooltip,valueFormatter:v=>v.toLocaleString()+' '+unit},
      xAxis:valueAxis,yAxis:{...categoryAxis,data:labels,inverse:true},
      series:[{type:'bar',barMaxWidth:20,data:values,label:{show:true,position:'right',color:mint,formatter:({value})=>value.toLocaleString()}}]});
  }
  function draw() {
    if ($('econ').hidden) return;
    const data=scenarios[$('impactMode').selectedIndex];
    if (!charts.travelPlot) {
      bar('travelPlot',['通车前','通车后'],publicData.travel.minutes,'分钟');
      bar('incomePlot',['城镇','农村'],publicData.income.values,'元');
    }
    render('radarPlot',{
      tooltip:{trigger:'item'},legend,
      radar:{radius:'51%',center:['50%','45%'],indicator:['可达性','物流成本','旅游停留','就业与收入'].map(name=>({name,max:100})),
        axisName:{color:muted},axisLine:{lineStyle:{color:grid}},splitLine:{lineStyle:{color:grid}},
        splitArea:{areaStyle:{color:['#172e36','#19353d']}}},
      series:[{type:'radar',areaStyle:{opacity:.19},data:[{name:'节点县',value:data.node},{name:'腹地县',value:data.hinterland}]}]
    });
    render('distributionPlot',{
      tooltip,grid:{top:12,bottom:30,left:52,right:22},
      xAxis:{...categoryAxis,data:['节点县','腹地县'],axisLabel:{color:muted,margin:12},axisLine:{onZero:false}},
      yAxis:{...valueAxis,min:-15,max:25},
      series:[{type:'bar',barMaxWidth:54,label:{show:true,position:'inside',color:'#112a2e'},
        data:[data.nodeGain,{value:data.hinterlandGain,itemStyle:{color:gold}}],markLine:{silent:true,symbol:'none',label:{show:false},data:[{yAxis:0}]}}]
    });
    const years=['−4','−3','−2','−1','0','+1','+2','+3','+4'];
    const comparison=[90,94,97,100,102,104,105,106,108];
    const gain=data.hinterlandGain;
    const effects=gain>0?[0,1,0,0,1,4,6,gain,11]:[0,1,0,0,-1,-4,-9,gain,-14];
    const treated=comparison.map((value,i)=>value+effects[i]);
    const axes={tooltip,grid:{top:15,bottom:47,left:45,right:20},xAxis:{...categoryAxis,data:years},yAxis:valueAxis};
    const opening={symbol:'none',silent:true,label:{show:false},lineStyle:{color:'#8ca8ac'},data:[{xAxis:'0'}]};
    render('didPlot',{...axes,legend,yAxis:{...valueAxis,min:85,max:125},series:[
      {name:'腹地县',type:'line',data:treated,markLine:opening},
      {name:'可比县',type:'line',data:comparison,lineStyle:{type:'dashed'}}
    ]});
    $('didLegend').textContent='示意差分 = ('+treated[7]+' − 100) − (106 − 100) = '+(gain>0?'+':'')+gain+' 指数点。';
    render('eventPlot',{...axes,yAxis:{...valueAxis,min:-15,max:15},series:[
      {type:'line',data:effects,markLine:{...opening,data:[{xAxis:'0'},{yAxis:0}]}}
    ]});
  }
  $('impactMode').addEventListener('change',draw);
  const observer=new ResizeObserver(()=>{
    if($('econ').hidden)return;
    if(!charts.radarPlot) draw();
    else Object.values(charts).forEach(chart=>chart.resize());
  });
  observer.observe($('econ'));
})();
