(()=>{
const canvas=$('hero'),hint=document.querySelector('.hint'),buttons=[...$('angles').children];
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true})}catch(e){canvas.hidden=true;$('angles').hidden=true;return}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));
const world=new THREE.Scene(),camera=new THREE.PerspectiveCamera(38,1,.1,1100);
world.background=new THREE.Color(0x152d35);world.fog=new THREE.FogExp2(0x152d35,.00065);
world.add(new THREE.HemisphereLight(0xfff4d9,0x586c66,2.1));const sun=new THREE.DirectionalLight(0xffead6,1.9);sun.position.set(-100,150,80);world.add(sun);
const raw=Uint8Array.from(atob($('asset').textContent),x=>x.charCodeAt(0)),dv=new DataView(raw.buffer),len=dv.getUint32(12,true),doc=JSON.parse(new TextDecoder().decode(raw.subarray(20,20+len))),start=28+len;
const colors={Truss:0xb73522,Rail:0xcfd6ca,MainCable:0xc94431,Hangers:0x724a36,Tower:0xd3cdb9,Anchorage:0x9c9b89,Road:0x454849,Markings:0xfbe6af},parts={};
function attr(id){let acc=doc.accessors[id],view=doc.bufferViews[acc.bufferView],ctor={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[acc.componentType],size={SCALAR:1,VEC3:3}[acc.type];return new THREE.BufferAttribute(new ctor(raw.buffer,start+(view.byteOffset||0)+(acc.byteOffset||0),acc.count*size),size)}
for(let mesh of doc.meshes){let mat=new THREE.MeshStandardMaterial({color:colors[mesh.name],roughness:.75,side:THREE.DoubleSide});parts[mesh.name]=mat;for(let p of mesh.primitives){let geo=new THREE.BufferGeometry();geo.setAttribute('position',attr(p.attributes.POSITION));geo.setIndex(attr(p.indices));geo.computeVertexNormals();world.add(new THREE.Mesh(geo,mat))}}
function height(x,z){let channel=10*Math.sin(z*.018),d=Math.abs(x-channel),wall=Math.min(1,Math.max(0,(d-17)/57)),rug=(Math.sin(x*.21+z*.07)+Math.cos(z*.16-x*.13))*2.1;return -64+wall*(55+7*Math.sin(z*.042)+rug)+Math.max(0,d-95)*(.24+.11*Math.cos(z*.03))+9*Math.sin(z*.054)*wall}
const ground=new THREE.PlaneGeometry(226,78,226,78);ground.rotateX(-Math.PI/2);const pts=ground.attributes.position,cols=[],stone=new THREE.Color();
for(let i=0;i<pts.count;i++){let x=pts.getX(i),z=pts.getZ(i),y=Math.floor(height(x,z)/2.1)*2.1;pts.setY(i,y);let slope=Math.abs(height(x+2,z)-y)/2;stone.set(slope>.82?0x929080:0x547469);stone.offsetHSL(.012*Math.sin(z+x),0,.035*Math.sin(y*1.2)+.02*Math.sin(x*19+z*23));cols.push(stone.r,stone.g,stone.b)}
ground.setAttribute('color',new THREE.Float32BufferAttribute(cols,3));ground.computeVertexNormals();world.add(new THREE.Mesh(ground,new THREE.MeshStandardMaterial({vertexColors:true,flatShading:true})));
const water=new THREE.Mesh(new THREE.PlaneGeometry(226,78),new THREE.MeshStandardMaterial({color:0x31868c,roughness:.24}));water.rotation.x=-Math.PI/2;water.position.y=-61;world.add(water);
// Exposed edges of the relief show schematic limestone layers.
const edgeVertices=[],edgeColors=[];
function edgePoint(x,z,fraction){
 const top=Math.floor(height(x,z)/2.1)*2.1;
 return [x,-68+(top+68)*fraction,z];
}
for(const [x,z,dx,dz,count] of [[-113,-39,1,0,226],[-113,39,1,0,226],[-113,-39,0,1,78],[113,-39,0,1,78]]){
 for(let i=0;i<count;i++)for(let j=0;j<18;j++){
  const left=x+i*dx,front=z+i*dz;
  const a=edgePoint(left,front,j/18),b=edgePoint(left+dx,front+dz,j/18);
  const c=edgePoint(left+dx,front+dz,(j+1)/18),d=edgePoint(left,front,(j+1)/18);
  const tone=new THREE.Color([0xa99b8a,0xc1b5a1,0xb2aa97,0xc6bdaa][j%4]);
  for(const point of [a,b,c,a,c,d]){edgeVertices.push(...point);edgeColors.push(tone.r,tone.g,tone.b)}
 }
}
const cut=new THREE.BufferGeometry();cut.setAttribute('position',new THREE.Float32BufferAttribute(edgeVertices,3));cut.setAttribute('color',new THREE.Float32BufferAttribute(edgeColors,3));cut.computeVertexNormals();world.add(new THREE.Mesh(cut,new THREE.MeshStandardMaterial({vertexColors:true,side:THREE.DoubleSide})));
const car=new THREE.Group();function block(l,h,w,y,color){let m=new THREE.Mesh(new THREE.BoxGeometry(l,h,w),new THREE.MeshStandardMaterial({color}));m.position.y=y;car.add(m)}block(2,.38,.82,.69,0xe9ba54);block(.98,.35,.73,1,0x283e42);world.add(car);car.position.z=1;
let shot=0,az=.49,el=.26,dist=248,target=new THREE.Vector3(0,-11,0),focus=new THREE.Vector3(),clock=0,prev=0,drag=null,size='',stage=-1;
const sequence=[['Road','车辆荷载作用于桥面'],['Truss','钢桁加劲梁分配局部荷载'],['Hangers','吊索受拉，将荷载传至主缆'],['MainCable','主缆受拉，将索力传向塔顶和两岸'],['Tower','桥塔承压，将荷载传给基础'],['Anchorage','锚碇抵抗主缆端部拉力']];
function highlight(names){for(let [n,m] of Object.entries(parts))m.emissive.setHex(names.includes(n)?0xda7323:0)}
function choose(i){shot=i;az=[-.46,.78,.24][i];el=[.39,-.10,.18][i];dist=[220,19,219][i];focus.set(i===1?18:0,i===1?-.8:-21,0);stage=-1;clock=0;$('part').value='全桥视图';highlight([]);buttons.forEach((b,j)=>b.classList.toggle('on',i===j));hint.textContent=i===2?sequence[0][1]:'拖动环绕 · 滚轮缩放 · 桥型复原示意';if(i===2){moving=true;$('play').textContent='Ⅱ 暂停'}}
buttons.forEach((b,i)=>b.onclick=()=>choose(i));$('part').addEventListener('change',()=>{if(current)return;if(shot===2)choose(0);highlight([[],['Hangers','MainCable'],['Tower'],['Road']][$('part').selectedIndex])});
window.syncHero=()=>{canvas.hidden=!!current;$('scene').hidden=!current;$('angles').hidden=!!current;if(current)hint.textContent='拖动旋转 · 三维结构示意';else if(shot!==2)hint.textContent='拖动环绕 · 滚轮缩放 · 桥型复原示意'};
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};canvas.onpointermove=e=>{if(drag){az-=(e.clientX-drag[0])*.008;el=Math.max(-.35,Math.min(1.25,el+(e.clientY-drag[1])*.005));drag=[e.clientX,e.clientY]}};canvas.onpointerup=canvas.onpointercancel=()=>drag=null;canvas.onwheel=e=>{e.preventDefault();dist=Math.min(450,Math.max(6,dist*Math.exp(e.deltaY*.001)))};
choose(0);target.copy(focus);camera.position.set(-90,68,185);window.heroReady=true;syncHero();
function draw(ms){requestAnimationFrame(draw);let dt=Math.min(.05,(ms-prev)/1000);prev=ms;if((page!==0&&page!==3)||current||document.hidden)return;let w=canvas.clientWidth,h=canvas.clientHeight;if(size!==w+','+h){size=w+','+h;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}if(moving){clock+=dt;if(!drag&&shot===0)az+=dt*.009}if(shot===2){let n=Math.floor(clock/2.3)%6;if(stage!==n){stage=n;highlight([sequence[n][0]]);hint.textContent=sequence[n][1]}}
car.position.x=shot===1?17+6*Math.sin(clock*.5):(-58+(clock*5)%120);target.lerp(focus,.08);let radius=dist*(shot!==1?Math.max(1,1.65/camera.aspect):1);camera.position.lerp(new THREE.Vector3(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)).multiplyScalar(radius).add(target),.075);camera.lookAt(target);renderer.render(world,camera)}requestAnimationFrame(draw);
})();
