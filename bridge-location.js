window.placeAppDialog = dialog => {
  let host = window;
  let iframe;
  try {
    iframe = window.frameElement;
    if (iframe) host = window.parent;
  } catch {
    iframe = null;
  }
  function fit() {
    const rect = iframe?.getBoundingClientRect();
    const offset = Math.max(0, rect ? -rect.top : 0);
    const bottom = Math.min(innerHeight, rect ? host.innerHeight - rect.top : innerHeight);
    const available = Math.max(100, bottom - offset);
    const inset = Math.min(62, Math.max(8, available * .065));
    dialog.style.setProperty('--dialog-top', offset + inset + 'px');
    dialog.style.setProperty('--dialog-height', available - inset - 8 + 'px');
  }
  fit();
  host.addEventListener('resize', fit);
  host.addEventListener('scroll', fit, true);
  dialog.addEventListener('close', () => {
    host.removeEventListener('resize', fit);
    host.removeEventListener('scroll', fit, true);
  }, {once:true});
};

// Convert WGS84 bridge references into the GCJ-02 coordinates used by the map.
function bridgePosition(bridge) {
  const x=bridge.longitude-105, y=bridge.latitude-35;
  const sin=Math.sin, pi=Math.PI;
  const wave=(20*sin(6*x*pi)+20*sin(2*x*pi))*2/3;
  const dLat=-100+2*x+3*y+.2*y*y+.1*x*y+.2*Math.sqrt(Math.abs(x))+wave
    +(20*sin(y*pi)+40*sin(y*pi/3)+160*sin(y*pi/12)+320*sin(y*pi/30))*2/3;
  const dLon=300+x+2*y+.1*x*x+.1*x*y+.1*Math.sqrt(Math.abs(x))+wave
    +(20*sin(x*pi)+40*sin(x*pi/3)+150*sin(x*pi/12)+300*sin(x*pi/30))*2/3;
  const radians=bridge.latitude*pi/180;
  const eccentricity=.006693421622965943;
  const magic=1-eccentricity*sin(radians)**2;
  const earth=6378245;
  return [
    bridge.longitude+dLon*180/(earth/Math.sqrt(magic)*Math.cos(radians)*pi),
    bridge.latitude+dLat*180/(earth*(1-eccentricity)/(magic*Math.sqrt(magic))*pi),
  ];
}
const hasBridgePosition = bridge => Number.isFinite(bridge?.longitude) && Number.isFinite(bridge?.latitude);
function bridgeEmbedUrl(bridge) {
  const located=hasBridgePosition(bridge);
  const [lng,lat]=located ? bridgePosition(bridge).map(value=>value.toFixed(6)) : [106.72,26.79];
  const mode=located ? 'place' : 'view';
  return 'https://www.amap.com/ssr/embed/'+mode+'?'+new URLSearchParams({
    lng,lat,zoom:located ? 15 : 6,platform:'pc',
    ...(located ? {name:bridge.name,address:bridge.counties || bridge.area || '桥址参考坐标'} : {}),
  });
}

