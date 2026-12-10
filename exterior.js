/* ==========================================================================
   Sobre mí — the exterior

   The rest of the site is the lab; this page is outside. A pre-rendered
   meadow (tools/lab/build_exterior.py) sits fixed behind the story, and a
   one-quad WebGL shader displaces it by its depth map: the grass moves with
   the pointer (and sways slowly on its own, like wind), the mountains stay.
   No WebGL: the still image. Reduced motion: still image, no sway.
   ========================================================================== */
(function () {
  'use strict';

  var host = document.querySelector('.exterior__scene');
  if (!host) return;
  var BASE = 'assets/lab/exterior/exterior';
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = document.documentElement;

  /* Arriving through the door (see main.js): start from its light. */
  try {
    if (sessionStorage.getItem('pl-door') === '1') {
      sessionStorage.removeItem('pl-door');
      root.classList.add('from-door');
      setTimeout(function () { root.classList.add('from-door--done'); }, 40);
    }
  } catch (e) { /* storage blocked: no light, nothing else changes */ }

  var wide = window.innerWidth * Math.min(window.devicePixelRatio || 1, 1.5) > 1100;
  var img = new Image();
  img.className = 'exterior__img';
  img.alt = '';
  img.decoding = 'async';
  img.src = BASE + (wide ? '-1920' : '-960') + '.webp';
  host.appendChild(img);
  img.addEventListener('load', function () { host.classList.add('is-ready'); });

  if (reduced) return;

  var canvas = document.createElement('canvas');
  canvas.className = 'exterior__gl';
  var gl = canvas.getContext('webgl', { premultipliedAlpha: false, antialias: false });
  if (!gl) return;

  /* Cover-fit in the shader: the image keeps its aspect whatever the viewport. */
  var vs = 'attribute vec2 p;varying vec2 v;void main(){v=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0.,1.);}';
  var fs = 'precision mediump float;varying vec2 v;uniform sampler2D img,dep;uniform vec2 m,sc,of;' +
    'void main(){vec2 uv=v*sc+of;float d=texture2D(dep,uv).r;' +
    'vec2 o=m*d*vec2(.014,.008);gl_FragColor=texture2D(img,clamp(uv+o,.001,.999));}';
  function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }
  var prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);
  var buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var uM = gl.getUniformLocation(prog, 'm'), uSc = gl.getUniformLocation(prog, 'sc'), uOf = gl.getUniformLocation(prog, 'of');

  function tex(unit, image, name) {
    var t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.uniform1i(gl.getUniformLocation(prog, name), unit);
  }
  function size() {
    var dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    var W = window.innerWidth, H = window.innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    gl.viewport(0, 0, canvas.width, canvas.height);
    var ia = img.naturalWidth / img.naturalHeight, va = W / H, sx = 1, sy = 1;
    if (va > ia) sy = ia / va; else sx = va / ia;
    gl.uniform2f(uSc, sx, sy);
    gl.uniform2f(uOf, (1 - sx) / 2, (1 - sy) * 0.62);   // keep the horizon a bit high on tall screens
  }

  var mouse = [0, 0], target = [0, 0], t0 = performance.now(), visible = true;
  window.addEventListener('pointermove', function (e) {
    target = [(e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1];
  }, { passive: true });
  document.addEventListener('visibilitychange', function () {
    visible = !document.hidden;
    if (visible) requestAnimationFrame(frame);
  });
  function frame(now) {
    if (!visible) return;
    var t = (now - t0) / 1000;
    /* wind: two slow sines, so the sway never visibly repeats */
    var wx = Math.sin(t * 0.55) * 0.35 + Math.sin(t * 1.3 + 1.7) * 0.12;
    var wy = Math.sin(t * 0.4 + 0.6) * 0.1;
    mouse[0] += (target[0] - mouse[0]) * 0.06;
    mouse[1] += (target[1] - mouse[1]) * 0.06;
    gl.uniform2f(uM, mouse[0] + wx, mouse[1] + wy);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    requestAnimationFrame(frame);
  }

  var depth = new Image();
  depth.src = BASE + '-depth.webp';
  Promise.all([img.decode(), depth.decode()]).then(function () {
    tex(0, img, 'img'); tex(1, depth, 'dep');
    size();
    host.appendChild(canvas);
    requestAnimationFrame(function () { canvas.classList.add('is-ready'); });
    window.addEventListener('resize', size);
    requestAnimationFrame(frame);
  }).catch(function () { /* the still image stays */ });
})();
