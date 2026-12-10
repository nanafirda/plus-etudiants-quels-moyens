"""Introduction animée : un amphithéâtre dessiné qui se remplit, rentrée après rentrée.

La scène est une petite page HTML (canvas) affichée par Streamlit dans un cadre.
1 personnage = 5 000 étudiants inscrits dans le panel ; en or, les places gagnées depuis 2015.
"""

import json

import streamlit.components.v1 as components

HEIGHT = 660

TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<style>
html,body{margin:0;height:100%;overflow:hidden;background:#160e20;color:#f5eafc;font-family:"Source Sans 3","Source Sans Pro",Arial,sans-serif}
#sheet{position:absolute;inset:0;background:radial-gradient(120% 95% at 50% 108%,#673895 0%,#2e1648 46%,#130a1c 100%);overflow:hidden;border-radius:14px}
canvas{position:absolute;inset:0;width:100%;height:100%}
.cap{position:absolute;left:28px;top:22px;right:28px;display:flex;justify-content:space-between;gap:16px;align-items:flex-start}
.kick{margin:0 0 6px;letter-spacing:.08em;font-size:12px;text-transform:uppercase;color:#d9c4ef}
h2{margin:0;font-size:clamp(26px,3.4vw,42px);line-height:1.05;font-weight:700;color:#fff}
button{font:inherit;font-size:14px;font-weight:600;color:#f7effc;background:#2a1c37;border:1px solid #786588;border-radius:999px;min-height:40px;padding:0 16px;cursor:pointer}
button:hover{background:#453158;border-color:#bc9cd4}
.stage{position:absolute;left:0;right:0;bottom:22px;text-align:center;pointer-events:none}
.big{font-weight:800;font-size:clamp(46px,7vw,86px);line-height:1;letter-spacing:-.02em;font-variant-numeric:tabular-nums;color:#fff;text-shadow:0 3px 0 #2a1738}
.add{font-size:clamp(15px,1.7vw,19px);margin-top:8px;min-height:1.4em}
.add b{color:#f3c96b}
.sub{font-size:13px;opacity:.85;margin-top:4px;color:#e8dcf4}
@media(max-width:600px){.cap{left:14px;right:14px;top:14px}.stage{bottom:12px}}
</style></head><body>
<div id="sheet" role="img" aria-label="Amphithéâtre qui se remplit de 2015 à 2024 selon les inscriptions du panel">
  <canvas id="amphi"></canvas>
  <div class="cap">
    <div><p class="kick">Universités publiques françaises · panel de 40 universités</p><h2 id="iTitle">Rentrée 2015.</h2></div>
    <button id="replay" type="button">↺ Rejouer</button>
  </div>
  <div class="stage"><div class="big" id="iNum">&nbsp;</div><div class="add" id="iAdd"></div><div class="sub" id="iSub">1 personnage = 5 000 étudiants inscrits</div></div>
</div>
<script>
{
const DATA = __DATA__;
const YEARS = DATA.years, COUNTS = DATA.counts, BASE = COUNTS[0];
const fmt = v => Math.round(v).toLocaleString('fr-FR').replace(/ | /g, ' ');
const sgn = v => (v > 0 ? '+' : v < 0 ? '−' : '') + fmt(Math.abs(v));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const cv = document.getElementById('amphi'), cx = cv.getContext('2d');
const iNum = document.getElementById('iNum'), iAdd = document.getElementById('iAdd'), iSub = document.getElementById('iSub'), iT = document.getElementById('iTitle');
let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const SKIN = ['#f6d2b3', '#eab38f', '#d39a6a', '#b07a4f', '#8a5a36', '#5e3b22'];
const HAIR = ['#1d1612', '#3a2418', '#6b4226', '#a8743f', '#d9b36c', '#2b2b2b', '#8c3b2a'];
const SHIRT = ['#673895', '#c8bfb5', '#a98bd0', '#e7d8c6', '#8c66be', '#f0f0f0', '#3a2a4f', '#c48ca6', '#668e86', '#d6ac62'];
const SCARF = ['#673895', '#3a5a8c', '#668e86', '#a5455b', '#2d2f3a'];
const GOLD = '#f3c96b';
const target = i => Math.round(COUNTS[i] / 5000);
let seats = [], people = [], raf = null, t0 = 0, cw = 0, ch = 0;
const UNIT = 5000, R = 9;
function layout() {
  const w = cv.clientWidth, h = cv.clientHeight, dpr = Math.min(devicePixelRatio, 2);
  cv.width = w * dpr; cv.height = h * dpr; cx.setTransform(dpr, 0, 0, dpr, 0, 0); cw = w; ch = h;
  const k = Math.max(.45, Math.min(w / 1180, h / 660)) * .82, top = h * .26, bot = h * .7; seats = [];
  const total = Math.max(...COUNTS.map((_, i) => target(i))), wts = [...Array(R)].map((_, r) => 12 + 9 * r / (R - 1)), sw = wts.reduce((a, b) => a + b, 0);
  const N = wts.map(x => Math.floor(x / sw * total)); let rest = total - N.reduce((a, b) => a + b, 0); for (let r = R - 1; rest > 0; r = (r + R - 1) % R) { N[r]++; rest--; }
  for (let r = 0; r < R; r++) {
    const t = r / (R - 1), s = 1 - .4 * t, y = bot - (bot - top) * Math.pow(t, .92);
    const hw = w * Math.min(.45, (.25 + .2 * t)) * (w < 700 ? 1.08 : 1), n = N[r], sag = h * .06 * s;
    for (let j = 0; j < n; j++) { const u = -1 + 2 * (j + .5) / n; seats.push({r, j, u, x: w / 2 + u * hw, y: y + u * u * sag, hr: Math.max(4, 14 * s * k), hw, sag, yr: y}); }
  }
  seats.forEach((s, i) => s.i = i);
}
function mkPerson(seat, isNew) { return {seat, isNew, skin: SKIN[rnd() * 6 | 0], hair: HAIR[rnd() * 7 | 0], shirt: SHIRT[rnd() * 10 | 0], style: rnd() * 8 | 0, scarf: SCARF[rnd() * 5 | 0], laptop: rnd() < .22, t: 0, out: 0}; }
function drawPerson(p, now) {
  const s = p.seat, h = s.hr; let a = Math.min(1, (now - p.t) / 380); if (a <= 0) return;
  const e = a < 1 ? 1 + 2.7 * Math.pow(a - 1, 3) + 1.7 * Math.pow(a - 1, 2) : 1; let al = 1;
  if (p.out) { const o = Math.min(1, (now - p.out) / 500); al = 1 - o; if (al <= 0) return; }
  cx.save(); cx.globalAlpha = al; cx.translate(s.x, s.y); cx.scale(e, e);
  if (p.isNew) { cx.fillStyle = 'rgba(243,201,107,.28)'; cx.beginPath(); cx.arc(0, h * .6, h * 2.3, 0, 7); cx.fill(); }
  if (p.style === 1 || p.style === 4) { cx.fillStyle = p.style === 4 ? p.scarf : p.hair; cx.beginPath(); cx.ellipse(0, h * .45, h * 1.22, h * 1.5, 0, 0, 7); cx.fill(); }
  cx.fillStyle = p.shirt; cx.beginPath(); cx.ellipse(0, h * 2.05, h * 1.6, h * 1.15, 0, Math.PI, 0); cx.lineTo(h * 1.6, h * 2.6); cx.lineTo(-h * 1.6, h * 2.6); cx.fill();
  cx.fillStyle = p.skin; cx.fillRect(-h * .3, h * .7, h * .6, h * .5); cx.beginPath(); cx.arc(0, 0, h * (p.style === 4 ? .82 : 1), 0, 7); cx.fill();
  cx.fillStyle = p.hair;
  if (p.style === 0 || p.style === 1 || p.style === 3) { cx.beginPath(); cx.arc(0, -h * .12, h * 1.04, Math.PI * 1.02, Math.PI * 1.98); cx.fill(); }
  if (p.style === 2) { for (let i = 0; i < 7; i++) { const an = Math.PI * (1.05 + i * .15); cx.beginPath(); cx.arc(Math.cos(an) * h * .85, Math.sin(an) * h * .85 - h * .05, h * .42, 0, 7); cx.fill(); } }
  if (p.style === 3) { cx.beginPath(); cx.arc(0, -h * 1.15, h * .42, 0, 7); cx.fill(); }
  if (p.style === 5) { cx.beginPath(); cx.arc(0, -h * .1, h * 1.02, Math.PI * 1.1, Math.PI * 1.9); cx.fill(); }
  if (p.style === 6) { cx.fillStyle = p.scarf; cx.beginPath(); cx.arc(0, -h * .2, h * 1.02, Math.PI, 0); cx.fill(); cx.fillRect(-h * .2, -h * .35, h * 1.6, h * .28); }
  if (p.style === 7) { cx.beginPath(); cx.ellipse(0, -h * .55, h * 1.05, h * .6, 0, Math.PI, 0); cx.fill(); }
  if (p.isNew) { cx.strokeStyle = GOLD; cx.lineWidth = Math.max(1.5, h * .22); cx.lineCap = 'round'; const sy = -h * 1.9, sr = h * .55; for (let i = 0; i < 4; i++) { const an = i * Math.PI / 4; cx.beginPath(); cx.moveTo(Math.cos(an) * sr, sy + Math.sin(an) * sr); cx.lineTo(-Math.cos(an) * sr, sy - Math.sin(an) * sr); cx.stroke(); } }
  cx.restore();
}
function paint(now) {
  cx.clearRect(0, 0, cw, ch);
  const g = cx.createRadialGradient(cw / 2, ch, 10, cw / 2, ch, cw * .7); g.addColorStop(0, 'rgba(200,170,235,.22)'); g.addColorStop(1, 'rgba(200,170,235,0)'); cx.fillStyle = g; cx.fillRect(0, 0, cw, ch);
  for (let r = R - 1; r >= 0; r--) {
    const row = seats.filter(s => s.r === r); if (!row.length) continue;
    const h = row[0].hr, hw = row[0].hw, sag = row[0].sag, y0 = row[0].yr;
    row.forEach(s => { cx.fillStyle = '#4a2370'; cx.beginPath(); cx.roundRect ? cx.roundRect(s.x - h * 1.25, s.y - h * 1.1, h * 2.5, h * 3, h * .5) : cx.rect(s.x - h * 1.25, s.y - h * 1.1, h * 2.5, h * 3); cx.fill(); });
    people.filter(p => p.seat.r === r).forEach(p => drawPerson(p, now));
    const by = h * 2.1, bt = h * 1.7; const grd = cx.createLinearGradient(0, y0 + by, 0, y0 + by + bt + sag);
    grd.addColorStop(0, '#d9a56a'); grd.addColorStop(1, '#8f5a2c'); cx.fillStyle = grd; cx.beginPath();
    for (let i = 0; i <= 40; i++) { const u = -1.06 + 2.12 * i / 40; cx.lineTo(cw / 2 + u * hw, y0 + u * u * sag + by); }
    for (let i = 40; i >= 0; i--) { const u = -1.06 + 2.12 * i / 40; cx.lineTo(cw / 2 + u * hw, y0 + u * u * sag + by + bt); }
    cx.closePath(); cx.fill();
    cx.strokeStyle = 'rgba(255,230,190,.55)'; cx.lineWidth = 1; cx.beginPath();
    for (let i = 0; i <= 40; i++) { const u = -1.06 + 2.12 * i / 40; cx.lineTo(cw / 2 + u * hw, y0 + u * u * sag + by); }
    cx.stroke();
    people.filter(p => p.seat.r === r && p.laptop && !p.out).forEach(p => { const s = p.seat; cx.fillStyle = 'rgba(225,212,245,.9)'; cx.fillRect(s.x - h * .7, s.y + by - h * .75, h * 1.4, h * .75); });
  }
}
function setYear(i, now, order, state) {
  const peak = COUNTS.indexOf(Math.max(...COUNTS));
  iT.textContent = i === peak ? 'Rentrée ' + YEARS[i] + ' : plus une place libre.' : 'Rentrée ' + YEARS[i] + '.';
  const want = target(i); let live = people.filter(p => !p.out); let k = 0;
  while (live.length < want && state.next < order.length) { const p = mkPerson(order[state.next++], true); p.t = now + k * 90; k++; people.push(p); live.push(p); }
  while (live.length > want) { const p = live.filter(q => q.isNew).pop() || live.pop(); p.out = now; live = live.filter(x => x !== p); state.next--; }
  const nw = live.filter(p => p.isNew).length;
  iNum.textContent = fmt(COUNTS[i]);
  iAdd.innerHTML = `<b>${nw > 0 ? '+' : ''}${nw}</b> personnages depuis ${YEARS[0]} · <b>${sgn(COUNTS[i] - BASE)}</b> étudiants`;
  iSub.textContent = 'En or, les places gagnées depuis ' + YEARS[0] + ' · 1 personnage = 5 000 étudiants inscrits';
}
function run() {
  cancelAnimationFrame(raf); seed = 7; layout(); people = [];
  const order = [...seats], state = {next: 0}, base = target(0), last = YEARS.length - 1;
  t0 = performance.now(); iT.textContent = 'Rentrée ' + YEARS[0] + '.'; iNum.innerHTML = '&nbsp;'; iAdd.textContent = '';
  iSub.textContent = '1 personnage = 5 000 étudiants inscrits';
  if (reduce) { for (let i = 0; i < base; i++) { const p = mkPerson(order[state.next++], false); p.t = -1e6; people.push(p); } for (let i = 1; i <= last; i++) setYear(i, -1e6, order, state); paint(performance.now()); return; }
  let shown = 0;
  const step = now => {
    const s = (now - t0) / 1000;
    if (s > .5 && s < 2.6) { const f = Math.min(1, (s - .5) / 1.9), want = Math.round(base * f); while (people.length < want) { const p = mkPerson(order[state.next++], false); p.t = now; people.push(p); } iNum.textContent = fmt(BASE * f); }
    if (s >= 2.8) { const i = Math.min(last, Math.floor((s - 2.8) / .85) + 1); if (i !== shown && i <= last) { shown = i; setYear(i, now, order, state); } }
    if (s >= 2.8 + last * .85 + .9 && shown !== -1) { shown = -1; const peak = COUNTS.indexOf(Math.max(...COUNTS)); iT.textContent = peak === last ? 'Rentrée ' + YEARS[last] + ' : plus une place libre.' : 'Rentrée ' + YEARS[last] + ' : ' + fmt(COUNTS[last] - BASE) + ' étudiants de plus qu’en ' + YEARS[0] + '.'; }
    paint(now);
    if (s < 2.8 + last * .85 + 2.5) raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
}
document.getElementById('replay').onclick = run;
let rt = null; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { const keep = people; layout(); keep.forEach(p => { p.seat = seats[p.seat.i] || p.seat; }); paint(performance.now()); }, 120); });
run();
}
</script></body></html>"""


def show_scene(counts):
    """Affiche l’amphithéâtre animé. `counts` : inscrits du panel par année (série pandas)."""
    data = {"years": [int(y) for y in counts.index], "counts": [int(v) for v in counts.values]}
    components.html(TEMPLATE.replace("__DATA__", json.dumps(data)), height=HEIGHT)
