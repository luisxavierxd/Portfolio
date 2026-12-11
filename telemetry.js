/* ==========================================================================
   Easter egg: telemetry mode. ↑↑↓↓←→←→BA on any page (Esc or the code again
   to leave). A race-engineer HUD reads the visitor, live: scroll speed, pointer
   speed, frame rate, connection, time on the page, with a scrolling trace.
   A circuit is drawn behind the landing hero (from any other page the code
   takes you there first) and the Elyos and MadRams cars, seen from above, race on it;
   every lap of each car is timed, with its best kept.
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
    if (pos === CODE.length) { pos = 0; start(); }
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
  var trace = [];

  window.addEventListener('pointermove', function (e) {
    var now = performance.now();
    if (lastPx) {
      var d = Math.hypot(e.clientX - lastPx[0], e.clientY - lastPx[1]);
      ptrV = ptrV * 0.7 + (d / Math.max(1, now - lastPt) * 1000) * 0.3;
    }
    lastPx = [e.clientX, e.clientY]; lastPt = now;
  }, { passive: true });


  /* The race lives on the landing page: anywhere else the code takes you there. */
  function start() {
    if (on || document.querySelector('.hero')) { toggle(); return; }
    try { sessionStorage.setItem('lx-telemetry', '1'); } catch (e) { /* blocked */ }
    var lang = (document.documentElement.lang || 'es').indexOf('en') === 0 ? '?lang=en' : '';
    location.href = './' + lang;
  }
  var scope = document.querySelector('.hero__scope');
  if (scope) {
    scope.addEventListener('click', toggle);
    scope.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
  }
  try {
    if (document.querySelector('.hero') && sessionStorage.getItem('lx-telemetry') === '1') {
      sessionStorage.removeItem('lx-telemetry');
      setTimeout(toggle, 300);
    }
  } catch (e) { /* blocked */ }

  function toggle() {
    on = !on;
    document.documentElement.classList.toggle('telemetry', on);
    if (on) { build(); buildTrack(); t0 = performance.now(); raf = requestAnimationFrame(tick); }
    else { cancelAnimationFrame(raf); if (hud) hud.remove(); hud = null; dropTrack(); }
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
      row('elyos', 'ELYOS', '') + row('madrams', 'MADRAMS', '') +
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
    race(now);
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
  /* ---- The race: a closed circuit and two cars on it ---------------------- */
  var NS = 'http://www.w3.org/2000/svg';
  var track = null, path = null, len = 0, cars = [], lastNow = 0;
  var CARS = [
    { id: 'elyos', src: 'assets/eggs/elyos-top.webp', w: 64, ratio: 68 / 222, lap: 6.8, lane: -10 },
    { id: 'madrams', src: 'assets/eggs/madrams-top.webp', w: 46, ratio: 178 / 222, lap: 7.4, lane: 10 }
  ];

  /* closed Catmull-Rom through the points, as cubic Béziers */
  function loop(pts) {
    var d = 'M' + pts[0][0] + ' ' + pts[0][1], n = pts.length;
    for (var i = 0; i < n; i++) {
      var p0 = pts[(i - 1 + n) % n], p1 = pts[i], p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n];
      d += ' C' + (p1[0] + (p2[0] - p0[0]) / 6) + ' ' + (p1[1] + (p2[1] - p0[1]) / 6) + ' ' +
        (p2[0] - (p3[0] - p1[0]) / 6) + ' ' + (p2[1] - (p3[1] - p1[1]) / 6) + ' ' + p2[0] + ' ' + p2[1];
    }
    return d + 'Z';
  }

  /* below the sticky header (60px) in both */
  var HERO_PTS = [[0.04, 0.58], [0.07, 0.24], [0.3, 0.15], [0.46, 0.3], [0.6, 0.15], [0.9, 0.17],
    [0.97, 0.46], [0.9, 0.86], [0.66, 0.93], [0.5, 0.76], [0.32, 0.93], [0.09, 0.9]];
  var EDGE_PTS = [[0.03, 0.52], [0.04, 0.18], [0.2, 0.12], [0.5, 0.13], [0.8, 0.12], [0.96, 0.18],
    [0.97, 0.52], [0.96, 0.88], [0.8, 0.95], [0.5, 0.94], [0.2, 0.95], [0.04, 0.88]];

  function buildTrack() {
    dropTrack();
    var hero = document.querySelector('.hero');
    if (!hero) return;
    var host = hero;
    var W = hero ? hero.offsetWidth : window.innerWidth, H = hero ? hero.offsetHeight : window.innerHeight;
    track = document.createElementNS(NS, 'svg');
    track.setAttribute('class', 'race' + (hero ? ' race--hero' : ' race--screen'));
    track.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    track.setAttribute('aria-hidden', 'true');
    var pts = (hero ? HERO_PTS : EDGE_PTS).map(function (q) { return [Math.round(q[0] * W), Math.round(q[1] * H)]; });
    var d = loop(pts);
    ['race__kerb', 'race__asphalt', 'race__line'].forEach(function (c) {
      var e = document.createElementNS(NS, 'path');
      e.setAttribute('d', d); e.setAttribute('class', c); track.appendChild(e);
      if (c === 'race__asphalt') path = e;
    });
    var flag = document.createElementNS(NS, 'rect');
    flag.setAttribute('x', pts[0][0] - 14); flag.setAttribute('y', pts[0][1] - 2);
    flag.setAttribute('width', 28); flag.setAttribute('height', 4); flag.setAttribute('class', 'race__start');
    track.appendChild(flag);
    if (hero) hero.classList.add('has-race');
    host.insertBefore(track, host.firstChild);
    len = path.getTotalLength();
    var now = performance.now();
    cars = CARS.map(function (c, i) {
      var img = document.createElementNS(NS, 'image');
      img.setAttribute('href', c.src); img.setAttribute('width', c.w); img.setAttribute('height', c.w * c.ratio);
      img.setAttribute('class', 'race__car');
      track.appendChild(img);
      return { c: c, el: img, s: i * 30, lapStart: now, base: len / c.lap, pace: 0.9 + Math.random() * 0.2, push: 1, laps: 0, total: 0 };
    });
    lastNow = now;
  }
  function dropTrack() {
    if (track) track.remove();
    var hero = document.querySelector('.hero.has-race');
    if (hero) hero.classList.remove('has-race');
    track = null; cars = [];
  }

  function race(now) {
    if (!track) return;
    var dt = Math.min(0.05, (now - lastNow) / 1000); lastNow = now;
    for (var i = 0; i < cars.length; i++) {
      var k = cars[i];
      /* random pace: a new rhythm every lap (±12 %) and a drift inside the lap (±15 %),
         so the two cars swap places instead of running in lockstep */
      k.push = Math.min(1.15, Math.max(0.85, k.push + (Math.random() - 0.5) * 0.06));
      k.s += k.base * k.pace * k.push * dt;
      if (k.s >= len) {
        k.s -= len;
        k.total += now - k.lapStart; k.laps += 1; k.lapStart = now;
        k.pace = 0.88 + Math.random() * 0.24;
      }
      var a = path.getPointAtLength(k.s), b = path.getPointAtLength((k.s + 4) % len);
      var ang = Math.atan2(b.y - a.y, b.x - a.x), nx = -Math.sin(ang), ny = Math.cos(ang);
      var x = a.x + nx * k.c.lane, y = a.y + ny * k.c.lane, w = k.c.w, h = w * k.c.ratio;
      k.el.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') rotate(' +
        (ang * 180 / Math.PI).toFixed(1) + ') translate(' + (-w / 2) + ' ' + (-h / 2) + ')');
      // current lap, then the time accumulated over the laps already done (and how many)
      set(k.c.id, fmt(now - k.lapStart) + ' · ' + T('V', 'L') + k.laps + ' ' + fmt(k.total));
    }
  }
  var raceTimer = null;
  window.addEventListener('resize', function () {
    if (!on) return;
    clearTimeout(raceTimer); raceTimer = setTimeout(buildTrack, 200);
  });
})();
