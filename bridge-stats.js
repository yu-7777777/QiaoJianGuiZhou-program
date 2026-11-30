(() => {
  const year = $('bridgeYear');
  const rank = $('bridgeRank');
  const play = $('playYears');
  const number = new Intl.NumberFormat('zh-CN',{maximumFractionDigits:2});
  const entries = bridges.map(([name,,span,date,location],index) =>
    ({name,span,date,location,index,year:Number(date.slice(0,4))}));
  const spanSources = [
    'https://news.cctv.cn/2025/09/28/ARTIlYZXtEaNOb5XdC5r7o0N250928.shtml',
    'https://jt.guizhou.gov.cn/xwzx1/tzgg_5948486/202203/P020220315528184076840.pdf',
    'https://www.hbjmrh.gov.cn/2019/yw/rgdt/qydt/20800.htm',
    'https://nyj.guizhou.gov.cn/nyxgc/201704/t20170427_27677801.html',
    'https://nyj.guizhou.gov.cn/nyxgc/201704/t20170427_27677801.html',
    'https://wap.sasac.gov.cn/n2588025/n2588119/c13376164/content.html'
  ];
  const openingYears = [...new Set(entries.map(entry=>entry.year))].sort((a,b)=>a-b);
  const maxSpan = Math.max(...entries.map(entry=>entry.span));
  let timer;

  function mapUrl(entry) {
    const url = new URL('https://uri.amap.com/search');
    url.search = new URLSearchParams({keyword:entry.name,view:'map',src:'桥见贵州',callnative:'0'});
    return url.href;
  }

  for (const entry of entries) {
    const link = document.createElement('a');
    link.href = mapUrl(entry);
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = entry.name;
    $('mapLinks').append(link);
  }

  function renderRank() {
    const cutoff = year.valueAsNumber;
    const listed = entries.filter(entry=>entry.year<=cutoff).sort((a,b)=>b.span-a.span);
    $('yearSummary').textContent = '截至 '+cutoff+' 年 · 六桥中已通车 '+listed.length+' 座';
    rank.replaceChildren();
    for (const entry of listed) {
      const li = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.innerHTML = '<span class="rankName"></span><span class="rankTrack" aria-hidden="true"><i></i></span><span class="rankSpan"></span>';
      button.querySelector('.rankName').textContent = entry.name+' · '+entry.date;
      button.querySelector('.rankSpan').textContent = number.format(entry.span)+' 米';
      button.querySelector('i').style.width = (entry.span/maxSpan*100)+'%';
      button.onclick = () => {
        selectBridge(entry.index);
        $('atlas').scrollIntoView({block:'start',behavior:'smooth'});
      };
      li.append(button);
      rank.append(li);
    }
    for (const button of $('yearEvents').children) {
      const selected = Number(button.textContent)===cutoff;
      button.classList.toggle('on',selected);
      button.setAttribute('aria-pressed',String(selected));
    }
  }

  function stop() {
    clearInterval(timer);
    timer = undefined;
    play.textContent = '播放时间轴';
    play.setAttribute('aria-pressed','false');
  }

  function selectYear(value) {
    year.value = value;
    renderRank();
  }

  play.onclick = () => {
    if (timer !== undefined) {stop();return;}
    if (year.value === year.max) selectYear(year.min);
    play.textContent = '暂停时间轴';
    play.setAttribute('aria-pressed','true');
    timer = setInterval(() => {
      const next = year.valueAsNumber+1;
      selectYear(next);
      if (next >= Number(year.max)) stop();
    },450);
  };
  year.oninput = () => {stop();renderRank();};
  openingYears.forEach(value => {
    const button = document.createElement('button');
    button.textContent = value;
    button.onclick = () => {stop();selectYear(value);};
    $('yearEvents').append(button);
  });

  window.syncBridgeStats = () => {
    if (page!==0) stop();
    const entry = entries[current];
    const locationButton = document.querySelector('[data-amap]');
    locationButton.onclick = () => openBridgeLocation({...entry, area:entry.location}, locationButton);
    $('spanSource').href = spanSources[current];
  };
  window.syncBridgeStats();
  renderRank();

  const form = $('costInputs');
  function calculate() {
    const output = $('costResults');
    if (!form.checkValidity()) {output.textContent='请输入各项范围内的有效数值。';return;}
    const inputs = form.elements;
    const trips = inputs.traffic.valueAsNumber*365;
    const hours = trips*inputs.minutes.valueAsNumber/60;
    const timeCost = hours*inputs.value.valueAsNumber;
    const runningCost = trips*inputs.distance.valueAsNumber*inputs.rate.valueAsNumber;
    const metrics = [
      ['年节省车时',hours,'车小时'],['年节省时间成本',timeCost,'元'],
      ['年节省车辆运行成本',runningCost,'元'],['两项成本合计',timeCost+runningCost,'元']
    ];
    output.replaceChildren();
    for (const [label,value,unit] of metrics) {
      const term = document.createElement('dt');
      term.textContent = label;
      const amount = document.createElement('dd');
      amount.textContent = number.format(value)+' '+unit;
      output.append(term,amount);
    }
  }
  form.addEventListener('input',calculate);
  form.addEventListener('submit',event=>event.preventDefault());
  calculate();
})();
