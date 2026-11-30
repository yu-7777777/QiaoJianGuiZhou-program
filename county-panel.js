(() => {
  const form = $('countyForm');
  const result = $('countyResult');
  const plot = $('countyPlot');
  let chart;
  let request = 0;

  function parsePanel(text) {
    const [header, ...rows] = text.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
    if (header.split(',').map(cell => cell.trim()).join(',') !== 'county,group,year,value') {
      throw Error('CSV 表头须为 county,group,year,value。');
    }
    const counties = new Map();
    rows.forEach((row, index) => {
      if (!row.trim()) return;
      const cells = row.split(',').map(cell => cell.trim());
      const [name, group, rawYear, value] = cells;
      const year = Number(rawYear);
      if (cells.length !== 4 || !name || !['node', 'hinterland', 'control'].includes(group) ||
          !/^\d{4}$/.test(rawYear) || !value || !Number.isFinite(Number(value))) {
        throw Error('第 '+(index+2)+' 行格式有误。');
      }
      if (!counties.has(name)) counties.set(name, {group, observations:new Map()});
      const county = counties.get(name);
      if (county.group !== group || county.observations.has(year)) {
        throw Error('第 '+(index+2)+' 行存在分组冲突或重复的县年记录。');
      }
      county.observations.set(year, Number(value));
    });
    return [...counties.values()];
  }

  function summarize(values) {
    const mean = values.reduce((total,value) => total+value,0)/values.length;
    const variance = values.reduce((total,value) => total+(value-mean)**2,0)/(values.length-1);
    return {mean,varianceOfMean:variance/values.length};
  }

  function estimate(counties, group, opening, windowSize) {
    const periods = Array.from({length:windowSize*2+1},(_,i)=>i-windowSize);
    const samples = [group,'control'].map(label => counties.filter(county=>county.group===label));
    if (samples.some(sample=>sample.length<2)) throw Error('分析组和可比县各需至少两个县。');
    if (samples.flat().some(county=>periods.some(period=>!county.observations.has(opening+period)))) {
      throw Error('样本须覆盖所选完整窗口内的每一个年度。请核对缺失年份或缩小窗口。');
    }
    // The smaller group degrees of freedom is a conservative bound on Welch degrees of freedom.
    const df = Math.min(...samples.map(sample=>sample.length-1));
    const critical = [12.7063,4.3027,3.1825,2.7765,2.5706,2.4470,2.3647,2.3061,2.2622,2.2282][Math.min(df,10)-1];
    const estimates = periods.map(period=>{
      const [treated,control] = samples.map(sample=>summarize(sample.map(({observations})=>
        observations.get(opening+period)-observations.get(opening-1))));
      const effect = treated.mean-control.mean;
      const margin = critical*Math.sqrt(treated.varianceOfMean+control.varianceOfMean);
      if (!Number.isFinite(effect) || !Number.isFinite(margin)) throw Error('指标数值过大，无法稳定计算。');
      return [period,effect,effect-margin,effect+margin];
    });
    return {estimates,counts:samples.map(sample=>sample.length)};
  }

  form.onsubmit = async event => {
    event.preventDefault();
    const id = ++request;
    const file = $('countyFile').files[0];
    const group = $('countyGroup').value;
    const opening = $('openingYear').valueAsNumber;
    const windowSize = Number($('eventWindow').value);
    try {
      if (file.size>5*1024*1024) throw Error('CSV 文件须小于 5 MiB。');
      const counties = parsePanel(await file.text());
      if (id!==request) return;
      const {estimates,counts} = estimate(counties,group,opening,windowSize);
      plot.hidden = false;
      chart ??= echarts.init(plot);
      chart.setOption({
        color:['#7ce3cf','#edba80'],textStyle:{color:'#d2e8e7'},
        tooltip:{trigger:'axis',valueFormatter:v=>Number(v).toLocaleString('zh-CN',{maximumFractionDigits:3})},
        legend:{bottom:0,textStyle:{color:'#d2e8e7'}},grid:{left:58,right:20,bottom:53,top:16},
        xAxis:{type:'category',data:estimates.map(([period])=>String(period))},
        yAxis:{type:'value',splitLine:{lineStyle:{color:'#38545b'}}},
        series:[
          {name:'差分估计',type:'line',data:estimates.map(row=>row[1]),markLine:{symbol:'none',label:{show:false},data:[{xAxis:'0'},{yAxis:0}]}},
          {name:'95% 近似区间下界',type:'line',lineStyle:{type:'dashed'},symbol:'none',data:estimates.map(row=>row[2])},
          {name:'95% 近似区间上界',type:'line',lineStyle:{type:'dashed'},symbol:'none',data:estimates.map(row=>row[3])}
        ]
      },true);
      result.textContent='来源为用户导入 CSV · 分析组 '+counts[0]+' 县 · 可比县 '+counts[1]+' 县 · 基准年 '+(opening-1)+' 年。';
    } catch (error) {
      if (id!==request) return;
      plot.hidden = true;
      result.textContent=error.message;
    }
  };
  form.addEventListener('input',()=>{
    request++;
    plot.hidden = true;
    result.textContent='输入已更新，请重新计算。';
  });
  new ResizeObserver(()=>{if(!plot.hidden && plot.clientWidth)chart?.resize();}).observe(plot);
})();
