(() => {
  const report = 'https://news.cctv.cn/2025/09/28/ARTIlYZXtEaNOb5XdC5r7o0N250928.shtml';
  document.querySelectorAll('[data-view]').forEach(button => {
    button.onclick = () => openView(Number(button.dataset.view));
  });
  $('tripLink').onclick = () => $('journey').scrollIntoView({behavior:'smooth'});
  const types = [
    {
      name:'悬索桥', parts:'主缆、吊索、桥塔、锚碇、加劲梁',
      path:['桥面','加劲梁','吊索','主缆','桥塔与锚碇'],
      construction:'先建桥塔和锚碇，再架设主缆、安装吊索，最后分节吊装加劲梁并合龙。',
      terrain:'适合深谷、大河等不易在跨中设墩的长跨越。两岸需具备可靠的锚固条件。',
      examples:[
        ['花江峡谷大桥','关岭—贞丰',1420,'钢桁加劲梁由吊索悬挂在两根主缆下方。',report],
        ['坝陵河大桥','安顺关岭',1088,'大跨钢桁梁悬索桥，跨越坝陵河峡谷。','https://nyj.guizhou.gov.cn/nyxgc/201704/t20170427_27677801.html'],
        ['牂牁江特大桥','水城—晴隆一带',1080,'钢桁梁悬索桥，位于纳晴高速。','https://www.gggg.cn/xwzx/jtyw/20230523/20230523_659872.shtml'],
        ['峰林特大桥','黔西南兴义',550,'钢混叠合梁悬索桥，跨越马岭河峡谷。','https://www.gggg.cn/xwzx/jtyw/20240410/20240410_317792.shtml'],
      ],
    },
    {
      name:'斜拉桥', parts:'桥塔、斜拉索、主梁、桥塔基础',
      path:['桥面','主梁','斜拉索','桥塔','基础'],
      construction:'桥塔先施工，梁段常由桥塔向两侧对称悬臂架设。逐段张拉斜拉索、调整标高后合龙。',
      terrain:'适合较长跨径的山谷或河道。塔位需有可靠的基础条件，跨中可以少设或不设墩。',
      examples:[
        ['北盘江第一桥','贵州水城—云南宣威',720,'杭瑞高速双塔斜拉桥，跨越北盘江。','https://jt.guizhou.gov.cn/xwzx1/tzgg_5948486/202203/P020220315528184076840.pdf'],
        ['鸭池河大桥','黔西—清镇',800,'双塔斜拉体系承托钢桁梁，位于贵黔高速。','https://www.hbjmrh.gov.cn/2019/yw/rgdt/qydt/20800.htm'],
        ['平塘特大桥','黔南平塘',550,'三塔斜拉桥，中塔把桥面分成两个大跨。','https://wap.sasac.gov.cn/n2588025/n2588119/c13376164/content.html'],
      ],
    },
    {
      name:'拱桥', parts:'主拱肋、拱座、拱上立柱或吊杆、桥面',
      path:['桥面','立柱或吊杆','主拱肋','两岸拱座'],
      construction:'峡谷中的大跨拱肋可分节缆索吊装，用临时扣索定位。主拱合龙后，再安装拱上构件与桥面。',
      terrain:'两岸岩体稳固、谷底不便设墩时，拱座可利用岸坡承担拱肋传来的竖向力和水平推力。',
      examples:[
        ['乌江江界河大桥','黔南瓮安',330,'混凝土拱桥，跨越乌江。','https://en.wikipedia.org/wiki/Jiangjiehe_Bridge'],
        ['白水河特大桥','纳雍—织金',340,'上承式钢管拱桥，桥面位于主拱上方。','https://www.gggg.cn/xwzx/jtyw/20230523/20230523_659872.shtml'],
        ['沪昆高铁北盘江特大桥','关岭—晴隆',445,'上承式劲性骨架钢筋混凝土拱桥，承载高速铁路。','https://civil.swjtu.edu.cn/info/1152/15954.htm'],
      ],
    },
    {
      name:'梁桥', parts:'主梁、桥墩、桥台、支座或墩梁连接',
      path:['桥面','主梁','桥墩与桥台','基础'],
      construction:'短跨可预制梁段后架设。大跨连续梁和连续刚构常用挂篮逐节悬浇，再进行跨中合龙。',
      terrain:'可通过多跨布置跨越河谷。连续刚构把部分墩与梁连成整体，也可用于有高墩的深谷。',
      examples:[
        ['六广河大桥','修文—黔西',240,'贵毕公路连续箱梁跨越六广河。','https://en.wikipedia.org/wiki/Liuguanghe_Bridge'],
        ['六枝特大桥','六枝特区',320,'预应力混凝土空腹式连续刚构，属于梁式体系。','https://www.cggc.cn/art/2025/10/1/art_7370_2528608.html'],
      ],
    },
  ];

  const examples=$('typeExamples');
  const exampleButton=$('typeExample');
  let activeType;
  function showType(index, render = true) {
    activeType=types[index];
    if(render) showTypeModel(index);
    $('typeText').querySelector('[data-type-parts]').textContent=activeType.parts;
    $('typeText').querySelector('[data-type-building]').textContent=activeType.construction;
    $('typeText').querySelector('[data-type-site]').textContent=activeType.terrain;
    $('typePath').replaceChildren(...activeType.path.map(part=>{
      const item=document.createElement('li');
      item.textContent=part;
      return item;
    }));
    [...$('typeButtons').children].forEach((button,i)=>{
      button.classList.toggle('on',i===index);
      button.setAttribute('aria-pressed',String(i===index));
    });
  }
  exampleButton.onclick=()=>{
    examples.querySelector('h2').textContent=activeType.name+' · 代表桥梁';
    $('typeExampleList').replaceChildren(...activeType.examples.map(([name,area,span,details,source])=>{
      const card=document.createElement('article');
      card.innerHTML='<h3></h3><strong></strong><p></p><a target="_blank" rel="noopener noreferrer">资料出处</a>';
      card.querySelector('h3').textContent=name;
      card.querySelector('strong').textContent=area+' · 主跨 '+span.toLocaleString('zh-CN')+' 米';
      card.querySelector('p').textContent=details;
      card.querySelector('a').href=source;
      const photo=window.bridgePhotos[name];
      if(photo) {
        const [file,reference,author,license]=photo;
        const details=document.createElement('details');
        details.className='example-photo';
        details.innerHTML='<summary>查看实桥照片</summary><figure><img loading="lazy"><figcaption><a target="_blank" rel="noopener noreferrer"></a></figcaption></figure>';
        const image=details.querySelector('img');
        image.alt=name+'实桥照片';
        details.addEventListener('toggle',()=>{
          if(details.open && !image.getAttribute('src')) {
            const bundled=document.querySelector('img[alt*="花江峡谷大桥"]');
            image.src=file==='huajiang-reference.jpg' && bundled ? bundled.src : file;
          }
        });
        const credit=details.querySelector('a');
        credit.href=reference;
        credit.textContent=author+' · Wikimedia Commons（缩放）';
        const terms=document.createElement('a');
        terms.target='_blank';
        terms.rel='noopener noreferrer';
        terms.href='https://creativecommons.org/licenses/by-sa/3.0/';
        terms.textContent=license;
        credit.after(' · ',terms);
        image.addEventListener('error',()=>{
          image.hidden=true;
          credit.textContent='照片暂未加载 · '+credit.textContent;
        },{once:true});
        card.append(details);
      }
      return card;
    }));
    examples.showModal();
    placeAppDialog(examples);
  };
  examples.addEventListener('close',()=>exampleButton.focus({preventScroll:true}));
  buttons('typeButtons',types.map(type=>type.name),showType);
  const typeDisplay = new IntersectionObserver(entries=>{
    if (!entries.some(entry=>entry.isIntersecting)) return;
    showType([...$('typeButtons').children].findIndex(button=>button.getAttribute('aria-pressed')==='true'));
    typeDisplay.disconnect();
  });
  showType(0, false);
  typeDisplay.observe($('typeModel'));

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

})();
