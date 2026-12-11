/* ==========================================================================
   Easter egg: telemetry mode. ↑↑↓↓←→←→BA on any page (Esc or the code again
   to leave). A race-engineer HUD reads the visitor, live: scroll speed, pointer
   speed, frame rate, connection, time on the page, with a scrolling trace.
   On the landing page the Nürburgring car goes on a hot lap (8× speed) and
   every lap is timed, with the best one kept.
   ========================================================================== */
(function () {
  'use strict';

  var CODE = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
  var pos = 0, on = false, hud = null, raf = 0;
  var es = function () { return (document.documentElement.lang || 'es').indexOf('en') !== 0; };
  var T = function (a, b) { return es() ? a : b; };

  document.addEventListener('keydown', function (e) {
    if (on && e.key === 'Escape') { toggle(); return; }
    var k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    pos = k === CODE[pos] ? pos + 1 : (k === CODE[0] ? 1 : 0);
    if (pos === CODE.length) { pos = 0; toggle(); }
    if (k.length === 1 && !/^(INPUT|TEXTAREA|SELECT)$/.test((e.target.tagName || ''))) {
      typed = (typed + k).slice(-7);
      if (typed === 'madrams') { typed = ''; drive(); }
    }
  });

  /* Easter egg: typing "madrams" sends the MadRams Baja chassis (side view of the CAD
     model from the MadRams advanced CAD course) across the bottom of the screen. */
  var typed = '';
  function drive() {
    if (document.querySelector('.egg-car')) return;
    var car = document.createElement('img');
    car.className = 'egg-car';
    car.alt = '';
    car.src = 'assets/eggs/madrams.webp';
    car.addEventListener('animationend', function () { car.remove(); });
    document.body.appendChild(car);
  }

  /* live inputs */
  var scrollV = 0, lastY = window.scrollY, lastT = performance.now();
  var ptrV = 0, lastPx = null, lastPt = 0;
  var frames = 0, fps = 0, fpsT = performance.now(), t0 = performance.now();
  var trace = [], lapNow = 0, lastLap = null, bestLap = null;

  window.addEventListener('pointermove', function (e) {
    var now = performance.now();
    if (lastPx) {
      var d = Math.hypot(e.clientX - lastPx[0], e.clientY - lastPx[1]);
      ptrV = ptrV * 0.7 + (d / Math.max(1, now - lastPt) * 1000) * 0.3;
    }
    lastPx = [e.clientX, e.clientY]; lastPt = now;
  }, { passive: true });

  document.addEventListener('circuit:lap', function (e) {
    if (!on) return;
    lastLap = e.detail.ms;
    if (bestLap === null || lastLap < bestLap) bestLap = lastLap;
    lapNow = performance.now();
  });

  function toggle() {
    on = !on;
    document.documentElement.classList.toggle('telemetry', on);
    window.circuitSpeed = on ? 8 : 1;
    if (on) { build(); t0 = lapNow = performance.now(); raf = requestAnimationFrame(tick); }
    else { cancelAnimationFrame(raf); if (hud) hud.remove(); hud = null; }
  }

  function build() {
    hud = document.createElement('aside');
    hud.className = 'tele';
    hud.setAttribute('aria-label', T('Modo telemetría', 'Telemetry mode'));
    hud.innerHTML =
      '<p class="tele__head"><span class="tele__rec"></span>' + T('TELEMETRÍA · EN VIVO', 'TELEMETRY · LIVE') +
      '<button class="tele__x" type="button" aria-label="' + T('Salir', 'Exit') + '">×</button></p>' +
      row('scroll', T('SCROLL', 'SCROLL'), 'px/s') + row('ptr', T('PUNTERO', 'POINTER'), 'px/s') +
      row('fps', 'FPS', 'Hz') + row('net', T('ENLACE', 'LINK'), '') + row('time', T('EN PÁGINA', 'ON PAGE'), '') +
      (document.querySelector('.about__circuit') ? row('lap', T('VUELTA', 'LAP'), '') + row('last', T('ÚLTIMA', 'LAST'), '') + row('best', T('MEJOR', 'BEST'), '') : '') +
      '<canvas class="tele__trace" width="240" height="56"></canvas>' +
      '<p class="tele__foot">' + T('Esc para salir', 'Esc to exit') + '</p>';
    document.body.appendChild(hud);
    hud.querySelector('.tele__x').addEventListener('click', toggle);
  }
  function row(id, k, unit) {
    return '<p class="tele__row"><span class="tele__k">' + k + '</span><span class="tele__v" data-v="' + id + '">–</span><span class="tele__u">' + unit + '</span></p>';
  }
  function set(id, v) { var el = hud.querySelector('[data-v="' + id + '"]'); if (el) el.textContent = v; }
  function fmt(ms) {
    if (ms === null) return '–';
    var s = ms / 1000;
    return Math.floor(s / 60) + ':' + (s % 60).toFixed(3).padStart(6, '0');
  }

  function tick(now) {
    if (!on) return;
    var dy = Math.abs(window.scrollY - lastY), dt = Math.max(1, now - lastT);
    scrollV = scrollV * 0.85 + (dy / dt * 1000) * 0.15;
    lastY = window.scrollY; lastT = now;
    ptrV *= 0.96;
    frames++;
    if (now - fpsT >= 500) { fps = frames * 1000 / (now - fpsT); frames = 0; fpsT = now; }
    set('scroll', Math.round(scrollV));
    set('ptr', Math.round(ptrV));
    set('fps', Math.round(fps));
    var c = navigator.connection;
    set('net', c && c.effectiveType ? c.effectiveType.toUpperCase() + (c.downlink ? ' · ' + c.downlink + ' Mb/s' : '') : '—');
    var on_ = (now - t0) / 1000;
    set('time', Math.floor(on_ / 60) + ':' + String(Math.floor(on_ % 60)).padStart(2, '0'));
    set('lap', fmt(now - lapNow)); set('last', fmt(lastLap)); set('best', fmt(bestLap));
    drawTrace();
    raf = requestAnimationFrame(tick);
  }

  function drawTrace() {
    var cv = hud.querySelector('.tele__trace'), g = cv.getContext('2d');
    trace.push(Math.min(1, scrollV / 4000)); if (trace.length > cv.width) trace.shift();
    g.clearRect(0, 0, cv.width, cv.height);
    g.strokeStyle = 'rgba(255,176,0,0.18)'; g.lineWidth = 1;
    for (var y = 14; y < cv.height; y += 14) { g.beginPath(); g.moveTo(0, y); g.lineTo(cv.width, y); g.stroke(); }
    g.strokeStyle = '#ffb000'; g.lineWidth = 2; g.beginPath();
    for (var i = 0; i < trace.length; i++) {
      var x = cv.width - trace.length + i, yy = cv.height - 4 - trace[i] * (cv.height - 8);
      if (i) g.lineTo(x, yy); else g.moveTo(x, yy);
    }
    g.stroke();
  }
})();
