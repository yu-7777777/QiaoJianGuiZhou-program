(() => {
  const dialog = document.createElement('dialog');
  dialog.className = 'bridge-location';
  dialog.setAttribute('aria-labelledby', 'bridgeLocationTitle');
  dialog.innerHTML = `
    <div class="bridge-location__header">
      <div><p>高德地图</p><h2 id="bridgeLocationTitle"></h2></div>
      <form method="dialog"><button aria-label="关闭桥址窗口" autofocus>×</button></form>
    </div>
    <iframe referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
    <dl>
      <div><dt>关联县域</dt><dd data-location-area></dd></div>
      <div><dt>通车年份</dt><dd data-location-year></dd></div>
      <div data-location-coordinates><dt>参考坐标（WGS84）</dt><dd></dd></div>
    </dl>
    <p class="bridge-location__note">高德加载或要求验证时，仍可查看窗口内的桥梁资料和参考坐标。</p>`;
  document.body.append(dialog);

  const map = dialog.querySelector('iframe');
  const coordinates = dialog.querySelector('[data-location-coordinates]');
  let trigger;

  dialog.addEventListener('close', () => {
    map.removeAttribute('src');
    trigger?.focus({preventScroll:true});
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });

  window.openBridgeLocation = (bridge, button) => {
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
    map.src = url.href;
    dialog.showModal();
  };
})();
