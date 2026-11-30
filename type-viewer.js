(() => {
  const canvas = document.getElementById('typeModel');
  const note = document.getElementById('typePartNote');
  const panel = document.getElementById('typeParts');
  const parts = [
    [['MainCable','主缆','主缆承受拉力，把吊索传来的荷载传至桥塔与锚碇。'],
     ['Hangers','吊索','竖向吊索把加劲梁悬挂在主缆下。'],
     ['Truss','加劲梁','加劲梁托住桥面，并把集中荷载分散到多根吊索。'],
     ['Tower','桥塔','桥塔承担主缆传来的竖向荷载并将其传给基础。'],
     ['Anchorage','锚碇','锚碇把主缆端部拉力传至岸坡或地基。']],
    [['MainCable','斜拉索','斜拉索直接连接主梁和桥塔，以拉力支承主梁。'],
     ['Truss','主梁','主梁承接交通荷载并将其分配给各索点。'],
     ['Tower','桥塔','桥塔汇集斜拉索传来的荷载并将其传至基础。']],
    [['Arch','主拱肋','主拱肋以受压为主，把荷载传到两岸拱座。'],
     ['Columns','拱上立柱','拱上立柱在桥面梁和主拱肋之间传递竖向荷载。'],
     ['Anchorage','拱座','拱座将主拱肋传来的竖向力和水平推力传给岩体。']],
    [['Truss','主梁','主梁通过弯曲承载，把桥面荷载送到桥墩或桥台。'],
     ['Tower','桥墩','桥墩承托上部结构，并把荷载传至基础。'],
     ['Anchorage','桥台与基础','桥台支承梁端，基础将桥墩荷载扩散至地基。']],
  ];

  let scene, renderer, camera, current, index=0, drag;
  let angle, elevation, zoom, focusX=0, focusY=-7;
  const reset = () => {angle=.32; elevation=.32; zoom=1;};
  reset();

  function setup() {
    if (renderer) return true;
    try {
      renderer = new THREE.WebGLRenderer({canvas,alpha:true,antialias:true});
    } catch {
      note.textContent='当前设备无法打开 WebGL。下方仍可查看结构说明和传力路径。';
      return false;
    }
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    scene = new THREE.Scene();
    camera = new THREE.OrthographicCamera(-120,120,70,-70,1,800);
    scene.add(new THREE.HemisphereLight(0xebfbff,0x35495d,2.2));
    const light = new THREE.DirectionalLight(0xffe6ba,2.1);
    light.position.set(-60,95,60);
    scene.add(light);
    return true;
  }

  function draw() {
    const w=canvas.clientWidth, h=canvas.clientHeight;
    if (!current || !w || !h) return;
    renderer.setSize(w,h,false);
    const radius=Math.max(126,59*w/h)/zoom;
    camera.left=-radius;
    camera.right=radius;
    camera.top=radius*h/w;
    camera.bottom=-camera.top;
    camera.updateProjectionMatrix();
    const target=focusY;
    camera.position.set(focusX+260*Math.sin(angle)*Math.cos(elevation),
      target+260*Math.sin(elevation),260*Math.cos(angle)*Math.cos(elevation));
    camera.lookAt(focusX,target,0);
    renderer.render(scene,camera);
  }

  function highlight(key) {
    const anchors=[
      {Tower:[64,-4,1.8],MainCable:[41,15,4],Hangers:[35,6,5],Truss:[10,-2,5],Anchorage:[103,0,6]},
      {Tower:[57,-4,1.8],MainCable:[40,12,3.8],Truss:[8,-2,5]},
      {Arch:[45,-16,4],Columns:[60,-14,3.5],Anchorage:[85,-46,6]},
      {Tower:[24,-24,2.5],Truss:[8,-2,5],Anchorage:[24,-51,5]}
    ];
    [focusX,focusY,zoom]=anchors[index][key] || [0,index<2?-7:-23,1];
    if(!key) reset();
    for (const button of panel.children) button.setAttribute('aria-pressed',String(button.dataset.part===key));
    note.textContent=parts[index].find(([id])=>id===key)?.[2] || '点选构件，查看它如何参与承重。';
    for (const [name,material] of Object.entries(current?.materials || {})) {
      material.color.copy(material.userData.baseColor);
      if (key && name!==key) material.color.multiplyScalar(.53);
      material.emissive.setHex(key===name ? 0x9a5728 : 0);
      material.emissiveIntensity=.85;
    }
    draw();
  }

  const models = new Map();
  window.showTypeModel = next => {
    if (!setup()) return;
    if (current) scene.remove(current.group);
    index=next;
    if (!models.has(next)) {
      const model=makeAtlasBridge(null,next);
      for(const material of Object.values(model.materials)) material.userData.baseColor=material.color.clone();
      models.set(next,model);
    }
    current=models.get(next);
    scene.add(current.group);
    reset();
    panel.replaceChildren(...[['','全桥'],...parts[index]].map(([key,label])=>{
      const button=document.createElement('button');
      button.type='button';
      button.dataset.part=key;
      button.textContent=label;
      button.onclick=()=>highlight(key);
      return button;
    }));
    highlight('');
  };

  function varyZoom(factor) {
    zoom=Math.min(8,Math.max(.85,zoom*factor));
    draw();
  }

  document.querySelectorAll('[data-type-zoom]').forEach(button=>button.onclick=()=>{
    const mode=button.dataset.typeZoom;
    if(mode==='reset') {highlight('');}
    else varyZoom(mode==='in' ? 1.2 : 1/1.2);
  });

  canvas.addEventListener('pointerdown',event=>{
    canvas.setPointerCapture(event.pointerId);
    drag={x:event.clientX,y:event.clientY,angle,elevation};
  });
  canvas.addEventListener('pointermove',event=>{
    if (!drag) return;
    angle=drag.angle+(event.clientX-drag.x)*.011;
    elevation=Math.max(-.45,Math.min(1.35,drag.elevation+(event.clientY-drag.y)*.009));
    draw();
  });
  canvas.addEventListener('lostpointercapture',()=>{drag=null;});
  canvas.addEventListener('wheel',event=>{
    event.preventDefault();
    varyZoom(Math.exp(-event.deltaY*.0015));
  },{passive:false});
  new ResizeObserver(draw).observe(canvas);
})();
