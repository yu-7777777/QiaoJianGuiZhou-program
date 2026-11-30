(()=>{
const canvas=$('hero'),hint=document.querySelector('.hint'),buttons=[...$('angles').children];
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true})}catch(e){canvas.hidden=true;$('angles').hidden=true;return}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.17;
const world=new THREE.Scene(),camera=new THREE.PerspectiveCamera(38,1,.1,1100);
world.fog=new THREE.FogExp2(0x244751,.00085);
world.add(new THREE.HemisphereLight(0xd9efff,0x667466,1.25));
const sun=new THREE.DirectionalLight(0xffdfb7,2.55);
sun.position.set(-86,134,62);
world.add(sun);
const rim=new THREE.DirectionalLight(0x93dedf,1.1);
rim.position.set(80,44,-80);
world.add(rim);
const raw=Uint8Array.from(atob($('asset').textContent),x=>x.charCodeAt(0)),dv=new DataView(raw.buffer),len=dv.getUint32(12,true),doc=JSON.parse(new TextDecoder().decode(raw.subarray(20,20+len))),start=28+len;
const colors={Truss:0xb74433,Rail:0xcfd6cd,MainCable:0xa74438,Hangers:0x7f5448,Tower:0xd9dbce,Anchorage:0xa3ab9f,Road:0x33393d,Markings:0xf3dfab},parts={};
function attr(id){let acc=doc.accessors[id],view=doc.bufferViews[acc.bufferView],ctor={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[acc.componentType],size={SCALAR:1,VEC3:3}[acc.type];return new THREE.BufferAttribute(new ctor(raw.buffer,start+(view.byteOffset||0)+(acc.byteOffset||0),acc.count*size),size)}
for(let mesh of doc.meshes){let mat=new THREE.MeshStandardMaterial({color:colors[mesh.name],roughness:mesh.name==="Truss"?.48:.81,metalness:mesh.name==="Truss"?.24:.02,side:THREE.DoubleSide});parts[mesh.name]=mat;for(let p of mesh.primitives){let geo=new THREE.BufferGeometry();geo.setAttribute('position',attr(p.attributes.POSITION));geo.setIndex(attr(p.indices));geo.computeVertexNormals();world.add(new THREE.Mesh(geo,mat))}}
function channelCenter(z){return 10*Math.sin(z*.018)}
function height(x,z){
  const distance=Math.abs(x-channelCenter(z));
  const wall=THREE.MathUtils.smoothstep(distance,12,76);
  const rock=2.1*Math.sin(x*.21+z*.07)+1.1*Math.cos(z*.43-x*.29)+.6*Math.sin(z*.87+x*.85);
  const shoulder=Math.max(0,distance-94)*(.25+.13*Math.cos(z*.065));
  return -64+wall*(55+6*Math.sin(z*.06)+rock)+shoulder;
}
const ground=new THREE.PlaneGeometry(226,78,180,62);
ground.rotateX(-Math.PI/2);
const pts=ground.attributes.position,cols=[];
const rockColor=new THREE.Color(0x887e67), foliageColor=new THREE.Color(0x335b4a), stone=new THREE.Color();
for(let i=0;i<pts.count;i++){
  const x=pts.getX(i), z=pts.getZ(i), rawHeight=height(x,z);
  const y=rawHeight+.28*Math.sin(rawHeight*2.6);
  pts.setY(i,y);
  const slope=Math.hypot(height(x+1,z)-rawHeight,height(x,z+1)-rawHeight);
  const canopy=THREE.MathUtils.clamp(.92-slope*.65+Math.sin(x*.28)*Math.cos(z*.29)*.22,0,1);
  stone.copy(rockColor).lerp(foliageColor,canopy);
  stone.offsetHSL(.009*Math.sin(z+x),0,.029*Math.cos(rawHeight*1.25)+.022*Math.sin(x*19+z*23));
  cols.push(stone.r,stone.g,stone.b);
}
ground.setAttribute('color',new THREE.Float32BufferAttribute(cols,3));
ground.computeVertexNormals();
world.add(new THREE.Mesh(ground,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.96})));
const waterGeometry=new THREE.PlaneGeometry(226,78);
const waterMaterial=new THREE.MeshStandardMaterial({color:0x28696d,roughness:.34,metalness:.18});
const ripple=document.createElement('canvas');
ripple.width=ripple.height=128;
const ctx=ripple.getContext('2d');
ctx.fillStyle='#808080';ctx.fillRect(0,0,128,128);
for(let i=0;i<42;i++){
  const y=(i*29)%128;
  ctx.strokeStyle=i%2?'#9a9a9a':'#686868';
  ctx.beginPath();ctx.moveTo(0,y);ctx.bezierCurveTo(41,y+5,86,y-5,128,y);ctx.stroke();
}
const waves=new THREE.CanvasTexture(ripple);
waves.wrapS=waves.wrapT=THREE.RepeatWrapping;
waves.repeat.set(8,12);
waterMaterial.bumpMap=waves;
waterMaterial.bumpScale=.12;
const water=new THREE.Mesh(waterGeometry,waterMaterial);
water.rotation.x=-Math.PI/2;water.position.y=-61;world.add(water);
// Exposed edges of the relief show schematic limestone layers.
const edgeVertices=[],edgeColors=[];
function edgePoint(x,z,fraction){
 const h=height(x,z);
 const top=h+.28*Math.sin(h*2.6);
 return [x,-68+(top+68)*fraction,z];
}
for(const [x,z,dx,dz,count] of [[-113,-39,1,0,226],[-113,39,1,0,226],[-113,-39,0,1,78],[113,-39,0,1,78]]){
 for(let i=0;i<count;i++)for(let j=0;j<18;j++){
  const left=x+i*dx,front=z+i*dz;
  const a=edgePoint(left,front,j/18),b=edgePoint(left+dx,front+dz,j/18);
  const c=edgePoint(left+dx,front+dz,(j+1)/18),d=edgePoint(left,front,(j+1)/18);
  const tone=new THREE.Color([0x495953,0x59615a,0x58625b,0x657069][j%4]);
  for(const point of [a,b,c,a,c,d]){edgeVertices.push(...point);edgeColors.push(tone.r,tone.g,tone.b)}
 }
}
const cut=new THREE.BufferGeometry();cut.setAttribute('position',new THREE.Float32BufferAttribute(edgeVertices,3));cut.setAttribute('color',new THREE.Float32BufferAttribute(edgeColors,3));cut.computeVertexNormals();world.add(new THREE.Mesh(cut,new THREE.MeshStandardMaterial({vertexColors:true,side:THREE.DoubleSide})));
const car=new THREE.Group();function block(l,h,w,y,color){let m=new THREE.Mesh(new THREE.BoxGeometry(l,h,w),new THREE.MeshStandardMaterial({color}));m.position.y=y;car.add(m)}block(2,.38,.82,.69,0xe9ba54);block(.98,.35,.73,1,0x283e42);world.add(car);car.position.z=1;
let shot=0,az=.49,el=.26,dist=248,target=new THREE.Vector3(0,-11,0),focus=new THREE.Vector3(),clock=0,prev=0,drag=null,size='',stage=-1;
const sequence=[['Road','车辆荷载作用于桥面'],['Truss','钢桁加劲梁分配局部荷载'],['Hangers','吊索受拉，将荷载传至主缆'],['MainCable','主缆受拉，将索力传向塔顶和两岸'],['Tower','桥塔承压，将荷载传给基础'],['Anchorage','锚碇抵抗主缆端部拉力']];
function highlight(names){for(let [n,m] of Object.entries(parts))m.emissive.setHex(names.includes(n)?0xda7323:0)}
function choose(i){shot=i;az=[-.33,.87,.22][i];el=[.32,-.16,.20][i];dist=[197,17,219][i];focus.set(i===1?17:0,i===1?-1.25:-20,0);stage=-1;clock=0;$('part').value='全桥视图';highlight([]);buttons.forEach((b,j)=>b.classList.toggle('on',i===j));hint.textContent=i===2?sequence[0][1]:'拖动环绕 · 滚轮缩放 · 桥型复原示意';if(i===2){moving=true;$('play').textContent='Ⅱ 暂停'}}
buttons.forEach((b,i)=>b.onclick=()=>choose(i));$('part').addEventListener('change',()=>{if(current)return;const part=$('part').selectedIndex;if(shot===2)choose(0);$('part').selectedIndex=part;highlight([[],['Hangers','MainCable'],['Tower'],['Road']][part])});
window.syncHero=()=>{canvas.hidden=!!current;$('scene').hidden=!current;$('angles').hidden=!!current;if(current)hint.textContent='拖动旋转 · 三维结构示意';else if(shot!==2)hint.textContent='拖动环绕 · 滚轮缩放 · 桥型复原示意'};
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};canvas.onpointermove=e=>{if(drag){az-=(e.clientX-drag[0])*.008;el=Math.max(-.35,Math.min(1.25,el+(e.clientY-drag[1])*.005));drag=[e.clientX,e.clientY]}};canvas.onpointerup=canvas.onpointercancel=()=>drag=null;canvas.onwheel=e=>{e.preventDefault();dist=Math.min(450,Math.max(6,dist*Math.exp(e.deltaY*.001)))};
choose(0);target.copy(focus);camera.position.set(-65,45,176);window.heroReady=true;syncHero();
function draw(ms){requestAnimationFrame(draw);let dt=Math.min(.05,(ms-prev)/1000);prev=ms;if((page!==0&&page!==3)||current||document.hidden)return;let w=canvas.clientWidth,h=canvas.clientHeight;if(size!==w+','+h){size=w+','+h;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}if(moving){clock+=dt;waves.offset.y=clock*.014;if(!drag&&shot===0)az+=dt*.005}if(shot===2){let n=Math.floor(clock/2.3)%6;if(stage!==n){stage=n;highlight([sequence[n][0]]);hint.textContent=sequence[n][1]}}
car.position.x=shot===1?17+6*Math.sin(clock*.5):(-58+(clock*5)%120);target.lerp(focus,.08);let radius=dist*(shot!==1?Math.max(1,1.65/camera.aspect):1);camera.position.lerp(new THREE.Vector3(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)).multiplyScalar(radius).add(target),.075);camera.lookAt(target);renderer.render(world,camera)}requestAnimationFrame(draw);
})();
