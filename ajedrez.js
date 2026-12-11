/* ==========================================================================
   Easter egg: 1+0 bullet against a ~2275 bot (Luis's Lichess rating).
   A knight hidden beside "Habilidades" opens it. Rules: chess.js (BSD-2).
   Engine: Stockfish 11 (GPL-3, assets/chess) in a Web Worker with
   UCI_LimitStrength / UCI_Elo 2275; it gets the real clock times on every move,
   so it plays bullet speed too. Everything loads only when the knight is clicked.
   ========================================================================== */
(function () {
  'use strict';

  var btn = document.querySelector('.chess-egg');
  if (!btn) return;

  var ELO = 2275, BASE = 60000;
  var GLYPH = { wk: '♔', wq: '♕', wr: '♖', wb: '♗', wn: '♘', wp: '♙', bk: '♚', bq: '♛', br: '♜', bb: '♝', bn: '♞', bp: '♟' };
  var es = function () { return (document.documentElement.lang || 'es').indexOf('en') !== 0; };
  var T = function (a, b) { return es() ? a : b; };

  var Chess, game, engine, dlg, boardEl, statusEl, clockEls, topClock, bottomClock, selected = null, lastMove = null;
  var clock = { w: BASE, b: BASE }, turnStart = 0, ticker = null, over = false, started = false, flipped = false;

  btn.addEventListener('click', open);

  function open() {
    if (dlg) { dlg.showModal(); return; }
    import('./assets/chess/chess.mjs').then(function (m) {
      Chess = m.Chess;
      build();
      engine = new Worker('assets/chess/stockfish.js');
      engine.onmessage = onEngine;
      send('uci');
      send('setoption name UCI_LimitStrength value true');
      send('setoption name UCI_Elo value ' + ELO);
      send('isready');
      newGame();
      dlg.showModal();
    });
  }

  function send(c) { engine.postMessage(c); }

  function build() {
    dlg = document.createElement('dialog');
    dlg.className = 'chess';
    dlg.setAttribute('aria-label', T('Ajedrez bullet 1+0', '1+0 bullet chess'));
    dlg.innerHTML =
      '<div class="chess__top"><span class="chess__clock" data-c="b">1:00</span>' +
      '<span class="chess__who"></span>' +
      '<button class="chess__close" type="button" aria-label="' + T('Cerrar', 'Close') + '">×</button></div>' +
      '<div class="chess__board" role="grid"></div>' +
      '<div class="chess__bottom"><span class="chess__clock" data-c="w">1:00</span>' +
      '<span class="chess__status" aria-live="polite"></span>' +
      '<button class="chess__resign" type="button">' + T('Rendirse', 'Resign') + '</button>' +
      '<button class="chess__again" type="button">' + T('Revancha', 'Rematch') + '</button></div>' +
      '<p class="chess__record" aria-live="polite"></p>' +
      '<p class="chess__note">' + T('Tú juegas con blancas en la primera; luego se alternan. Igual que en ', 'You take white first, then colours alternate. Same as on ') +
      '<a href="https://lichess.org/@/luisxavierxd" target="_blank" rel="noopener noreferrer">Lichess</a>.</p>';
    document.body.appendChild(dlg);
    boardEl = dlg.querySelector('.chess__board');
    statusEl = dlg.querySelector('.chess__status');
    topClock = dlg.querySelector('[data-c="b"]'); bottomClock = dlg.querySelector('[data-c="w"]');
    dlg.querySelector('.chess__resign').addEventListener('click', function () {
      if (!over) end(T('Te rendiste. Gana el bot.', 'You resigned. The bot wins.'), 'l');
    });
    dlg.querySelector('.chess__close').addEventListener('click', function () { dlg.close(); });
    dlg.querySelector('.chess__again').addEventListener('click', function () { flipped = !flipped; newGame(); });
    dlg.addEventListener('close', stopClock);
    boardEl.addEventListener('pointerdown', onDown);
    boardEl.addEventListener('pointermove', onMove);
    boardEl.addEventListener('pointerup', onUp);
    boardEl.addEventListener('pointercancel', onUp);
  }

  function me() { return flipped ? 'b' : 'w'; }

  function newGame() {
    game = new Chess();
    clock = { w: BASE, b: BASE };
    selected = null; lastMove = null; over = false; started = false; banner = null;
    stopClock();
    send('ucinewgame'); send('isready');
    // the bot's rating is set to Luis's own Lichess bullet rating
    dlg.querySelector('.chess__who').textContent = 'Bot ~' + ELO + ' · ' + T('mi rating máximo en Lichess', 'my peak Lichess rating');
    clockEls = flipped ? { w: topClock, b: bottomClock } : { w: bottomClock, b: topClock };   // yours is always at the bottom
    drawRecord();
    status(T('Te toca: el reloj arranca con tu primera jugada.', 'Your move: the clock starts with your first move.'));
    if (flipped) status(T('El bot abre con blancas.', 'The bot opens with white.'));
    render();
    if (game.turn() !== me()) think();
  }

  function render() {
    var b = game.board(), html = '';
    var legal = selected ? game.moves({ square: selected, verbose: true }).map(function (m) { return m.to; }) : [];
    for (var r = 0; r < 8; r++) {
      for (var f = 0; f < 8; f++) {
        var rr = flipped ? 7 - r : r, ff = flipped ? 7 - f : f;
        var sq = 'abcdefgh'[ff] + (8 - rr), p = b[rr][ff];
        var cls = 'sq ' + ((rr + ff) % 2 ? 'sq--d' : 'sq--l');
        if (sq === selected) cls += ' is-sel';
        if (lastMove && (sq === lastMove.from || sq === lastMove.to)) cls += ' is-last';
        if (legal.indexOf(sq) >= 0) cls += p ? ' is-cap' : ' is-dot';
        html += '<button type="button" class="' + cls + '" data-sq="' + sq + '" aria-label="' + sq + (p ? ' ' + p.color + p.type : '') + '">' +
          (p ? '<span class="pc pc--' + p.color + '">' + GLYPH[p.color + p.type] + '</span>' : '') + '</button>';
      }
    }
    boardEl.innerHTML = html + bannerHtml();
    drawClocks();
  }

  /* Drag or click, both through pointer events on the board (one listener, survives re-renders). */
  var drag = null;
  function sqAt(x, y) {
    var el = document.elementFromPoint(x, y);
    el = el && el.closest ? el.closest('.sq') : null;
    return el ? el.getAttribute('data-sq') : null;
  }
  function tryMove(from, to) {
    var mv = null;
    try { mv = game.move({ from: from, to: to, promotion: 'q' }); } catch (err) { mv = null; }
    if (mv) played(mv);
    return mv;
  }
  function onDown(e) {
    if (over || game.turn() !== me()) return;
    var sq = sqAt(e.clientX, e.clientY);
    if (!sq) return;
    var p = game.get(sq);
    if (selected && selected !== sq && tryMove(selected, sq)) return;    // click-click
    if (!(p && p.color === me())) { selected = null; render(); return; }
    selected = sq;
    render();
    var src = boardEl.querySelector('[data-sq="' + sq + '"] .pc');
    if (!src) return;
    var r = src.getBoundingClientRect();
    var ghost = src.cloneNode(true);
    ghost.className += ' pc--ghost';
    ghost.style.width = r.width + 'px'; ghost.style.fontSize = getComputedStyle(src).fontSize;
    dlg.appendChild(ghost);   // inside the dialog: it lives in the top layer
    src.style.opacity = '0.3';
    drag = { from: sq, ghost: ghost, src: src, moved: false, x: e.clientX, y: e.clientY };
    place(e.clientX, e.clientY);
    boardEl.setPointerCapture(e.pointerId);
    e.preventDefault();
  }
  function place(x, y) { drag.ghost.style.transform = 'translate(' + (x - drag.ghost.offsetWidth / 2) + 'px,' + (y - drag.ghost.offsetHeight / 2) + 'px)'; }
  function onMove(e) {
    if (!drag) return;
    if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4) drag.moved = true;
    place(e.clientX, e.clientY);
  }
  function onUp(e) {
    if (!drag) return;
    var d = drag; drag = null;
    d.ghost.remove();
    var to = sqAt(e.clientX, e.clientY);
    if (d.moved && to && to !== d.from && tryMove(d.from, to)) return;
    d.src.style.opacity = '';
    if (d.moved) { selected = null; render(); }      // dropped off-board / illegal: snap back
  }

  function played(mv) {
    var now = performance.now();
    if (started) clock[mv.color] -= now - turnStart;   // 1+0: no increment
    else status('');
    started = true;
    turnStart = now;
    selected = null; lastMove = mv;
    render();
    if (!checkEnd()) {
      startClock();
      if (game.turn() !== me()) think();
    }
  }

  function think() {
    send('position fen ' + game.fen());
    send('go wtime ' + Math.max(50, Math.round(clock.w)) + ' btime ' + Math.max(50, Math.round(clock.b)) + ' winc 0 binc 0');
  }

  function onEngine(e) {
    var line = String(e.data);
    if (line.indexOf('bestmove') !== 0 || over) return;
    var u = line.split(' ')[1];
    if (!u || u === '(none)') return;
    var mv = null;
    try { mv = game.move({ from: u.slice(0, 2), to: u.slice(2, 4), promotion: u[4] || 'q' }); } catch (err) { mv = null; }
    if (mv) played(mv);
  }

  function startClock() {
    stopClock();
    ticker = setInterval(function () {
      drawClocks();
      var c = game.turn(), left = clock[c] - (performance.now() - turnStart);
      if (left <= 0) { clock[c] = 0; end(c === me() ? T('Se te acabó el tiempo. Gana el bot.', 'You flagged. The bot wins.') : T('Al bot se le acabó el tiempo. ¡Ganaste!', 'The bot flagged. You win!'), c === me() ? 'l' : 'w'); }
    }, 100);
  }
  function stopClock() { if (ticker) { clearInterval(ticker); ticker = null; } }

  function drawClocks() {
    ['w', 'b'].forEach(function (c) {
      var t = clock[c];
      if (started && !over && game.turn() === c) t -= performance.now() - turnStart;
      t = Math.max(0, t);
      var s = Math.floor(t / 1000);
      clockEls[c].textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') + (t < 10000 ? '.' + Math.floor(t % 1000 / 100) : '');
      clockEls[c].classList.toggle('is-run', started && !over && game.turn() === c);
      clockEls[c].classList.toggle('is-low', t < 10000);
    });
  }

  function checkEnd() {
    if (!game.isGameOver()) return false;
    if (game.isCheckmate()) end(game.turn() === me() ? T('Jaque mate. Gana el bot.', 'Checkmate. The bot wins.') : T('¡Jaque mate! Ganaste.', 'Checkmate! You win.'), game.turn() === me() ? 'l' : 'w');
    else end(T('Tablas.', 'Draw.'), 'd');
    return true;
  }

  var banner = null;   // {big, small, kind} once the game is over
  function bannerHtml() {
    if (!banner) return '';
    return '<div class="chess__banner chess__banner--' + banner.kind + '" role="status">' +
      '<span class="chess__banner-big">' + banner.big + '</span><span class="chess__banner-small">' + banner.small + '</span></div>';
  }
  function end(msg, result) {
    over = true; stopClock(); send('stop'); status(msg);
    var mate = game.isCheckmate();
    banner = {
      kind: result === 'w' ? 'win' : result === 'l' ? 'loss' : 'draw',
      big: mate ? T('¡Jaque mate!', 'Checkmate!') : result === 'd' ? T('Tablas', 'Draw') :
        result === 'w' ? T('¡Ganaste!', 'You win!') : T('Gana el bot', 'The bot wins'),
      small: msg
    };
    render(); drawClocks();
    if (result && started) { var r = record(); r[result] += 1; saveRecord(r); }   // a game counts once a move was made
    drawRecord();
  }

  /* Your score against the bot, kept in this browser only (localStorage). */
  var KEY = 'lx-chess-record';
  function record() {
    try { var r = JSON.parse(localStorage.getItem(KEY)); if (r && 'w' in r) return r; } catch (e) { /* blocked */ }
    return { w: 0, l: 0, d: 0 };
  }
  function saveRecord(r) { try { localStorage.setItem(KEY, JSON.stringify(r)); } catch (e) { /* blocked */ } }
  function drawRecord() {
    var r = record(), el = dlg.querySelector('.chess__record');
    el.textContent = T('Tu récord contra el bot: ', 'Your record vs the bot: ') + r.w + T(' ganadas · ', ' won · ') +
      r.l + T(' perdidas · ', ' lost · ') + r.d + T(' tablas', ' drawn');
  }
  function status(t) { statusEl.textContent = t; }
})();
