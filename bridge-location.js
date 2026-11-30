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

let amapLoader;
window.mountBridgeMap = async (host, bridge, points=[]) => {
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
    const located=Number.isFinite(bridge?.longitude) && Number.isFinite(bridge?.latitude);
    const map=new AMap.Map(host,{
      viewMode:'2D',scrollWheel:true,resizeEnable:true,
      center:located ? [bridge.longitude,bridge.latitude] : [106.71,26.6],
      zoom:located ? 14 : 7,
    });
    const sourced=located ? [bridge] : points.filter(point=>Number.isFinite(point.longitude));
    if(sourced.length) {
      AMap.convertFrom(sourced.map(point=>[point.longitude,point.latitude]), 'gps', (status,result)=>{
        if(status!=='complete' || !result.locations || !host.offsetWidth) return;
        result.locations.forEach((position,index)=>{
          const label=document.createElement('span');
          label.className='amap-bridge-label';
          label.textContent=sourced[index].name;
          new AMap.Marker({map,position,title:sourced[index].name,label:{content:label.outerHTML,direction:'top'}});
        });
        if(located) map.setCenter(result.locations[0]);
      });
    }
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
    <iframe referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
    <dl>
      <div><dt>关联县域</dt><dd data-location-area></dd></div>
      <div><dt>通车年份</dt><dd data-location-year></dd></div>
      <div data-location-coordinates><dt>参考坐标（WGS84）</dt><dd></dd></div>
    </dl>
    <p class="bridge-location__note">高德加载或要求验证时，仍可查看窗口内的桥梁资料和参考坐标。</p>`;
  document.body.append(dialog);

  const map = dialog.querySelector('iframe');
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
    map.removeAttribute('src');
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
    const url = new URL('https://www.amap.com/ssr/embed/search');
    const located = Number.isFinite(bridge.longitude) && Number.isFinite(bridge.latitude);
    url.search = new URLSearchParams({
      keyword: bridge.name,
      lng: located ? String(bridge.longitude) : '106.7',
      lat: located ? String(bridge.latitude) : '26.6',
      platform: 'pc',
      src: 'qiaojian-guizhou',
      ...(located ? {radius:'5000'} : {}),
    });
    dialog.querySelector('h2').textContent = bridge.name;
    dialog.querySelector('[data-location-area]').textContent = bridge.counties || bridge.area || '待核对';
    dialog.querySelector('[data-location-year]').textContent = bridge.year ? bridge.year + ' 年' : '待核对';
    coordinates.hidden = !located;
    coordinates.querySelector('dd').textContent = located ?
      bridge.latitude + '°N，' + bridge.longitude + '°E' : '';
    map.title = bridge.name + ' · 高德位置图';
    const opening=++request;
    const hasSdk=Boolean(window.bridgeAmapConfig?.key && window.bridgeAmapConfig?.serviceHost &&
      (located || window.bridgeAmapConfig.coordinates?.[bridge.name]));
    map.hidden=hasSdk;
    direct.hidden=!hasSdk;
    dialog.showModal();
    placeAppDialog(dialog);
    if(hasSdk) {
      const known=window.bridgeAmapConfig.coordinates?.[bridge.name];
      const view=await mountBridgeMap(direct,located ? bridge : {...bridge,...known});
      if(opening!==request) {
        view?.destroy();
        return;
      }
      if(view) {
        liveMap=view;
        return;
      }
      direct.hidden=true;
      map.hidden=false;
    }
    map.src=url.href;
  };
})();
