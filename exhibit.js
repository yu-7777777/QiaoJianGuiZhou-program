const plate=document.createElement('section');
plate.className='plate';
document.querySelector('#atlas').append(plate);
function drawPlate(){
 const [name,type,span]=bridges[current], stay=!!bridges[current][6], towers=[[126,474],[164,438],[149,451],[142,458],[153,447],[110,300,490]][current];
 const parts=stay?['桥塔','桥面梁','斜拉索']:['桥塔','加劲梁','主缆','吊索','锚碇'];
 const notes=['桥塔将索传来的压力传到基础。','梁承受车辆荷载，并沿跨向分配荷载。',stay?'斜拉索直接连接桥塔和梁，将梁上的荷载传至桥塔。':'主缆汇集各吊索的拉力，经索鞍支承在桥塔上。','吊索把加劲梁悬挂在主缆下，将梁的荷载向上传递。','两岸锚碇把主缆端部的拉力传入地基。'];
 function render(active){
 const path=(d,i,w)=>'<path d="'+d+'" fill="none" stroke="'+(active===i?'#ffce79':'#d8f2fa')+'" stroke-width="'+w+'"/>';
 const elevations=[[30,30],[20,33],[30,22],[34,34],[36,36],[30,16,32]][current];
 let ink=towers.map((x,i)=>path('M'+x+' 149V'+elevations[i],0,4)+path('M'+(x-5)+' 149h10',0,3)).join('')+path('M30 116H570',1,4);
 if(stay){
   towers.forEach((x,i)=>{
     for(const sign of [-1,1]){
       const next=towers[i+sign];
       const reach=next===undefined?Math.abs(x-(sign<0?34:566))*.93:Math.abs(next-x)*.48;
       for(let k=1;k<=12;k++)ink+=path('M'+x+' '+(elevations[i]+(12-k)*1.55)+'L'+(x+sign*reach*k/12)+' 114',2,.85);
     }
   });
 }else{
   const [left,right]=towers, top=elevations[0], sag=[68,0,0,55,61][current];
   ink+=path('M30 114L'+left+' '+top+'Q300 '+(top+2*sag)+' '+right+' '+top+'L570 114',2,2);
   for(let x=left+6;x<right;x+=7){const t=(x-left)/(right-left);ink+=path('M'+x+' '+(top+4*sag*t*(1-t))+'V115',3,.9)}
   ink+=path('M23 117h14m526 0h14',4,9);
 }
 plate.innerHTML='<h3>'+name+' · 结构立面</h3><svg viewBox="0 0 600 185" aria-label="结构示意立面">'+ink+'<path d="M'+towers[0]+' 153v10m0 -5H'+towers[1]+'m0 -5v10" stroke="#94bac8"/><text x="'+((towers[0]+towers[1])/2)+'" y="178" text-anchor="middle" fill="white" font-size="11">主跨 '+span+' m · 示意比例</text></svg>'+parts.map((p,i)=>'<button aria-pressed="'+(i===active)+'">'+p+'</button>').join(' ')+'<p>'+notes[active]+'</p>';
 const sheet=plate.querySelector('svg');
 const girders=Array.from({length:54},(_,i)=>'M'+(30+i*10)+' 118l5 6 5 -6').join('');
 sheet.insertAdjacentHTML('beforeend','<path d="'+girders+' M30 124H570" stroke="#a4c9db" fill="none" stroke-width=".85"/><path d="M18 134l47 -2 61 18 43 7 54 24m150 0 72 -26 65 -17 66 -7" stroke="#7baba4" fill="none"/>');
 const crop=active===0?[towers[0]-27,32,54,118]:active===1?[240,103,90,32]:active===4?[12,94,58,42]:[towers[0]+10,49,88,81];
 const cross='<svg viewBox="0 0 180 70"><g fill="none" stroke="#c9e5ed"><path d="M16 25h148v5H16z M19 31l24 24h94l24 -24 M43 55l24 -24 23 24 24 -24 23 24 M18 25v-8m144 8v-8"/><path stroke="#f7cb75" d="M50 7v13m-3 -5 3 5 3 -5m75 -8v13m-3 -5 3 5 3 -5"/></g></svg>';
 plate.insertAdjacentHTML('beforeend','<div class="insets"><figure><figcaption>横向构造 · 桥面受载示意</figcaption>'+cross+'</figure><figure><figcaption>局部放大 · '+parts[active]+'</figcaption><svg viewBox="'+crop.join(' ')+'">'+ink+'<path d="'+girders+'" fill="none" stroke="#badce9" stroke-width=".8"/></svg></figure><figure><figcaption>传力路径</figcaption><p>'+(stay?'桥面梁 → 斜拉索 → 桥塔 → 基础':'桥面 → 加劲梁 → 吊索 → 主缆 → 桥塔与锚碇')+'</p><small>结构教学示意 · 非施工图</small></figure></div>');
 const features=['青绿色门式桥塔 · 钢桁加劲梁','白色高低双塔 · 橙色钢桁梁','红色索塔与主梁 · 双侧扇形索面','双塔单跨 · 板桁结合加劲梁','深谷两岸锚固 · 长跨钢桁加劲梁','三塔连续索面 · 中塔最高 · 钻石形塔身'];
 const photo=window.bridgePhotos?.[name];
 const reference=current===0?'https://commons.wikimedia.org/wiki/File:Huajiang_Canyon_Bridge2.JPG':photo?.[1]||'https://www.cpanet.cn/detail_news_134444.html';
 const sectionView=current===5?'M60 64L41 38 60 5 79 38Z':stay?'M39 64L46 9M81 64L74 9M46 26H74':'M44 64V9H78V64M44 30H78';
 plate.insertAdjacentHTML('afterbegin','<div class="engineering-note"><svg viewBox="0 0 120 72" aria-label="索塔横向示意"><path d="'+sectionView+' M22 43H98" fill="none" stroke="#ffcf89" stroke-width="3"/></svg><div><b>'+features[current]+'</b><br>'+bridges[current][5]+'　·　'+bridges[current][4]+'　·　'+bridges[current][3]+' 通车　<a target="_blank" rel="noopener" href="'+reference+'">对照实桥照片</a></div></div>');
 plate.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>render(i))}
 render(0)}
