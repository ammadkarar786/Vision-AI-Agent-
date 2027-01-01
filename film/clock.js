// Shared deterministic timeline clock (classic script, works straight from file://)
const FILM = {
  fps: 30,
  width: 1920,
  height: 1080,
  shots: [
    { id: 's01', label: 'Scanning Lane',      start: 0.0,  end: 4.5,  out: { type: 'dissolve', dur: 0.4 } },
    { id: 's02', label: 'Front-Door Gates',   start: 4.5,  end: 9.0,  out: { type: 'wipe',     dur: 0.4 } },
    { id: 's03', label: '4-CNN Ensemble',     start: 9.0,  end: 13.5, out: { type: 'dissolve', dur: 0.4 } },
    { id: 's04', label: 'Calib & Grad-CAM',   start: 13.5, end: 18.0, out: { type: 'wipe',     dur: 0.4 } },
    { id: 's05', label: 'Vet Diversion Gate', start: 18.0, end: 22.5, out: { type: 'dissolve', dur: 0.4 } },
    { id: 's06', label: 'Governance Hub',     start: 22.5, end: 26.5, out: { type: 'dissolve', dur: 0.5 } },
    { id: 's07', label: 'Full Flow & Title',  start: 26.5, end: 30.0, out: null },
  ],
};

const DURATION = FILM.shots[FILM.shots.length - 1].end;
const SHOTS = {};

function register(id, mod) {
  SHOTS[id] = mod;
}

function drawShot(s, t, el) {
  const secs = Math.max(0, t - s.start);
  const p = Math.min(1, secs / (s.end - s.start));
  const mod = SHOTS[s.id];
  if (mod && typeof mod.draw === 'function') {
    mod.draw(p, el, secs);
  }
}

function seek(t) {
  t = Math.min(Math.max(t, 0), DURATION - 1e-6);
  const shots = FILM.shots;

  for (let idx = 0; idx < shots.length; idx++) {
    const el = document.getElementById(shots[idx].id);
    if (!el) continue;
    el.style.visibility = 'hidden';
    el.style.opacity = '1';
    el.style.clipPath = 'none';
    el.style.zIndex = '0';
  }

  let i = shots.findIndex(function (s) { return t >= s.start && t < s.end; });
  if (i < 0) i = shots.length - 1;

  const cur = shots[i];
  const next = shots[i + 1];
  const curEl = document.getElementById(cur.id);
  curEl.style.visibility = 'visible';
  curEl.style.zIndex = '1';
  drawShot(cur, t, curEl);

  const tr = cur.out;
  if (next && tr && tr.type !== 'cut' && t >= cur.end - tr.dur) {
    const k = easeInOutCubic(clamp((t - (cur.end - tr.dur)) / tr.dur));
    const nextEl = document.getElementById(next.id);
    nextEl.style.visibility = 'visible';
    nextEl.style.zIndex = '2';
    drawShot(next, t, nextEl);
    if (tr.type === 'wipe') {
      nextEl.style.clipPath = 'inset(0 ' + ((1 - k) * 100).toFixed(3) + '% 0 0)';
    } else if (tr.type === 'dissolve') {
      nextEl.style.opacity = k.toFixed(4);
    }
  }

  document.documentElement.dataset.t = t.toFixed(4);
  if (typeof window.onSeek === 'function') {
    window.onSeek(t, cur.id);
  }
}

window.FILM = FILM;
window.DURATION = DURATION;
window.SHOTS = SHOTS;
window.register = register;
window.seek = seek;
