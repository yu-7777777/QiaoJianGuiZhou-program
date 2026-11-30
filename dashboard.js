(() => {
  const report = 'https://news.cctv.cn/2025/09/28/ARTIlYZXtEaNOb5XdC5r7o0N250928.shtml';
  const citation = '<a class="darklink" href="' + report + '" target="_blank" rel="noopener">央视网 · 2025 年 9 月 28 日</a>';
  document.querySelectorAll('[data-view]').forEach(button => {
    button.onclick = () => openView(Number(button.dataset.view));
  });
  $('tripLink').onclick = () => $('journey').scrollIntoView({behavior:'smooth'});
  const types = [
    ['悬索桥','桥面由吊索挂在主缆上，主缆跨过塔顶并锚固于两岸。常见工序为架设主缆、安装吊索、分段吊装加劲梁。',0],
    ['斜拉桥','斜拉索将主梁的荷载直接传给桥塔。常用分节悬臂架设，逐段张拉索力、调整标高后合龙。',5],
    ['拱桥','拱肋以受压为主，将竖向荷载及水平推力传给两岸拱座。峡谷中可采用缆索吊装，分段拼装后合龙。'],
    ['梁桥','梁体通过弯曲跨越墩台之间的距离。现场可用预制梁架设，连续梁也可用挂篮分节浇筑。']
  ];
  $('typeText').innerHTML = '<span></span> <button id="typeExample">查看代表桥梁</button>';
  function showType(index) {
    const [label, explanation, bridge] = types[index];
    $('typeText').firstElementChild.textContent = explanation;
    $('typeExample').hidden = bridge === undefined;
    $('typeExample').onclick = () => {selectBridge(bridge);$('atlas').scrollIntoView({block:'start'});};
    [...$('typeButtons').children].forEach((button,i) => button.classList.toggle('on',i===index));
  }
  buttons('typeButtons',types.map(type=>type[0]),showType);
  showType(0);

  const directions = [
    ['西向 · 滇黔通道',8,63], ['西北向 · 贵黔通道',25,13], ['东北向 · 贵瓮通道',83,10],
    ['西南向 · 六安通道',27,90], ['南向 · 黔南通道',85,88]
  ];
  $('map').insertAdjacentHTML('afterbegin','<svg class="direction" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'+
    directions.map(([,x,y])=>'<path d="M59 48 Q'+x+' 48 '+x+' '+y+'" fill="none" stroke="currentColor" stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-dasharray="4 5" />').join('')+'</svg>');
  for(const [label,x,y] of [...directions,['贵阳枢纽',59,48]]) {
    const point = document.createElement('span');
    point.className = 'directionLabel';
    point.style.cssText = 'left:'+x+'%;top:'+y+'%';
    point.textContent=label;
    $('map').append(point);
  }

  $('evidence').innerHTML = '<div class="evidenceGrid">'+
    '<article><h3>花江大桥 · 已核对报道</h3><p>2025 年 9 月 28 日通车，主跨 1420 米，桥面距水面 625 米。报道给出的两岸车行时间由约 2 小时缩短至约 2 分钟。</p>'+citation+'</article>'+
    '<article><h3>桥梁工程 · 分项核验</h3><p>六座桥的主跨已对照公开资料。其余工程字段以方案 v2 和核验记录为准。施工说明以桥型通用工序为主。</p></article>'+
    '<article><h3>县域经济 · 待匹配统计数据</h3><p>当前证据说明跨谷通行改善。住宿、就业或收入的净变化需匹配通车县和可比县的同口径统计序列，再检验通车前趋势。</p></article></div>';
})();