drawPlate();new MutationObserver(drawPlate).observe(document.querySelector('#name'),{childList:true,subtree:true});
const hero=document.querySelector('.heroCopy');hero.querySelector('small').textContent='贵州山地交通 · 花江峡谷大桥';hero.querySelector('h1').insertAdjacentHTML('afterend','<svg width="240" height="25" viewBox="0 0 240 25" aria-hidden="true"><path d="M0 21H240M0 20L44 2Q120 38 196 2L240 20M44 0V24M196 0V24M65 11V21M90 17V21M150 17V21M175 11V21" fill="none" stroke="#f6d596" stroke-width="2"/></svg>');
const strip=document.createElement('article');strip.className='econStrip';strip.innerHTML='<h2>从关岭到贞丰</h2><p>花江峡谷两岸，同一跨谷路段的车程</p><svg viewBox="0 0 540 88" role="img" aria-label="通车前约120分钟，通车后约2分钟"><g fill="#243f49" font-size="16"><text x="0" y="25">通车前</text><text x="0" y="67">通车后</text><text x="406" y="25">约 120 分钟</text><text x="90" y="67">约 2 分钟</text></g><path d="M70 20H390" stroke="#536971" stroke-width="10"/><path d="M70 61h5.33" stroke="#bb542b" stroke-width="10"/></svg><p>贞丰县旅游收入　2024 年 42.00 亿元　→　2025 年 <b>45.26</b> 亿元</p><p>同期旅游收入增长约 7.8%。年度变化包含多种因素，无法单独识别大桥的影响。</p>';document.querySelector('#econ').prepend(strip);

const photoBand=document.createElement('figure');photoBand.className='tripPhoto';
photoBand.innerHTML='<img src="huajiang-reference.jpg" alt="花江峡谷大桥与两岸实景"><figcaption>花江峡谷大桥实景　·　Glabb / CC BY-SA 3.0</figcaption>';
$('journeyArt').before(photoBand);
const timer=document.createElement('div');timer.className='tripTimes';timer.innerHTML='<span>关岭出发</span><strong>峡谷绕行　约 120 分钟</strong><strong>桥面直达　约 2 分钟</strong><span>抵达贞丰</span>';photoBand.after(timer);
strip.innerHTML='<h2>从关岭到贞丰</h2><div class="comparisons"><section><h3>一次跨谷，少走约 118 分钟</h3><div class="minutes"><b>120</b> → <b>2</b> 分钟</div><div class="minuteGrid"></div><p>每格代表 2 分钟。金色一格是通车后的车程。</p></section><section><h3>贞丰县旅游收入</h3><div class="minutes"><b>+7.8%</b> 同比</div><svg viewBox="0 0 340 86"><path d="M46 54L280 28" stroke="#21786d" stroke-width="3"/><g fill="#174a46"><circle cx="46" cy="54" r="5"/><circle cx="280" cy="28" r="5"/></g><g fill="#183738" font-size="14"><text x="16" y="38">42.00 亿元</text><text x="240" y="17">45.26 亿元</text><text x="22" y="80">2024 年</text><text x="255" y="55">2025 年</text></g></svg><p>两年相差 3.26 亿元。年度变化包含多种因素。</p></section></div>';
strip.querySelector('.minuteGrid').innerHTML='<i></i>'.repeat(60);
