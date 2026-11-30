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
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.65));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.localClippingEnabled = true;

  const world = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, .2, 1400);
  world.fog = new THREE.FogExp2(0x8ea5a8, .00235);
  world.add(new THREE.HemisphereLight(0xc5e4ff, 0x596b56, 1.33));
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
    Tower:0xd2d1c1,Anchorage:0x9f9f8c,Road:0x404750,Markings:0xf1e4c4};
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
  function terrainHeight(x,z) {
    const offset = x-gorge(z);
    const distance = Math.abs(offset);
    const side = Math.sign(offset);
    const bank = THREE.MathUtils.smoothstep(distance, 7, 18);
    const wall = THREE.MathUtils.smoothstep(distance, 15, 78+side*7);
    const hills = THREE.MathUtils.smoothstep(distance, 88, 160);
    const broad = 10*Math.sin(z*.031+side*1.92) + 4*Math.cos(x*.098+z*.12);
    const facets = 2.7*Math.sin(x*.23+z*.15) + 1.1*Math.cos(z*.43-x*.29) +
      .65*Math.sin(z*.81+x*.69);
    const approach = 1-THREE.MathUtils.smoothstep(Math.abs(z), 2, 13);
    const base = -65+bank*6+wall*(48+broad+facets)+hills*(16+9*Math.sin(z*.035+x*.039));
    return THREE.MathUtils.lerp(base, -.68 + Math.min(5, (distance-109)*.07),
      approach * THREE.MathUtils.smoothstep(distance, 88, 109));
  }
  const ground = new THREE.PlaneGeometry(580, 630, 310, 273);
  ground.rotateX(-Math.PI/2);
  const points = ground.attributes.position;
  const soil = new THREE.Color(0x8a7a64), forest = new THREE.Color(0x345446);
  const bare = new THREE.Color(0xaf9f8d), color = new THREE.Color();
  const shades = [];
  for (let i=0;i<points.count;i++) {
    const x = points.getX(i), z = points.getZ(i), y = terrainHeight(x,z);
    points.setY(i, y);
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
  const landscape=new THREE.Mesh(ground, landMaterial);
  world.add(landscape);

  let seed = 44289;
  function random() {
    seed = (Math.imul(seed,1664525)+1013904223) >>> 0;
    return seed/4294967296;
  }
  const canopyMaterial = new THREE.MeshStandardMaterial({roughness:1, color:0xffffff});
  const trees = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,0),canopyMaterial,6500);
  const stem = new THREE.Object3D();
  const treeColors = [0x2b4636,0x405b3d,0x354e3d,0x50694b,0x334d45].map(hex=>new THREE.Color(hex));
  let treeCount=0;
  for(let i=0;i<11400 && treeCount<6500;i++) {
    const x=(random()-.5)*460, z=(random()-.5)*448, y=terrainHeight(x,z);
    if (Math.abs(x-gorge(z))<21 || (Math.abs(z)<5 && Math.abs(x)>80)) continue;
    const slope=Math.hypot(terrainHeight(x+1,z)-y,terrainHeight(x,z+1)-y);
    if(slope>1.8 || random()<.26+slope*.19) continue;
    const scale=.45+random()*1.2;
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
  const riverMaterial = new THREE.MeshStandardMaterial({color:0x4d8991,roughness:.36,metalness:.14,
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
    {az:.7, el:.12, distance:48, x:47, y:5},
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
