(() => {
  const canvas = $('hero');
  const frame = canvas.closest('.frame');
  const hint = frame.querySelector('.hint');
  const views = [...$('angles').querySelectorAll('button')];
  const photo = $('bridgePhoto');
  $('photoOpen').onclick = () => photo.showModal();
  $('photoClose').onclick = () => photo.close();
  photo.addEventListener('click', event => {
    if(event.target===photo) photo.close();
  });
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({canvas, antialias:true, alpha:true});
  } catch {
    const preview = $('heroFallback');
    preview.style.backgroundImage = 'url("' + photo.querySelector('img').src + '")';
    canvas.hidden = true;
    $('angles').hidden = true;
    $('heroZoom').hidden = true;
    window.heroReady = true;
    window.syncHero = () => {
      frame.classList.toggle('heroFallbackActive', !current);
      $('photoOpen').hidden = Boolean(current);
      preview.hidden = Boolean(current);
      $('scene').hidden = !current;
      hint.textContent = current ? '拖动旋转 · 三维结构示意' :
        '实桥影像 · 三维交互需要浏览器支持 WebGL';
    };
    window.syncHero();
    return;
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2.5));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.localClippingEnabled = true;

  const world = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, .2, 1400);
  world.fog = new THREE.FogExp2(0xa8c0c1, .00155);
  world.add(new THREE.HemisphereLight(0xc5e4ff, 0x596b56, 1.12));
  const sun = new THREE.DirectionalLight(0xffdfb7, 2.55);
  sun.position.set(-86,134,62);
  world.add(sun);
  const rim = new THREE.DirectionalLight(0x9ccfff, .64);
  rim.position.set(80,44,-80);
  world.add(rim);

  const bridge = new THREE.Group();
  world.add(bridge);
  const raw = Uint8Array.from(atob($('asset').textContent), x => x.charCodeAt(0));
  const jsonSize = new DataView(raw.buffer).getUint32(12, true);
  const model = JSON.parse(new TextDecoder().decode(raw.subarray(20,20+jsonSize)));
  const colors = {Truss:0x3b86b8,Rail:0xb8c7d1,MainCable:0x9eafb4,Hangers:0x9aa7a7,
    Tower:0x43bbba,Anchorage:0x9f9f8c,Road:0x404750,Markings:0xf1e4c4};
  const materials = {};
  const pickable = [];
  function attribute(index) {
    const accessor = model.accessors[index];
    const view = model.bufferViews[accessor.bufferView];
    const Typed = {5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[accessor.componentType];
    const size = {SCALAR:1,VEC3:3}[accessor.type];
    const offset = 28 + jsonSize + (view.byteOffset || 0) + (accessor.byteOffset || 0);
    return new THREE.BufferAttribute(new Typed(raw.buffer, offset, accessor.count * size), size);
  }
  for (const piece of model.meshes) {
    const steel = piece.name === 'Truss';
    const material = new THREE.MeshStandardMaterial({color:colors[piece.name],
      roughness:steel ? .47 : .82, metalness:steel ? .26 : .05, side:THREE.DoubleSide});
    materials[piece.name] = material;
    for (const primitive of piece.primitives) {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', attribute(primitive.attributes.POSITION));
      geometry.setAttribute('normal', attribute(primitive.attributes.NORMAL));
      geometry.setIndex(attribute(primitive.indices));
      const mesh = new THREE.Mesh(geometry, material);
      mesh.name = piece.name;
      bridge.add(mesh);
      pickable.push(mesh);
    }
  }

  // Attach hardware to the actual hanger endpoints in the embedded model.
  const fittings = new Map();
  const vertices = bridge.children.find(mesh=>mesh.name==='Hangers').geometry.attributes.position;
  for(let i=0;i<vertices.count;i++){
    const x=Math.round(vertices.getX(i)), side=Math.sign(vertices.getZ(i));
    const key=x+','+side;
    const top=Math.max(vertices.getY(i), fittings.get(key)?.y ?? -Infinity);
    fittings.set(key,{x,y:top,z:side*2.25});
  }
  function hardware(name, entries){
    const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(),materials[name],entries.length);
    const transform=new THREE.Object3D();
    entries.forEach(([x,y,z,w,h,l],i)=>{
      transform.position.set(x,y,z); transform.scale.set(w,h,l);
      transform.updateMatrix();mesh.setMatrixAt(i,transform.matrix);
    });
    mesh.name=name;bridge.add(mesh);pickable.push(mesh);
  }
  hardware('Hangers',[...fittings.values()].flatMap(({x,y,z})=>[
    [x,y,z,.46,.42,.55],[x,.18,z,.5,.64,.33]
  ]));
  const frames=[],markings=[];
  for(let x=-108;x<=108;x+=3){
    frames.push([x,-1.97,0,.16,.27,4.65]);
    for(const z of [-2.23,2.23])frames.push([x,-1.94,z,.47,.45,.14]);
  }
  for(const z of [-1.91,1.91])markings.push([0,.448,z,219,.013,.07]);
  hardware('Truss',frames);hardware('Markings',markings);
  const capture=document.createElement('button');
  capture.textContent='保存 4K 视图';capture.type='button';
  capture.style.cssText='position:absolute;right:12px;top:96px;background:#13343c;color:white;z-index:3;font-size:14px';
  frame.append(capture);
  capture.onclick=()=>{
    const ratio=renderer.getPixelRatio(),aspect=camera.aspect;
    const size=renderer.getSize(new THREE.Vector2());
    try{
      camera.aspect=16/9;camera.updateProjectionMatrix();
      renderer.setPixelRatio(1);renderer.setSize(3840,2160,false);
      renderer.render(world,camera);
      const link=document.createElement('a');
      link.download=bridges[current][0]+'-3840x2160.png';
      link.href=canvas.toDataURL('image/png');link.click();
    }finally{
      renderer.setPixelRatio(ratio);renderer.setSize(size.x,size.y,false);
      camera.aspect=aspect;camera.updateProjectionMatrix();renderer.render(world,camera);
    }
  };
  const models = [{group:bridge,materials,pickable,type:'suspension'}];
  let active = models[0];
  let activeIndex = 0;
  const structureDialog = $('structureDialog');
  const structurePart = $('structurePart');
  const structureNote = $('structureNote');

  const riverLevel = -62.5;
  const cutZ = 8;
  const clip = new THREE.Plane(new THREE.Vector3(0,0,-1),cutZ);
  const gorge = z => 18*Math.sin(z*.014) + 3*Math.sin(z*.045);
  function landNoise(x,z){
    const ix=Math.floor(x),iz=Math.floor(z);
    function value(a,b){
      let n=Math.imul(a,374761393)^Math.imul(b,668265263);
      n=Math.imul(n^(n>>>13),1274126177);
      return ((n^(n>>>16))>>>0)/2147483648-1;
    }
    const smooth=t=>t*t*(3-2*t);
    const tx=smooth(x-ix),tz=smooth(z-iz);
    const mix=THREE.MathUtils.lerp;
    return mix(mix(value(ix,iz),value(ix+1,iz),tx),mix(value(ix,iz+1),value(ix+1,iz+1),tx),tz);
  }
  const ridgeWeight = distance => THREE.MathUtils.smoothstep(distance,20,70);
  function terrainHeight(x,z) {
    const offset = x-gorge(z);
    const distance = Math.abs(offset);
    const side = Math.sign(offset);
    const bank = THREE.MathUtils.smoothstep(distance, 7, 18);
    const wall = THREE.MathUtils.smoothstep(distance, 15, 78+side*7);
    const hills = THREE.MathUtils.smoothstep(distance, 88, 160);
    const broad = 10*Math.sin(z*.031+side*1.92) + 4*Math.cos(x*.098+z*.12);
    const warp=landNoise(x*.017,z*.017);
    const ridge=1-Math.abs(landNoise(x*.045+warp,z*.031))*1.6;
    const joint=landNoise(x*.091+warp,z*.056);
    const facets=9*(ridge-.65)*ridgeWeight(distance)+4*landNoise(x*.12,z*.095)
      +1.8*landNoise(x*.28,z*.26)-3*Math.exp(-joint*joint*95);
    const approach = 1-THREE.MathUtils.smoothstep(Math.abs(z), 2, 13);
    const base = -65+bank*6+wall*(48+broad+facets)+hills*(16+9*Math.sin(z*.035+x*.039));
    return THREE.MathUtils.lerp(base, -.68 + Math.min(5, (distance-109)*.07),
      approach * THREE.MathUtils.smoothstep(distance, 88, 109));
  }
  const ground = new THREE.PlaneGeometry(580, 630, 430, 400);
  ground.rotateX(-Math.PI/2);
  const points = ground.attributes.position;
  const soil = new THREE.Color(0x625f54), forest = new THREE.Color(0x204b2e);
  const bare = new THREE.Color(0x928c7e), color = new THREE.Color();
  const shades = [];
  for (let i=0;i<points.count;i++) {
    const x = points.getX(i), z = points.getZ(i), y = terrainHeight(x,z);
    points.setY(i, y);
    // Project along the valley and across tilted beds so the cliff face retains texel density.
    ground.attributes.uv.setXY(i,(z+.28*x)/17,(y+.21*x+.09*z)/14);
    const slope = Math.hypot(terrainHeight(x+1,z)-y, terrainHeight(x,z+1)-y);
    const foliage = THREE.MathUtils.clamp(.93-slope*.56+.20*Math.sin(x*.33)*Math.sin(z*.37),0,1);
    color.copy(soil).lerp(bare, THREE.MathUtils.clamp((slope-.8)*.5,0,.75)).lerp(forest,foliage);
    color.offsetHSL(.012*Math.sin(x*.14+z*.17), .02*Math.sin(z+x),
      .036*Math.sin(y*.87+z*.22) + .029*Math.sin(x*19+z*23));
    shades.push(color.r,color.g,color.b);
  }
  ground.setAttribute('color', new THREE.Float32BufferAttribute(shades,3));
  ground.computeVertexNormals();
  const landMaterial = new THREE.MeshStandardMaterial({vertexColors:true, roughness:1});
  // Periodic noise keeps the limestone grain continuous across texture seams.
  const texSize=512, texels=new Uint8Array(texSize*texSize*4);
  function stoneNoise(u,v,n,salt){
    const ix=Math.floor(u*n), iy=Math.floor(v*n);
    const hash=(a,b)=>{
      let h=Math.imul(((a%n+n)%n)+salt,374761393)^Math.imul((b%n+n)%n,668265263);
      h=Math.imul(h^(h>>>13),1274126177);
      return ((h^(h>>>16))>>>0)/4294967296;
    };
    const smooth=t=>t*t*(3-2*t);
    const fx=smooth(u*n-ix), fy=smooth(v*n-iy);
    const mix=(a,b,t)=>a+(b-a)*t;
    return mix(mix(hash(ix,iy),hash(ix+1,iy),fx),mix(hash(ix,iy+1),hash(ix+1,iy+1),fx),fy);
  }
  for(let j=0;j<texSize;j++)for(let i=0;i<texSize;i++){
    const u=i/texSize,v=j/texSize;
    const warp=stoneNoise(u,v,4,7), chips=stoneNoise(u,v,32,13);
    const grain=stoneNoise(u,v,128,31);
    const bedding=Math.abs(Math.sin(Math.PI*(9*v+1.12*warp+.18*chips)));
    const seam=Math.exp(-bedding*bedding*54);
    const cracks=Math.max(0,1-22*Math.abs(stoneNoise(u,v,8,17)-.5))*Math.max(0,2*warp-.65);
    const tone=177+39*chips+31*grain-69*seam-55*cracks;
    const k=(j*texSize+i)*4;
    texels[k]=tone+4;texels[k+1]=tone+2;texels[k+2]=tone;texels[k+3]=255;
  }
  const limestone=new THREE.DataTexture(texels,texSize,texSize,THREE.RGBAFormat);
  limestone.wrapS=limestone.wrapT=THREE.RepeatWrapping;
  limestone.generateMipmaps=true;
  limestone.minFilter=THREE.LinearMipmapLinearFilter;
  limestone.magFilter=THREE.LinearFilter;
  limestone.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  limestone.needsUpdate=true;
  landMaterial.map=limestone;landMaterial.bumpMap=limestone;landMaterial.bumpScale=.48;
  const landscape=new THREE.Mesh(ground, landMaterial);
  world.add(landscape);

  let seed = 44289;
  function random() {
    seed = (Math.imul(seed,1664525)+1013904223) >>> 0;
    return seed/4294967296;
  }
  const canopyMaterial = new THREE.MeshStandardMaterial({roughness:1, color:0xffffff});
  const canopyShape=new THREE.IcosahedronGeometry(1,1);
  const crown=canopyShape.attributes.position;
  for(let i=0;i<crown.count;i++){
    const x=crown.getX(i),y=crown.getY(i),z=crown.getZ(i);
    const lobe=1+.23*Math.cos(5*Math.atan2(z,x)+y*3);
    crown.setXYZ(i,x*lobe*(1-y*.28),y*1.35+.13*Math.cos(x*7+z*5),z*lobe);
  }
  canopyShape.computeVertexNormals();
  const trees = new THREE.InstancedMesh(canopyShape,canopyMaterial,6500);
  const stem = new THREE.Object3D();
  const treeColors = [0x2b4636,0x405b3d,0x354e3d,0x50694b,0x334d45].map(hex=>new THREE.Color(hex));
  let treeCount=0;
  for(let i=0;i<11400 && treeCount<6500;i++) {
    const x=(random()-.5)*460, z=(random()-.5)*448, y=terrainHeight(x,z);
    if (Math.abs(x-gorge(z))<21 || (Math.abs(z)<5 && Math.abs(x)>80)) continue;
    const slope=Math.hypot(terrainHeight(x+1,z)-y,terrainHeight(x,z+1)-y);
    if(slope>1.8 || random()<.26+slope*.19) continue;
    const cluster=Math.sin(x*.071+Math.sin(z*.04)*2)+Math.cos(z*.085-x*.031);
    if(cluster<-.3) continue;
    const scale=.36+random()*.87;
    stem.position.set(x,y+.43*scale,z);
    stem.scale.set(scale,scale*(.75+random()*.62),scale);
    stem.rotation.y=random()*6.28;
    stem.updateMatrix();
    trees.setMatrixAt(treeCount,stem.matrix);
    trees.setColorAt(treeCount++,treeColors[Math.floor(random()*treeColors.length)]);
  }
  trees.count=treeCount;
  world.add(trees);

  const waterTexture = document.createElement('canvas');
  waterTexture.width = waterTexture.height = 128;
  const waterContext = waterTexture.getContext('2d');
  waterContext.fillStyle='#808080';
  waterContext.fillRect(0,0,128,128);
  for(let i=0;i<37;i++) {
    const row=(i*29)%128;
    waterContext.strokeStyle=i%2 ? '#929292' : '#707070';
    waterContext.beginPath();
    waterContext.moveTo(0,row);
    waterContext.bezierCurveTo(41,row+6,86,row-6,128,row);
    waterContext.stroke();
  }
  const waves = new THREE.CanvasTexture(waterTexture);
  waves.wrapS=waves.wrapT=THREE.RepeatWrapping;
  waves.repeat.set(1,3);
  const river = new THREE.PlaneGeometry(1,630,1,240);
  river.rotateX(-Math.PI/2);
  const riverPoints = river.attributes.position;
  for(let i=0;i<riverPoints.count;i++) {
    const z=riverPoints.getZ(i);
    riverPoints.setXYZ(i,gorge(z)+riverPoints.getX(i)*48,riverLevel,z);
  }
  const riverMaterial = new THREE.MeshStandardMaterial({color:0x356e75,roughness:.24,metalness:.28,
    bumpMap:waves,bumpScale:.29});
  const water=new THREE.Mesh(river, riverMaterial);
  world.add(water);
  const environment=[landscape,water,trees];

  const section = new THREE.Group();
  world.add(section);
  const stratumColors = [0x676756,0x53594e,0x757264,0x576258,0x62665b].map(hex=>new THREE.Color(hex));
  const cutPoints=[], cutColors=[];
  function cutPoint(x, level) {
    return [x, THREE.MathUtils.lerp(-80,terrainHeight(x,cutZ),level), cutZ-.016];
  }
  for(let x=-290;x<290;x++) {
    for(let layer=0;layer<14;layer++) {
      const a=cutPoint(x,layer/14), b=cutPoint(x+1,layer/14);
      const c=cutPoint(x+1,(layer+1)/14), d=cutPoint(x,(layer+1)/14);
      const tone=stratumColors[layer%stratumColors.length];
      for(const vertex of [a,b,c,a,c,d]) {
        cutPoints.push(...vertex);
        cutColors.push(tone.r,tone.g,tone.b);
      }
    }
  }
  const cutGeometry=new THREE.BufferGeometry();
  cutGeometry.setAttribute('position',new THREE.Float32BufferAttribute(cutPoints,3));
  cutGeometry.setAttribute('color',new THREE.Float32BufferAttribute(cutColors,3));
  cutGeometry.computeVertexNormals();
  section.add(new THREE.Mesh(cutGeometry,new THREE.MeshStandardMaterial({
    vertexColors:true,side:THREE.DoubleSide,
  })));

  const dimensions = [
    {id:'spanMeasure', label:new THREE.Vector3(0,31,7), lines:[
      [-71.0,26,7,71.0,26,7],[-71,23,7,-71,29,7],[71,23,7,71,29,7],
    ]},
    {id:'depthMeasure', label:new THREE.Vector3(17,-30,8.8), lines:[
      [11,.3,8.8,11,riverLevel,8.8],[8,.3,8.8,14,.3,8.8],[8,riverLevel,8.8,14,riverLevel,8.8],
    ]},
  ];
  const measures = new THREE.LineSegments(
    new THREE.BufferGeometry().setAttribute('position',
      new THREE.Float32BufferAttribute(dimensions.flatMap(item=>item.lines.flat()),3)),
    new THREE.LineBasicMaterial({color:0xffd795,depthTest:false}),
  );
  measures.renderOrder=5;
  section.add(measures);

  const vehicle = new THREE.Group();
  function vehicleBlock(length,height,width,y,hex) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(length,height,width),
      new THREE.MeshStandardMaterial({color:hex,roughness:.45}));
    mesh.position.y=y;
    vehicle.add(mesh);
  }
  vehicleBlock(1.85,.40,.76,.68,0xe3ac65);
  vehicleBlock(.94,.34,.68,1,0x233846);
  vehicle.position.z=1.13;
  world.add(vehicle);

  const partInfo = {
    Road:'桥面承接车辆荷载，并把荷载传给加劲梁。',
    Truss:'钢桁加劲梁分散局部荷载，使桥面更稳定。',
    Hangers:'吊索受拉，将加劲梁上的荷载传给主缆。',
    MainCable:'主缆受拉，将荷载传给塔顶与两岸锚碇。',
    Tower:'桥塔把主缆传来的竖向荷载传至基础。',
    Anchorage:'两岸锚碇抵抗主缆端部的拉力。',
  };
  const stayInfo = {...partInfo, MainCable:'斜拉索受拉，把桥面荷载直接传给桥塔。'};
  const loadPaths = {
    suspension:[['Road'],['Truss'],['Hangers'],['MainCable'],['Tower','Anchorage']],
    stay:[['Road'],['Truss'],['MainCable'],['Tower']],
  };
  const partNames = {Road:'桥面',Truss:'加劲梁',Hangers:'吊索',MainCable:'主缆',Tower:'桥塔',Anchorage:'锚碇'};
  const structureTitle = $('structureDialogTitle');
  const loadViews = {
    suspension:[[4,1,72], [14,-1,68], [31,5,65], [54,13,84], [85,4,89]],
    stay:[[4,1,72], [14,-1,68], [43,12,84], [58,6,86]],
  };
  let followLoad=true;
  const partOptions = [[],['MainCable','Hangers'],['Tower'],['Road','Truss']];
  const poses = [
    {az:-.28, el:.32, distance:211, x:0, y:-12},
    {az:0, el:.012, distance:235, x:0, y:-15},
    {az:.7, el:.12, distance:32, x:62, y:7},
    {az:-.24, el:.23, distance:78, x:4, y:2},
  ];
  const focus = new THREE.Vector3();
  const lookAt = new THREE.Vector3();
  const cameraGoal = new THREE.Vector3();
  const projected = new THREE.Vector3();
  const pickRay = new THREE.Raycaster();
  const pointers = new Map();
  let view, azimuth, elevation, distance, elapsed, stage, lastTime, moved, width=0, height=0;
  let touring=false;
  let dirty=true;
  const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)').matches;
  function highlight(names) {
    dirty=true;
    for (const [name, material] of Object.entries(active.materials)) {
      material.emissive.setHex(names.includes(name) ? 0xcb792e : 0);
    }
  }
  function choose(next) {
    view=next;
    followLoad=true;
    const pose=poses[next];
    azimuth=pose.az-(next===0 && moving ? .17 : 0);
    elevation=pose.el+(next===0 && moving ? .045 : 0);
    distance=pose.distance;
    focus.set(pose.x,pose.y,0);
    elapsed=0;
    stage=-1;
    touring=next===0 && moving;
    $('part').selectedIndex=0;
    highlight([]);
    section.visible=next===1;
    vehicle.visible=next===3 || next===0;
    for(const material of [landMaterial,riverMaterial,canopyMaterial]) {
      material.clippingPlanes=section.visible ? [clip] : [];
      material.needsUpdate=true;
    }
    dimensions.forEach(item=>$(item.id).hidden=!section.visible || Boolean(current));
    views.forEach((button,index)=>{
      button.classList.toggle('on',index===next);
      button.setAttribute('aria-pressed',String(index===next));
    });
    hint.textContent=[
      current ? '桥型复原示意 · 拖动环绕 · 滚轮缩放' : '拖动环绕 · 滚轮或双指缩放',
      current ? '地形剖面示意' : '地形剖面示意 · 标注采用通车报道值',
      '点选桥塔、缆索或桥面，查看它的作用',
      '传力原理示意 · '+partInfo.Road,
    ][next];
    if (next===3 && !reducedMotion) moving=true;
    $('play').textContent=moving?'Ⅱ 暂停':'▶ 播放';
  }

  views.forEach((button,index)=>button.onclick=()=>choose(index));
  $('part').addEventListener('change',()=>{
    const part=$('part').selectedIndex;
    if (view===3) choose(2);
    $('part').selectedIndex=part;
    highlight(partOptions[part]);
    if(part) hint.textContent=partOptions[part].filter(name=>active.materials[name]).map(name=>labels()[name]).join(' ');
  });
  function zoom(factor) {
    touring=false;
    if(view===3) followLoad=false;
    distance=THREE.MathUtils.clamp(distance*factor,12,540);
  }
  $('zoomIn').onclick=()=>zoom(.82);
  $('zoomOut').onclick=()=>zoom(1.22);
  $('resetView').onclick=()=>choose(view);
  function labels() {
    return active.type==='stay' ? stayInfo : partInfo;
  }
  function selectPart(name) {
    highlight(name ? [name] : []);
    const text=name ? labels()[name] : '拖动旋转、滚轮缩放，也可以直接点选构件。';
    hint.textContent=text;
    if(structureDialog.open) {
      structurePart.value=name;
      structureNote.textContent=text;
    }
  }
  structurePart.onchange=()=>selectPart(structurePart.value);
  window.syncHero=()=>{
    if(activeIndex!==current) {
      highlight([]);
      active.group.visible=false;
      if(!models[current]) {
        models[current]=makeAtlasBridge(current);
        world.add(models[current].group);
      }
      active=models[current];
      activeIndex=current;
      active.group.visible=true;
      choose(0);
    }
    canvas.hidden=false;
    canvas.setAttribute('aria-label',bridges[current][0]+'三维结构');
    $('scene').hidden=true;
    $('angles').hidden=structureDialog.open;
    $('heroZoom').hidden=false;
    $('photoOpen').hidden=Boolean(current)||structureDialog.open;
    dimensions.forEach(item=>$(item.id).hidden=Boolean(current)||view!==1||structureDialog.open);
  };
  let previousView;
  window.openStructureModel = button => {
    previousView={view,moving,azimuth,elevation,distance,focus:focus.clone(),elapsed,touring};
    structureTitle.textContent=bridges[current][0]+' · 桥体构造';
    structurePart.replaceChildren(new Option('全桥视图',''));
    Object.entries(partNames).forEach(([name,label])=>{
      if(active.materials[name]) structurePart.add(new Option(label,name));
    });
    structureDialog.showModal();
    $('structureDock').append(frame);
    placeAppDialog(structureDialog);
    moving=false;
    choose(0);
    azimuth=-.37;
    elevation=.24;
    distance=215;
    focus.set(0,-7,0);
    for(const mesh of environment) mesh.visible=false;
    vehicle.visible=false;
    selectPart('');
    window.syncHero();
    structureDialog.addEventListener('close',()=>{
      for(const mesh of environment) mesh.visible=true;
      $('atlasDock').append(frame);
      choose(previousView.view);
      ({moving,azimuth,elevation,distance,elapsed,touring}=previousView);
      focus.copy(previousView.focus);
      window.syncHero();
      $('play').textContent=moving?'Ⅱ 暂停':'▶ 播放';
      button.focus({preventScroll:true});
    },{once:true});
  };
  canvas.addEventListener('pointerdown',event=>{
    if (!pointers.size) moved=0;
    pointers.set(event.pointerId,[event.clientX,event.clientY]);
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove',event=>{
    const previous=pointers.get(event.pointerId);
    if(!previous) return;
    const dx=event.clientX-previous[0], dy=event.clientY-previous[1];
    moved+=Math.hypot(dx,dy);
    pointers.set(event.pointerId,[event.clientX,event.clientY]);
    if(pointers.size===2) {
      const other=[...pointers.entries()].find(([id])=>id!==event.pointerId)[1];
      const before=Math.hypot(previous[0]-other[0],previous[1]-other[1]);
      const after=Math.hypot(event.clientX-other[0],event.clientY-other[1]);
      if(after>7) zoom(before/after);
    } else if(view!==1) {
      if (moved>3) {
        touring=false;
        if(view===3) followLoad=false;
      }
      azimuth-=dx*.006;
      elevation=THREE.MathUtils.clamp(elevation+dy*.004,-.18,1.25);
    }
  });
  canvas.addEventListener('pointerup',event=>{
    pointers.delete(event.pointerId);
    if(moved>7 || (view!==2 && !structureDialog.open) || pointers.size) return;
    const rect=canvas.getBoundingClientRect();
    pickRay.setFromCamera({
      x:(event.clientX-rect.left)/rect.width*2-1, y:1-(event.clientY-rect.top)/rect.height*2,
    },camera);
    const hit=pickRay.intersectObjects(active.pickable).find(item=>labels()[item.object.name]);
    if(hit) selectPart(hit.object.name);
  });
  canvas.addEventListener('pointercancel',event=>pointers.delete(event.pointerId));
  canvas.addEventListener('wheel',event=>{
    event.preventDefault();
    zoom(Math.exp(event.deltaY*.0013));
  },{passive:false});

  choose(0);
  lookAt.copy(focus);
  camera.position.set(-93,66,184);
  window.heroReady=true;
  window.syncHero();

  let inViewport=false;
  new IntersectionObserver(([entry])=>{
    inViewport=entry.isIntersecting;
    if(inViewport) dirty=true;
  }).observe(canvas);

  function draw(time) {
    requestAnimationFrame(draw);
    const step=lastTime===undefined ? 0 : Math.min(.05,(time-lastTime)/1000);
    lastTime=time;
    if (!inViewport || (page!==0 && page!==3) || document.hidden || !canvas.clientHeight) return;
    const w=canvas.clientWidth, h=canvas.clientHeight;
    if (w!==width || h!==height) {
      width=w;height=h;
      renderer.setSize(width,height,false);
      camera.aspect=width/height;
      camera.updateProjectionMatrix();
      dirty=true;
    }
    if (moving) {
      elapsed+=step;
      waves.offset.y=elapsed*.013;
      if(touring) {
        azimuth=poses[0].az-.17+Math.min(elapsed*.018,.39);
        elevation=poses[0].el+Math.max(0,.045-elapsed*.004);
      }
    }
    if(view===3) {
      const loadPath=loadPaths[active.type];
      const nextStage=Math.floor(elapsed/2.65)%loadPath.length;
      if(stage!==nextStage) {
        stage=nextStage;
        highlight(loadPath[stage]);
        if(followLoad) {
          const [x,y,range]=loadViews[active.type][stage];
          focus.set(x,y,0);
          if(!reducedMotion) distance=range;
        }
        hint.textContent='传力原理示意 · '+loadPath[stage].map(name=>labels()[name]).join(' ');
      }
    }
    vehicle.position.x=view===2 ? 38+elapsed*4%24 : -99+elapsed*11%198;
    lookAt.lerp(focus,.085);
    const radius=distance*Math.max(1,(view===2 ? .82 : 1.58)/camera.aspect);
    cameraGoal.set(Math.sin(azimuth)*Math.cos(elevation),Math.sin(elevation),Math.cos(azimuth)*Math.cos(elevation));
    cameraGoal.multiplyScalar(radius).add(lookAt);
    if(!dirty && !moving && camera.position.distanceToSquared(cameraGoal)<.0001 &&
        lookAt.distanceToSquared(focus)<.0001) return;
    dirty=false;
    camera.position.lerp(cameraGoal,.075);
    camera.lookAt(lookAt);
    camera.updateMatrixWorld();
    if(view===1 && !current) {
      for(const {id,label} of dimensions) {
        projected.copy(label).project(camera);
        $(id).style.left=`${(projected.x+1)*50}%`;
        $(id).style.top=`${(1-projected.y)*50}%`;
      }
    }
    renderer.render(world,camera);
  }
  requestAnimationFrame(draw);
})();
