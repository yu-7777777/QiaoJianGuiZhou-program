(()=>{
const svgNS='http://www.w3.org/2000/svg';
function element(parent,name,attrs,text){const el=document.createElementNS(svgNS,name);Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));if(text)el.textContent=text;parent.append(el);return el}
const valley=(x)=>124+133*Math.exp(-((x-505)**2)/42000)+9*Math.sin(x*.026);
const ridge=$('ridges');
for(let layer=0;layer<5;layer++){
 const points=[];
 for(let x=0;x<=1000;x+=3){
 let y=layer===4?valley(x):74+layer*25+18*Math.sin(x*.012+layer*2)+11*Math.sin(x*.026-layer)+6*Math.cos(x*.052+layer*.8);
 points.push(x+','+y)}
 element(ridge,'path',{d:'M'+points.join(' L')+' L1000,300 L0,300Z',fill:['#bac8b5','#a2b7a2','#8aa18d','#6c8979','#456c62'][layer]})}
for(let i=1;i<26;i++){let d='';for(let x=0;x<=1000;x+=5)d+=(x?' L':'M')+x+','+(valley(x)+i*5+Math.sin(x*.018+i*.17)*i*.3);element(ridge,'path',{d,fill:'none',stroke:'#9cb3a0','stroke-width':.6,opacity:.54})}
const ink=$('bridgeInk');
function line(x,y,u,v,color,width){element(ink,'line',{x1:x,y1:y,x2:u,y2:v,stroke:color,'stroke-width':width})}
for(let x of [295,705]){line(x,39,x,valley(x),'#b9ab93',6);line(x+4,39,x+4,valley(x),'#696c5b',2)}
function cable(x){return x<295?118-(x-170)*79/125:x>705?39+(x-705)*79/125:39+62*(1-((x-500)/205)**2)}
for(let x=170;x<830;x+=5){line(x,cable(x),x+5,cable(x+5),'#935443',1.6);if(x%15===5)line(x,cable(x),x,118,'#766f5e',1)}
line(120,119,880,119,'#503d31',3);
const mix=$('roadMix'),path=$('routeInk'),scene=$('journey');let frame=0,phase='ready';
function altitude(t){const winding=(Math.sin(Math.PI*t)**1.2)*(99+26*Math.sin(t*18)+16*Math.sin(t*34));return 118+winding*(1-mix.value/100)}
function trace(fn){let d='';for(let i=0;i<=120;i++){let t=i/120;d+=(i?'L':'M')+(120+760*t)+','+fn(t)}path.setAttribute('d',d)}
function car(t){let p=path.getPointAtLength(path.getTotalLength()*t);$('traveller').setAttribute('transform','translate('+p.x+' '+p.y+')')}
function road(){trace(altitude);car(0);ink.style.opacity=.18+.82*mix.value/100}
mix.oninput=road;
function graph(){const plot=$('plot');plot.replaceChildren();const region=$('region').selectedIndex,concentrated=$('scenario').selectedIndex;
 const values=[96,98,100,...(region===2?[102,104]:region===0?(concentrated?[110,120]:[106,112]):(concentrated?[97,94]:[104,109]))];const y=v=>220-(v-90)*5;
 for(let v of [90,100,110,120]){element(plot,'path',{d:'M120 '+y(v)+'H880',stroke:'#adb9a6'});element(plot,'text',{x:78,y:y(v)+5},String(v))}
 for(let i=0;i<5;i++)element(plot,'text',{x:120+190*i,y:257,'text-anchor':'middle'},['前两期','前一期','2025.09 通车','后一期','后两期'][i]);
 element(plot,'polyline',{points:values.map((v,i)=>(120+i*190)+','+y(v)).join(' '),stroke:'#30675d','stroke-width':4,fill:'none'});
 values.forEach((v,i)=>element(plot,'circle',{cx:120+i*190,cy:y(v),r:5,fill:'#30675d'}));element(plot,'text',{x:120,y:36},'住宿间夜数指数 · 通车期 = 100 · 假设数据');
 $('journeyNote').textContent=$('region').value+'在该假设下由 100 变为 '+values[4]+'。切换地区比较。情景曲线仅用于理解分配效应。'}
function animate(duration,step,done){const start=performance.now();function tick(now){const t=Math.min(1,(now-start)/duration);step(t);if(t<1)frame=requestAnimationFrame(tick);else done()}frame=requestAnimationFrame(tick)}
function reset(){cancelAnimationFrame(frame);phase='ready';mix.disabled=false;$('ride').disabled=false;$('ride').textContent='出发';scene.classList.remove('chart');$('chartSettings').hidden=true;$('roadSettings').hidden=false;$('traveller').style.display='';$('restart').hidden=true;$('journeyTitle').textContent='跟一趟车，过峡谷。';$('journeyNote').textContent='拖动滑块比较同一起讫点的两条路线，再出发。路线为概念示意。';road()}
$('ride').onclick=()=>{if(phase!=='ready')return;phase='riding';mix.disabled=true;$('ride').disabled=true;$('ride').textContent='行驶中';$('restart').hidden=false;animate(3000,car,()=>{scene.classList.add('chart');$('traveller').style.display='none';$('journeyTitle').textContent='车到了，游客留下了吗？';graph();$('roadSettings').hidden=true;$('chartSettings').hidden=false;animate(720,p=>trace(t=>altitude(t)*(1-p)+232*p),()=>phase='chart')})};
$('restart').onclick=reset;$('region').onchange=$('scenario').onchange=graph;
$('inspectBridge').onclick=event=>{
  const button=event.currentTarget;
  if(window.openStructureModel) {
    openStructureModel(button);
  } else {
    const dialog=$('structureDialog');
    const photo=$('bridgePhoto').querySelector('img').cloneNode();
    $('structureDock').replaceChildren(photo);
    $('structurePart').hidden=true;
    $('structurePartLabel').hidden=true;
    $('structureNote').textContent='当前浏览器无法使用 WebGL，现显示花江峡谷大桥实桥影像。';
    dialog.showModal();
    placeAppDialog(dialog);
    dialog.addEventListener('close',()=>button.focus({preventScroll:true}),{once:true});
  }
};road();
})();