window.createBridgeEmbed = frame => {
  frame.insertAdjacentHTML('afterend', `
    <div class="amap-wheel-surface" tabindex="0" role="group"
         aria-label="高德地图。滚轮或加减键缩放"></div>
    <div class="amap-wheel-tools" role="group" aria-label="高德地图操作">
      <button type="button" data-amap-zoom="out" aria-label="缩小高德地图">−</button>
      <output aria-live="polite"></output>
      <button type="button" data-amap-zoom="in" aria-label="放大高德地图">＋</button>
      <button type="button" class="amap-wheel-mode" title="切换到高德原生地图操作"></button>
    </div>`);
  const panel = frame.parentElement;
  const capture = panel.querySelector('.amap-wheel-surface');
  const mode = panel.querySelector('.amap-wheel-mode');
  const level = panel.querySelector('output');
  const zoomIn = panel.querySelector('[data-amap-zoom="in"]');
  const zoomOut = panel.querySelector('[data-amap-zoom="out"]');
  const pointer = matchMedia('(any-pointer: fine)');
  const minZoom = 3, maxZoom = 18;
  let location, zoom, timer, wheelPixels = 0, native = !pointer.matches;

  function updateMode() {
    capture.hidden = native;
    mode.setAttribute('aria-pressed', String(native));
    mode.textContent = native ? '启用滚轮' : '拖动 / 卫星';
    mode.title = native ? '滚轮直接缩放，地图以当前桥址或省域中心为基准' : '使用高德原生拖动、卫星图和位置卡片';
    frame.tabIndex = native ? 0 : -1;
    frame.inert = !native;
  }

  function cancelWheel() {
    clearTimeout(timer);
    wheelPixels = 0;
  }

  function render() {
    const url = new URL(location);
    url.searchParams.set('zoom', zoom);
    if (url.href !== frame.src) frame.src = url.href;
    level.value = String(zoom);
    level.setAttribute('aria-label', '地图缩放级别 ' + zoom);
    zoomIn.disabled = zoom >= maxZoom;
    zoomOut.disabled = zoom <= minZoom;
  }

  function change(by) {
    cancelWheel();
    if (!location) return;
    zoom = Math.min(maxZoom, Math.max(minZoom, zoom + by));
    render();
  }

  panel.addEventListener('wheel', event => {
    if (native || !location || !event.deltaY || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
    event.preventDefault();
    const factor = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? panel.clientHeight : 1;
    wheelPixels += event.deltaY * factor;
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (wheelPixels) change(-Math.sign(wheelPixels) * Math.min(3, Math.max(1, Math.round(Math.abs(wheelPixels) / 100))));
    }, 150);
  }, {passive:false});
  capture.addEventListener('keydown', event => {
    if (!['+', '=', '-'].includes(event.key)) return;
    event.preventDefault();
    change(event.key === '-' ? -1 : 1);
  });
  zoomIn.onclick = () => change(1);
  zoomOut.onclick = () => change(-1);
  mode.onclick = () => {
    cancelWheel();
    native = !native;
    updateMode();
  };
  updateMode();

  return {
    show(bridge) {
      const next = bridgeEmbedUrl(bridge);
      if (next !== location) {
        cancelWheel();
        location = next;
        zoom = Number(new URL(next).searchParams.get('zoom'));
        render();
      }
      panel.hidden = false;
    },
    hide() {
      cancelWheel();
      location = null;
      native = !pointer.matches;
      updateMode();
      frame.removeAttribute('src');
      panel.hidden = true;
    },
  };
};

let amapLoader;
window.mountBridgeMap = async (host, bridge, points=[], onSelect) => {
  const config = window.bridgeAmapConfig;
  if (!config?.key || !config.serviceHost) return null;
  if (!amapLoader) {
    amapLoader = new Promise((resolve,reject)=>{
      window._AMapSecurityConfig={serviceHost:config.serviceHost};
      const script=document.createElement('script');
      script.src='https://webapi.amap.com/maps?'+new URLSearchParams({v:'2.0',key:config.key});
      script.onload=()=>window.AMap?.Map ? resolve(window.AMap) : reject();
      script.onerror=()=>reject();
      setTimeout(reject,8000);
      document.head.append(script);
    });
  }
  try {
    const AMap=await amapLoader;
    if (!host.isConnected || !host.offsetWidth) return null;
    const located=hasBridgePosition(bridge);
    const map=new AMap.Map(host,{
      viewMode:'2D',scrollWheel:true,resizeEnable:true,
      center:located ? bridgePosition(bridge) : [106.72,26.79],
      zoom:located ? 15 : 6,
    });
    const markers=new Map();
    for(const point of located ? [bridge] : points.filter(hasBridgePosition)) {
      const pin=document.createElement('span');
      pin.className='amap-bridge-dot';
      const label=document.createElement('span');
      label.className='amap-bridge-label';
      label.textContent=point.name;
      pin.append(label);
      const marker=new AMap.Marker({map,position:bridgePosition(point),title:point.name,content:pin,anchor:'center'});
      markers.set(point.name,pin);
      if(onSelect) marker.on('click',()=>onSelect(point));
    }
    map.highlightBridge=point=>{
      for(const [name,pin] of markers) pin.classList.toggle('selected',name===point?.name);
    };
    map.focusBridge=point=>{
      if(hasBridgePosition(point)) map.setZoomAndCenter(15,bridgePosition(point));
    };
    map.highlightBridge(bridge);
    return map;
  } catch {
    return null;
  }
};

