(() => {
  'use strict';
  const trigger = document.querySelector('.campus-map-link');
  const dialog = document.querySelector('#campus-map');
  if (!dialog?.showModal) return; // The link still opens the original PNG.
  const view = dialog.querySelector('.map-viewport');
  const image = view.querySelector('img');
  const zoomIn = dialog.querySelector('[data-map-control="in"]');
  const zoomOut = dialog.querySelector('[data-map-control="out"]');
  const pointers = new Map();
  const maxZoom = 6;
  const clamp = (n, min, max) => Math.min(max, Math.max(min, n));
  let scale = 1, x = 0, y = 0, tap;

  function draw() {
    x = clamp(x, view.clientWidth * (1 - scale), 0);
    y = clamp(y, view.clientHeight * (1 - scale), 0);
    image.style.transform = `translate(${x}px, ${y}px) scale(${scale})`;
    view.classList.toggle('zoomed', scale > 1);
    zoomOut.disabled = scale === 1;
    zoomIn.disabled = scale === maxZoom;
  }
  function fit() {
    scale = 1;
    x = y = 0;
    draw();
  }
  function zoom(factor, cx = view.clientWidth / 2, cy = view.clientHeight / 2) {
    const next = clamp(scale * factor, 1, maxZoom);
    x = cx - (cx - x) * next / scale;
    y = cy - (cy - y) * next / scale;
    scale = next;
    draw();
  }

  trigger.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    dialog.showModal();
    fit();
  });
  dialog.addEventListener('close', () => {
    pointers.clear();
    tap = null;
  });
  dialog.addEventListener('click', event => {
    const action = event.target.closest('[data-map-control]')?.dataset.mapControl;
    if (action === 'close' || event.target === dialog) dialog.close();
    if (action === 'fit') fit();
    if (action === 'in') zoom(1.6);
    if (action === 'out') zoom(1 / 1.6);
  });
  view.addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    switch (event.key) {
      case '+': case '=': zoom(1.6); break;
      case '-': zoom(1 / 1.6); break;
      case '0': fit(); break;
      case 'ArrowLeft': x += 50; break;
      case 'ArrowRight': x -= 50; break;
      case 'ArrowUp': y += 50; break;
      case 'ArrowDown': y -= 50; break;
      default: return;
    }
    event.preventDefault();
    draw();
  });
  // Keep the map point under the fingers stationary during a pinch.
  function point(event) {
    const bounds = view.getBoundingClientRect();
    return {x:event.clientX - bounds.left, y:event.clientY - bounds.top};
  }
  const distance = (a,b) => Math.hypot(a.x - b.x, a.y - b.y);
  view.addEventListener('pointerdown', event => {
    if (event.button !== 0 || pointers.size >= 2) return;
    view.setPointerCapture(event.pointerId);
    const p = point(event);
    pointers.set(event.pointerId, p);
    tap = pointers.size === 1 && scale === 1 ? p : null;
  });
  view.addEventListener('pointermove', event => {
    const previous = pointers.get(event.pointerId);
    if (!previous) return;
    const p = point(event);
    if (tap && distance(tap, p) > 6) tap = null;
    pointers.set(event.pointerId, p);
    if (pointers.size === 1) {
      x += p.x - previous.x;
      y += p.y - previous.y;
    } else {
      const other = [...pointers.values()].find(value => value !== p);
      const ratio = distance(p, other) / Math.max(1, distance(previous, other));
      zoom(ratio, other.x, other.y);
      return;
    }
    draw();
  });
  function release(event) {
    if (!pointers.delete(event.pointerId)) return;
    if (tap && event.type === 'pointerup') zoom(2.5, tap.x, tap.y);
    tap = null;
  }
  view.addEventListener('pointerup', release);
  view.addEventListener('pointercancel', release);
  view.addEventListener('lostpointercapture', release);
  window.addEventListener('resize', () => { if (dialog.open) fit(); });
})();
