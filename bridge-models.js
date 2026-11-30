(() => {
  const models = [
    null,
    {type:'stay', towers:[-57,57], heights:[36,31], bases:[-51,-40], end:105, color:0xb65444, truss:true},
    {type:'stay', towers:[-55,55], heights:[27,34], bases:[-30,-48], end:101, color:0xaf3931, truss:true},
    {type:'suspension', towers:[-66,66], heights:[27,27], bases:[-42,-48], end:103, color:0x486f85, truss:true},
    {type:'suspension', towers:[-64,64], heights:[30,30], bases:[-36,-43], end:105, color:0xb06248, truss:true},
    {type:'stay', towers:[-60,0,60], heights:[34,42,34], bases:[-35,-56,-35], end:106, color:0x849cb0, truss:false},
  ];

  const typeModels = [
    {...models[4], color:0x5a8998},
    {...models[1], color:0x537e91},
    {type:'arch', towers:[], end:103, color:0x748b9b, truss:false},
    {type:'beam', towers:[], end:103, color:0x748b9b, truss:false},
  ];
  window.makeAtlasBridge = (index, typeIndex) => {
    const {type,towers,heights,bases,end,color,truss}=typeModels[typeIndex] ?? models[index];
    const group = new THREE.Group();
    const batches = new Map();
    const baseColor = {Tower:index===2?0xb83132:0xd9d6c8,MainCable:0xc3ccce,Hangers:0xaab9be,Truss:color,
      Road:0x4b5358,Rail:0xbbc6c6,Markings:0xede4c1,Anchorage:0xabb2a7,Arch:0x59a7a3,Columns:0x9cb3bd};
    const shapes = {
      box:new THREE.BoxGeometry(1,1,1),
      round:new THREE.CylinderGeometry(1,1,1,12),
      taper:new THREE.CylinderGeometry(.79,1,1,6),
    };
    const transform = new THREE.Object3D();
    const vertical = new THREE.Vector3(0,1,0);
    const start = new THREE.Vector3(), delta = new THREE.Vector3();
    function batch(name,shape) {
      const key=name+shape;
      if(!batches.has(key)) batches.set(key,{name,shape,matrices:[]});
      transform.quaternion.identity();
      return batches.get(key).matrices;
    }
    function box(name,x,y,z,dx,dy,dz) {
      const list = batch(name,'box');
      transform.position.set(x,y,z);
      transform.scale.set(dx,dy,dz);
      transform.updateMatrix();
      list.push(transform.matrix.clone());
    }
    function rod(name,a,b,radius,shape='round') {
      const list=batch(name,shape);
      start.fromArray(a);
      delta.fromArray(b).sub(start);
      transform.position.copy(start).addScaledVector(delta,.5);
      transform.scale.set(radius,delta.length(),radius);
      transform.quaternion.setFromUnitVectors(vertical,delta.normalize());
      transform.updateMatrix();
      list.push(transform.matrix.clone());
    }

    box('Road',0,.06,0,2*end,1.25,7.5);
    box('Truss',0,-1,0,2*end,truss?.8:2.5,truss?6.7:5.8);
    for(let x=-end+2;x<end-1;x+=4) box('Markings',x,.7,0,2.1,.025,.10);
    for(const side of [-1,1]) {
      const z=side*3.6; box('Markings',0,.71,side*3.2,2*end,.025,.09); box('Rail',0,1.42,z,2*end,.10,.10); for(let x=-end+3;x<end;x+=7) box('Truss',x,-1.55,0,.18,.4,7.1);
      box('Rail',0,1.16,z,2*end,.17,.17);
      for(let x=-end+1;x<end;x+=3.2) box('Rail',x,.90,z,.12,.52,.12);
      if(truss) {
        rod('Truss',[-end,-3.4,z],[end,-3.4,z],.28);
        for(let x=-end;x<end-3;x+=3.5) {
          rod('Truss',[x,-3.3,z],[x+3.5,-.6,z],.20);
          rod('Truss',[x,-.6,z],[x+3.5,-3.3,z],.19);
        }
      }
    }
    for(const [i,x] of towers.entries()) {
      const height=heights[i], bottom=bases[i];
      for(const side of [-1,1]) {
        const lower=side*(index===5?5.6:5.2);
        const upper=side*(index===5?2.0:4.0);
        if(index===5) {
          rod('Tower',[x,bottom,side*1.8],[x,1,side*7],1.78,'taper');
          rod('Tower',[x,1,side*7],[x,height,upper],1.72,'taper');
        } else {
          rod('Tower',[x,bottom,lower],[x,height,upper],1.62,'taper');
        }
        box('Tower',x,bottom+.8,lower,7,2.2,5.1);
      }
      box('Tower',x,-4,0,2.7,2,11.6);
      if(index!==5) box('Tower',x,height-4,0,2.5,1.55,10.4);
      if(type==='stay' && index!==5) box('Tower',x,height*.46,0,2.4,1.9,9.3);
    }
    if(type==='stay') {
      towers.forEach((x,i) => {
        for(const side of [-1,1]) for(const deckSide of [-1,1]) {
          const neighbor=towers[i+side] ?? side*end;
          const reach=Math.abs(neighbor-x)*(towers[i+side]===undefined?.86:.47);
          for(let c=1;c<=13;c++) {
            const y=heights[i]-.6-(13-c)*(index===5?.81:1.04);
            rod('MainCable',[x,y,deckSide*(index===5?2.4:3.55)],
              [x+side*(3+(reach-3)*c/13),.52,deckSide*3.52],.095);
          }
        }
      });
    } else if(type==='suspension') {
      const half=towers[1];
      function cable(x) {
        if(Math.abs(x)<=half) return 4+(heights[0]-4)*(x/half)**2;
        return 2+(heights[0]-2)*(end-Math.abs(x))/(end-half);
      }
      for(const side of [-1,1]) {
        const z=side*3.5;
        for(let x=-end;x<end;x+=2) {
          const next=Math.min(end,x+2);
          rod('MainCable',[x,cable(x),z],[next,cable(next),z],.26);
        }
        for(let x=-half+3;x<half;x+=3) rod('Hangers',[x,.2,z],[x,cable(x),z],.084);
        box('Anchorage',side*(end-2),0,0,6,6,12);
      }
    }

    if(type==='arch') {
      const archHeight=x=>-5-40*(x/85)**2;
      for(const side of [-1,1]) {
        const z=side*4.6;
        for(let x=-85;x<85;x+=5) {
          rod('Arch',[x,archHeight(x),z],[x+5,archHeight(x+5),z],1.25);
        }
        for(let x=-80;x<=80;x+=10) {
          rod('Columns',[x,archHeight(x),z],[x,-1,z],.64);
          if(side===1) rod('Arch',[x,archHeight(x),-z],[x,archHeight(x),z],.42);
        }
      }
      for(const sign of [-1,1]) box('Anchorage',sign*85,-46,0,13,5,16);
    }
    if(type==='beam') {
      for(const x of [-67,-24,24,67]) {
        const depth=62-Math.abs(x)*.45;
        box('Tower',x,-depth/2,0,3.7,depth,5.9);
        box('Tower',x,-3.7,0,5.8,2.4,7);
        box('Anchorage',x,-depth,0,9,2.7,10);
      }
      for(const sign of [-1,1]) box('Anchorage',sign*(end-1),-4,0,6,7,11);
    }

    const materials = {};
    const pickable = [];
    for(const {name,shape,matrices} of batches.values()) {
      materials[name] ??= new THREE.MeshStandardMaterial({color:baseColor[name],roughness:name==='Truss'?.52:.75});
      const mesh=new THREE.InstancedMesh(shapes[shape],materials[name],matrices.length);
      mesh.name=name;
      matrices.forEach((matrix,i)=>mesh.setMatrixAt(i,matrix));
      group.add(mesh);
      pickable.push(mesh);
    }
    for(const mesh of pickable) mesh.computeBoundingSphere();
    return {group,materials,pickable,type};
  };
})();
