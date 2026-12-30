// «Легенда о волчице»: девять картин под голос рассказчицы и музыку, поверх любой страницы или игры.
// Подключение: <script src="legend/legend.data.js"></script><script src="legend/legend.js"></script>
//   Legend.warm()                          — заранее подгрузить звук и картины
//   Legend.play({ muted, end(watched) })   — показать; вызывать из обработчика нажатия, иначе браузер не даст звук
//   Legend.on, Legend.skip()               — идёт ли показ; прервать
// Вид: --lgd-font и --lgd-accent на :root. Касание, пробел и → листают дальше, ← назад, P ставит паузу, Esc пропускает.
'use strict';
const Legend = (() => {
  const DIR = 'legend/', S = LEGEND.shots, END = LEGEND.dur, calm = matchMedia('(prefers-reduced-motion: reduce)');
  const ss = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }, SILENCE = 'data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQIAAAAAAA==';
  const CSS = `
.lgd{position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;border-radius:0;background:#000;color:#f4ecdc;overflow:hidden;cursor:pointer;user-select:none;-webkit-user-select:none;-webkit-tap-highlight-color:transparent}
.lgd::backdrop{background:#000}
.lgd *{box-sizing:border-box}
.lgd-v,.lgd-s,.lgd-s img{position:absolute;inset:0;width:100%;height:100%}
.lgd-s{opacity:0}.lgd-s img{object-fit:cover;object-position:var(--x) 50%;display:block}
.lgd-v::after{content:"";position:absolute;inset:auto 0 0;height:46%;background:linear-gradient(#0000,#000c 82%)}
.lgd h2{position:absolute;left:0;right:0;top:22%;margin:0;padding:0 20px;text-align:center;font:400 clamp(34px,6.4vw,92px)/1.08 var(--lgd-font,Forum,Georgia,serif);letter-spacing:.08em;color:#ecd6a8;text-shadow:0 2px 24px #000;opacity:0}
.lgd h2 br{display:none}
.lgd-t{position:absolute;left:50%;bottom:max(38px,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(900px,calc(100% - 40px));margin:0;text-align:center;font-size:clamp(19px,2.1vw,28px);line-height:1.42;text-wrap:balance;text-shadow:0 1px 3px #000,0 0 18px #000;transition:opacity .5s}
.lgd-t span{opacity:0;transition:opacity .6s}.lgd-t .on{opacity:1}
.lgd-c{position:absolute;left:0;right:0;bottom:30px;margin:0;text-align:center;font-size:14px;color:#cfc4ae;opacity:0}
.lgd nav{position:absolute;top:max(12px,env(safe-area-inset-top));right:12px;display:flex;gap:8px}
.lgd button{font:inherit;font-size:16px;color:#f4ecdc;background:#000000a6;border:0;border-radius:4px;min-height:44px;padding:8px 16px;margin:0;box-shadow:none;cursor:pointer}
.lgd button:hover{background:#2b2620}.lgd button:focus-visible{outline:3px solid var(--lgd-accent,#d8b36a);outline-offset:2px}
.lgd-p{position:absolute;left:12px;right:12px;bottom:12px;display:flex;gap:4px;pointer-events:none}
.lgd-p i{flex:1;height:3px;background:linear-gradient(90deg,var(--lgd-accent,#d8b36a) var(--w,0%),#ffffff38 0)}
.lgd-m{position:absolute;left:0;right:0;top:46%;margin:0;padding:0 20px;text-align:center;font-size:20px;text-shadow:0 1px 8px #000;display:none}
.lgd.wait .lgd-m,.lgd.tap .lgd-m,.lgd.held .lgd-m{display:block}
@media(max-aspect-ratio:1/1){.lgd-v{height:66%}.lgd-v::after{height:16%;background:linear-gradient(#0000,#000)}.lgd-t{top:calc(66% + 14px);bottom:auto;font-size:clamp(17px,4.9vw,26px)}.lgd h2{font-size:clamp(38px,11.5vw,76px);top:14%}.lgd h2 br{display:inline}.lgd nav{left:12px;justify-content:space-between}}
@media(max-height:480px){.lgd-t{font-size:17px;line-height:1.32;bottom:26px}}
@media(prefers-reduced-motion:reduce){.lgd *{transition:none!important}}`;
  let url = null, sound = null, pics = null, now = null;
  // звук целиком в память: перемотка не зависит от того, умеет ли сервер отдавать файл частями
  const audioUrl = () => sound = sound || fetch(DIR + 'legend.mp3').then(r => r.ok ? r.blob() : Promise.reject(Error(r.status))).then(b => url = URL.createObjectURL(new Blob([b], { type: 'audio/mpeg' }))).catch(e => { sound = null; throw e; });
  const names = S.flatMap(s => s.veil ? [s.img, s.img + 'd'] : [s.img]);
  const warm = () => { audioUrl().catch(() => {}); pics = pics || names.map(n => { const i = new Image(); i.src = `${DIR}${n}.jpg`; return i; }); };
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };

  function play({ muted = false, end } = {}) {
    if (now) return; warm();
    if (!document.getElementById('lgd-css')) { const c = el('style'); c.id = 'lgd-css'; c.textContent = CSS; document.head.append(c); }
    const d = el('dialog', 'lgd wait'), view = el('div', 'lgd-v'), msg = el('p', 'lgd-m', 'Загружаю легенду…'), cap = el('p', 'lgd-t'), credit = el('p', 'lgd-c', 'Голос: ElevenLabs'), bar = el('div', 'lgd-p'), nav = el('nav'), pause = el('button', '', 'Пауза'), skip = el('button', '', 'Пропустить'), h = el('h2');
    d.setAttribute('aria-label', 'Легенда о волчице'); cap.setAttribute('aria-live', 'polite'); pause.type = skip.type = 'button'; h.append('Легенда ', el('br'), 'о волчице');
    const layers = S.map(s => { const b = el('div', 'lgd-s'); b.style.setProperty('--x', s.x + '%'); for (const n of s.veil ? [s.img, s.img + 'd'] : [s.img]) { const i = el('img'); i.src = `${DIR}${n}.jpg`; i.alt = n === s.img ? s.alt : ''; i.draggable = false; b.append(i); } bar.append(el('i')); view.append(b); return b; });
    layers.at(-1).append(h); nav.append(pause, skip); d.append(view, cap, credit, bar, msg, nav); document.body.append(d); d.showModal(); skip.focus({ preventScroll: true });
    const A = new Audio(); let silent = false, clock = 0, held = false, ready = false, over = false, last = performance.now(), vol = 1, target = null, shot = -1, raf = 0;
    A.muted = muted; A.src = SILENCE; A.play().catch(() => {}); // первый пуск внутри нажатия: дальше звук разрешён и на iPhone
    const time = () => silent || !ready ? clock : A.currentTime;
    const label = () => { d.classList.toggle('held', held && ready); if (held && ready) msg.textContent = 'Пауза'; pause.textContent = held ? 'Продолжить' : 'Пауза'; };
    const run = () => { if (over || silent || held || document.hidden) return; const p = A.play(); p && p.then(() => d.classList.remove('tap')).catch(e => { if (over || e.name === 'AbortError') return; if (e.name === 'NotAllowedError') { msg.textContent = 'Нажмите, чтобы слушать'; d.classList.add('tap'); } else mute(); }); };
    const mute = () => { if (silent) return; clock = ready ? A.currentTime || 0 : 0; silent = true; }; // звука нет: картины идут по часам
    const finish = watched => { if (over) return; over = true; now = null; cancelAnimationFrame(raf); document.removeEventListener('visibilitychange', hide); A.pause(); A.removeAttribute('src'); d.close(); d.remove(); if (end) end(watched); };
    const jump = t => { if (!ready) return; if (held) { held = false; label(); run(); } if (silent) clock = t; else target = t; };
    const at = t => { let k = 0; while (k < S.length - 1 && t >= S[k + 1].t) k++; return k; };
    const next = () => { const k = at(target ?? time()); if (k >= S.length - 1) finish(true); else jump(S[k + 1].t + .01); };
    const prev = () => { const t = target ?? time(), k = at(t); jump(t - S[k].t > 4 || !k ? S[k].t : S[k - 1].t); };
    const hold = () => { if (!ready) return; held = !held; label(); if (held) A.pause(); else run(); };
    const hide = () => { if (silent || !ready) return; if (document.hidden) A.pause(); else run(); };
    // весь кадр — функция времени, поэтому перемотка и пауза ничего не ломают
    const draw = t => {
      const k = at(t), q = calm.matches ? 1 : S[k].fade ? ss((t - S[k].t) / S[k].fade) : 1;
      layers.forEach((b, i) => { b.style.opacity = i === k ? q : i === k - 1 && q < 1 ? 1 : 0; });
      const v = S.findIndex(s => s.veil), [a, z] = S[v].veil; layers[v].lastChild.style.opacity = calm.matches ? +(t < z) : 1 - ss((t - a) / (z - a)) ** 1.9;
      const L = S.at(-1).t; h.style.opacity = credit.style.opacity = ss((t - L - .35) / 2.2); view.style.opacity = 1 - ss((t - END + 2) / 1.9);
      if (k !== shot) { shot = k; cap.replaceChildren(...S[k].say.flatMap(([, x]) => [el('span', '', x), ' '])); }
      [...cap.children].forEach((s, i) => s.classList.toggle('on', t >= S[k].say[i][0] - .12));
      [...bar.children].forEach((b, i) => b.style.setProperty('--w', Math.max(0, Math.min(1, (t - S[i].t) / ((S[i + 1]?.t ?? END) - S[i].t))) * 100 + '%'));
    };
    const tick = n => {
      if (over) return; raf = requestAnimationFrame(tick); const dt = Math.min(.25, (n - last) / 1000); last = n; if (!ready) return;
      if (silent && !held && !document.hidden) clock += dt;
      if (target !== null) { vol -= dt / .22; if (vol <= 0) { vol = 0; A.currentTime = target; target = null; } A.volume = vol; } else if (vol < 1) { vol = Math.min(1, vol + dt / .5); A.volume = vol; }
      const t = time(); draw(t); if (t >= END - .06 || (!silent && A.ended)) finish(true);
    };
    const first = pics[0].decode ? pics[0].decode().catch(() => {}) : Promise.resolve();
    Promise.all([audioUrl().catch(() => null), first]).then(([u]) => { if (over) return; d.classList.remove('wait'); if (u) { A.src = u; A.onerror = mute; ready = true; run(); } else { ready = true; mute(); } last = performance.now(); });
    pause.onclick = e => { e.stopPropagation(); hold(); }; skip.onclick = e => { e.stopPropagation(); finish(false); };
    d.addEventListener('click', e => { e.stopPropagation(); if (d.classList.contains('tap')) return run(); if (held) return hold(); next(); });
    d.addEventListener('cancel', e => { e.preventDefault(); finish(false); });
    d.addEventListener('keydown', e => {
      e.stopPropagation(); if (e.repeat) return; const b = e.target.closest('button');
      if (e.key === 'ArrowRight' || ((e.key === ' ' || e.key === 'Enter') && !b)) { e.preventDefault(); d.classList.contains('tap') ? run() : next(); } else if (e.key === 'ArrowLeft') prev(); else if (e.key.toLowerCase() === 'p' || e.key.toLowerCase() === 'з') hold();
    });
    document.addEventListener('visibilitychange', hide); raf = requestAnimationFrame(tick);
    now = { skip: () => finish(false), time, next, prev, hold, audio: A };
  }
  return { play, warm, get on() { return !!now; }, skip() { now?.skip(); }, get state() { return now; } };
})();
