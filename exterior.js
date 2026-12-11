/* ==========================================================================
   Fuera del tablero (aficiones.html) — the hidden exterior

   The lake still (Unreal Engine 5.8) sits in a 16:9 stage that always covers
   the viewport, so the reader drawn on the branch stays on the branch at any
   screen size. The stage drifts a little with the pointer; reduced motion
   keeps it still. Arriving through the door, the page fades in from its light.
   ========================================================================== */
(function () {
  'use strict';

  var stage = document.querySelector('.exterior__stage');
  var img = document.querySelector('.exterior__img');
  if (!stage || !img) return;
  var root = document.documentElement;

  try {
    if (sessionStorage.getItem('pl-door') === '1') {
      sessionStorage.removeItem('pl-door');
      root.classList.add('from-door');
      setTimeout(function () { root.classList.add('from-door--done'); }, 40);
    }
  } catch (e) { /* storage blocked: no light on arrival, nothing else changes */ }

  var reader = document.querySelector('.reader'), list = document.getElementById('reader-list');
  if (reader && list) {
    reader.addEventListener('click', function () {
      var open = list.hidden;
      list.hidden = !open;
      reader.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  function ready() { document.querySelector('.exterior__scene').classList.add('is-ready'); }
  if (img.complete) ready(); else img.addEventListener('load', ready);

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var target = [0, 0], cur = [0, 0], running = false;
  window.addEventListener('pointermove', function (e) {
    target = [(e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1];
    if (!running) { running = true; requestAnimationFrame(tick); }
  }, { passive: true });
  function tick() {
    cur[0] += (target[0] - cur[0]) * 0.06;
    cur[1] += (target[1] - cur[1]) * 0.06;
    stage.style.transform = 'translate(-50%, -50%) scale(1.04) translate(' +
      (-cur[0] * 1.2).toFixed(3) + '%, ' + (-cur[1] * 0.8).toFixed(3) + '%)';
    running = Math.abs(target[0] - cur[0]) + Math.abs(target[1] - cur[1]) > 0.001;
    if (running) requestAnimationFrame(tick);
  }
})();
