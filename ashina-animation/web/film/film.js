// «Ашина: рождение легенды»: семь глав мультфильма и живые кадры для картин, поверх любой страницы или игры.
// Подключение: <script src="film/film.data.js"></script><script src="film/film.js"></script>
//   Film.play(n, { muted, end(watched) })  — показать главу 1…7; вызывать из обработчика нажатия, иначе браузер не даст звук
//   Film.warm(n)                           — заранее подгрузить главу
//   Film.on, Film.skip()                   — идёт ли показ; прервать
//   Film.loop(box, name)                   — оживить картину: немая петля из FILM.loops внутри box; Film.loop(box) убирает её
// Вид: --lgd-font и --lgd-accent на :root. Касание, пробел и P ставят паузу, ← и → перематывают на 5 секунд, Esc пропускает.
'use strict';
const Film = (() => {
  const DIR = 'film/', C = FILM.chapters, calm = matchMedia('(prefers-reduced-motion: reduce)'), SILENCE = 'data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQIAAAAAAA==';
  const CSS = `
.flm{position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;border-radius:0;background:#000;color:#f4ecdc;overflow:hidden;cursor:pointer;user-select:none;-webkit-user-select:none;-webkit-tap-highlight-color:transparent}
.flm::backdrop{background:#000}
.flm *{box-sizing:border-box}
.flm video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#000;display:block}
.flm-s{position:absolute;inset:auto 0 0;height:34%;background:linear-gradient(#0000,#000b 85%);pointer-events:none}
.flm h2{position:absolute;left:20px;top:max(18px,env(safe-area-inset-top));max-width:calc(100% - 270px);margin:0;font:400 clamp(20px,2.2vw,32px)/1.15 var(--lgd-font,Forum,Georgia,serif);color:#ecd6a8;text-shadow:0 1px 3px #000,0 0 16px #000}
.flm h2 small{display:block;font-size:15px;line-height:1.3;color:#cfc4ae}
.flm-t{position:absolute;left:50%;bottom:max(38px,env(safe-area-inset-bottom));transform:translateX(-50%);width:min(900px,calc(100% - 40px));margin:0;text-align:center;font-size:clamp(19px,2.1vw,28px);line-height:1.42;text-wrap:balance;text-shadow:0 1px 3px #000,0 0 18px #000;opacity:0;transition:opacity .35s}.flm-t.on{opacity:1}
.flm nav{position:absolute;top:max(12px,env(safe-area-inset-top));right:12px;display:flex;gap:8px}
.flm button{font:inherit;font-size:16px;color:#f4ecdc;background:#000000a6;border:0;border-radius:4px;min-height:44px;padding:8px 16px;margin:0;box-shadow:none;cursor:pointer}
.flm button:hover{background:#2b2620}.flm button:focus-visible{outline:3px solid var(--lgd-accent,#d8b36a);outline-offset:2px}
.flm-p{position:absolute;left:12px;right:12px;bottom:12px;height:3px;background:linear-gradient(90deg,var(--lgd-accent,#d8b36a) var(--w,0%),#ffffff38 0);pointer-events:none}
.flm-m{position:absolute;left:0;right:0;top:46%;margin:0;padding:0 20px;text-align:center;font-size:20px;text-shadow:0 1px 8px #000;display:none}
.flm.wait .flm-m,.flm.tap .flm-m,.flm.held .flm-m{display:block}
.flm-loop{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;opacity:0;transition:opacity .4s}.flm-loop.on{opacity:1}
@media(max-aspect-ratio:1/1){.flm video{inset:auto 0;top:50%;height:auto;aspect-ratio:4/3;object-fit:cover;transform:translateY(-62%)}.flm-s{display:none}.flm-t{top:calc(50% + 31vw);bottom:auto;font-size:clamp(18px,4.9vw,28px)}.flm h2{top:calc(max(12px,env(safe-area-inset-top)) + 58px);max-width:none;font-size:clamp(26px,7.4vw,48px)}.flm nav{left:12px;justify-content:space-between}.flm-m{top:calc(50% - 10vw)}}
@media(max-height:480px){.flm-t{font-size:17px;line-height:1.32;bottom:24px}}
@media(prefers-reduced-motion:reduce){.flm *,.flm-loop{transition:none!important}}`;
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
  const css = () => { if (document.getElementById('flm-css')) return; const c = el('style'); c.id = 'flm-css'; c.textContent = CSS; document.head.append(c); };
  // видео целиком в память: показ не зависит от того, умеет ли сервер отдавать файл частями
  const urls = new Map(); let now = null;
  const file = n => { let p = urls.get(n); if (!p) { p = fetch(`${DIR}${n}.mp4`).then(r => r.ok ? r.blob() : Promise.reject(Error(r.status))).then(b => URL.createObjectURL(new Blob([b], { type: 'video/mp4' }))); p.catch(() => urls.delete(n)); urls.set(n, p); } return p; };
  const drop = keep => { for (const [n, p] of urls) if (typeof n === 'number' && n !== keep) { urls.delete(n); p.then(URL.revokeObjectURL, () => {}); } }; // в памяти держим одну главу
  const warm = n => { if (C[n - 1]) file(n).catch(() => {}); };

  function play(n, { muted = false, end } = {}) {
    const c = C[n - 1]; if (now || !c) return; css(); drop(n);
    const d = el('dialog', 'flm wait'), v = el('video'), cap = el('p', 'flm-t'), msg = el('p', 'flm-m', 'Загружаю главу…'), bar = el('div', 'flm-p'), nav = el('nav'), pause = el('button', '', 'Пауза'), skip = el('button', '', 'Пропустить'), h = el('h2', '', c.title);
    d.setAttribute('aria-label', `Ашина, глава ${n}: ${c.title}`); cap.setAttribute('aria-live', 'polite'); pause.type = skip.type = 'button'; h.append(el('small', '', `Глава ${n} из ${C.length}`));
    v.playsInline = true; v.muted = muted; v.disablePictureInPicture = true; v.setAttribute('playsinline', ''); v.tabIndex = -1;
    nav.append(pause, skip); d.append(v, el('div', 'flm-s'), h, cap, bar, msg, nav); document.body.append(d); d.showModal(); skip.focus({ preventScroll: true });
    let held = false, ready = false, over = false, said = -1, raf = 0;
    v.src = SILENCE; v.play().catch(() => {}); // первый пуск внутри нажатия: дальше звук разрешён и на iPhone
    const label = () => { d.classList.toggle('held', held); if (held) msg.textContent = 'Пауза'; pause.textContent = held ? 'Продолжить' : 'Пауза'; };
    const run = () => { if (over || held || !ready || document.hidden) return; const p = v.play(); p && p.then(() => d.classList.remove('tap')).catch(e => { if (over || e.name === 'AbortError') return; if (e.name === 'NotAllowedError') { msg.textContent = 'Нажмите, чтобы смотреть'; d.classList.add('tap'); } else fail(); }); };
    const finish = watched => { if (over) return; over = true; now = null; cancelAnimationFrame(raf); document.removeEventListener('visibilitychange', hide); v.pause(); v.removeAttribute('src'); v.load(); d.close(); d.remove(); if (end) end(watched); };
    const fail = () => { if (over) return; ready = false; urls.delete(n); d.classList.remove('wait', 'held'); d.classList.add('tap', 'bad'); msg.textContent = 'Глава не загрузилась. Проверьте связь и откройте её позже.'; pause.hidden = true; skip.textContent = 'Закрыть'; };
    const hold = () => { if (!ready) return; held = !held; label(); if (held) v.pause(); else run(); };
    const seek = s => { if (ready) v.currentTime = Math.max(0, Math.min(c.dur - .2, v.currentTime + s)); };
    const hide = () => { if (!ready) return; if (document.hidden) v.pause(); else run(); };
    const tick = () => {
      if (over) return; raf = requestAnimationFrame(tick); if (!ready) return; const t = v.currentTime;
      let k = -1; c.say.forEach(([a, z], i) => { if (t >= a - .1 && t < z) k = i; });
      if (k !== said) { said = k; if (k >= 0) cap.textContent = c.say[k][2]; cap.classList.toggle('on', k >= 0); }
      bar.style.setProperty('--w', Math.min(1, t / c.dur) * 100 + '%');
    };
    file(n).then(u => { if (over) return; v.src = u; v.onerror = fail; v.onended = () => finish(true); v.onplaying = () => d.classList.remove('wait'); ready = true; run(); if (document.hidden) d.classList.remove('wait'); }).catch(fail);
    pause.onclick = e => { e.stopPropagation(); hold(); }; skip.onclick = e => { e.stopPropagation(); finish(false); };
    d.addEventListener('click', e => { e.stopPropagation(); if (d.classList.contains('bad')) finish(false); else if (d.classList.contains('tap')) run(); else hold(); });
    d.addEventListener('cancel', e => { e.preventDefault(); finish(false); });
    d.addEventListener('keydown', e => {
      e.stopPropagation(); if (e.repeat && !e.key.startsWith('Arrow')) return; const b = e.target.closest('button'), k = e.key.toLowerCase();
      if (k === 'arrowright') seek(5); else if (k === 'arrowleft') seek(-5); else if (k === 'p' || k === 'з' || (k === ' ' && !b)) { e.preventDefault(); d.classList.contains('tap') ? run() : hold(); }
    });
    document.addEventListener('visibilitychange', hide); raf = requestAnimationFrame(tick);
    now = { skip: () => finish(false), hold, seek, video: v, chapter: n };
  }

  // Живая картина. Пока видео грузится, при выключенной анимации или без связи видна обычная: `film/<name>.jpg` ставит сама страница.
  function loop(box, name) {
    const old = box.querySelector('.flm-loop'); if (old && old.dataset.n === name) return;
    if (old) { old.pause(); old.removeAttribute('src'); old.load(); old.remove(); }
    if (!name || calm.matches || navigator.connection?.saveData) return; css();
    const v = el('video', 'flm-loop'); v.dataset.n = name; v.muted = v.loop = v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true'); v.tabIndex = -1; v.onplaying = () => v.classList.add('on'); box.append(v);
    file(name).then(u => { if (!v.isConnected) return; v.src = u; v.play().catch(() => {}); }).catch(() => {});
  }
  return { play, warm, loop, get on() { return !!now; }, skip() { now?.skip(); }, get state() { return now; } };
})();