(() => {
  const dialog = document.createElement('dialog');
  dialog.className = 'bridge-location';
  dialog.setAttribute('aria-labelledby', 'bridgeLocationTitle');
  dialog.innerHTML = `
    <div class="bridge-location__header">
      <div><p>高德地图</p><h2 id="bridgeLocationTitle"></h2></div>
      <form method="dialog"><button aria-label="关闭桥址窗口" autofocus>×</button></form>
    </div>
    <div class="amap-direct" hidden></div>
    <div class="amap-embed" hidden>
      <iframe referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
    </div>
    <p class="bridge-location__note" data-location-no-map hidden>这座桥尚未收录可核对坐标，桥梁档案仍可在窗口内查看。</p>
    <dl>
      <div><dt>关联县域</dt><dd data-location-area></dd></div>
      <div><dt>通车年份</dt><dd data-location-year></dd></div>
      <div data-location-coordinates><dt>参考坐标（WGS84）</dt><dd></dd></div>
    </dl>
    <p class="bridge-location__note">在地图上滚动可缩放。切换「拖动 / 卫星」可使用高德原生操作。</p>`;
  document.body.append(dialog);

  const map = dialog.querySelector('iframe');
  const embedded = createBridgeEmbed(map);
  const direct = dialog.querySelector('.amap-direct');
  let liveMap;
  let request = 0;
  const coordinates = dialog.querySelector('[data-location-coordinates]');
  let trigger;

  dialog.addEventListener('close', () => {
    request++;
    liveMap?.destroy();
    liveMap=null;
    direct.hidden=true;
    embedded.hide();
    trigger?.focus({preventScroll:true});
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });

  window.openBridgeLocation = async (bridge, button) => {
    trigger = button;
    if(!hasBridgePosition(bridge)) bridge={...bridge,...window.bridgeAmapConfig?.coordinates?.[bridge.name]};
    const located=hasBridgePosition(bridge);
    dialog.querySelector('h2').textContent = bridge.name;
    dialog.querySelector('[data-location-area]').textContent = bridge.counties || bridge.area || '待核对';
    dialog.querySelector('[data-location-year]').textContent = bridge.year ? bridge.year + ' 年' : '待核对';
    coordinates.hidden = !located;
    coordinates.querySelector('dd').textContent = located ?
      bridge.latitude + '°N，' + bridge.longitude + '°E' : '';
    map.title = bridge.name + ' · 高德位置图';
    const opening=++request;
    const hasSdk=Boolean(window.bridgeAmapConfig?.key && window.bridgeAmapConfig?.serviceHost &&
      located);
    dialog.querySelector('[data-location-no-map]').hidden=located;
    dialog.querySelector('.bridge-location__note:last-child').hidden=!located;
    direct.hidden=!hasSdk;
    dialog.showModal();
    placeAppDialog(dialog);
    if(hasSdk) {
      const view=await mountBridgeMap(direct,bridge);
      if(opening!==request) {
        view?.destroy();
        return;
      }
      if(view) {
        liveMap=view;
        return;
      }
      direct.hidden=true;
    }
    if(located) embedded.show(bridge);
  };
})();
