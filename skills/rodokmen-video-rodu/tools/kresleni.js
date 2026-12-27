// Kreslení na plátno 1920×1080. Před ním načti casy.js: const UVOD = 2.5, PAUZY = [[čas v nahrávce, délka], …], KONEC_HLASU = …;
// Ve scéně: Promise.all([...nactiObrazky({ jmeno: 'obr/jmeno.jpg' }), document.fonts.load('400 30px Lato')]).then(() => {
//   window.seek = kresli; kresli(0); window.DELKA = …; });
const W = 1920, H = 1080;
const ctx = document.getElementById('c').getContext('2d');
const F = 'Lato,sans-serif';
const INK = '#1f2d3a', TLUM = '#5f7080', CERV = '#c8452d', MODRA = '#2f6f9f', OKR = '#d99a2b', ZEL = '#5d8a4a', PAP = '#ffffff';

// Po opravě části nahrávky: casy.js může mít KOTVY = [[čas v původní nahrávce, čas v opravené], …], scéna pak zůstane beze změny.
const kotva = n => { if (typeof KOTVY === 'undefined') return n; const i = Math.max(1, KOTVY.findIndex(k => n <= k[0])), [a, b] = KOTVY[i - 1], [c, d] = KOTVY[i]; return n > KOTVY.at(-1)[0] ? n - KOTVY.at(-1)[0] + KOTVY.at(-1)[1] : b + (n - a) * (d - b) / (c - a); };
const V = n0 => { const n = kotva(n0); return UVOD + n + PAUZY.reduce((s, [t, d]) => s + (t <= n + 1e-3 ? d : 0), 0); };
const mez = (x, a, b) => Math.min(b, Math.max(a, x));
const hl = x => { x = mez(x, 0, 1); return x * x * (3 - 2 * x); };
const usek = (t, a, b) => hl((t - a) / (b - a));
const okno = (t, a, b, n = 0.5, k = 0.45) => Math.min(usek(t, a, a + n), 1 - usek(t, b - k, b));
const mix = (a, b, k) => a + (b - a) * k;
const cislo = n => Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, ' ');
function klice(t, body) {
  if (t <= body[0][0]) return body[0].slice(1);
  for (let i = 1; i < body.length; i++) if (t <= body[i][0]) { const k = hl((t - body[i - 1][0]) / (body[i][0] - body[i - 1][0])); return body[i].slice(1).map((v, j) => mix(body[i - 1][j + 1], v, k)); }
  return body[body.length - 1].slice(1);
}

const OBR = {};
const nactiObrazky = seznam => Object.entries(seznam).map(([n, cesta]) => new Promise((ok, ne) => {
  const i = new Image(); i.onload = () => { OBR[n] = i; ok(); }; i.onerror = () => ne(new Error('obrázek ' + cesta)); i.src = cesta;
}));

// ---------- kreslení ----------
function text(s, x, y, vel, o = {}) {
  ctx.save(); ctx.globalAlpha *= o.a ?? 1; ctx.font = `${o.v ?? 400} ${vel}px ${F}`; ctx.textAlign = o.zar || 'left';
  if (o.obrys) { ctx.lineJoin = 'round'; ctx.lineWidth = o.obrys; ctx.strokeStyle = 'rgba(246,248,247,.92)'; ctx.strokeText(s, x, y); }
  ctx.fillStyle = o.barva || INK; ctx.fillText(s, x, y); ctx.restore();
}
const sirka = (s, vel, v = 400) => { ctx.font = `${v} ${vel}px ${F}`; return ctx.measureText(s).width; };
function cara(b, barva, tl, a = 1) {
  if (b.length < 2) return; ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = barva; ctx.lineWidth = tl; ctx.lineJoin = ctx.lineCap = 'round';
  ctx.beginPath(); b.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.stroke(); ctx.restore();
}
function kus(b, k) {
  const d = [0]; for (let i = 1; i < b.length; i++) d.push(d[i - 1] + Math.hypot(b[i][0] - b[i - 1][0], b[i][1] - b[i - 1][1]));
  const cil = d[d.length - 1] * k, c = [b[0]]; let i = 1;
  for (; i < b.length && d[i] <= cil; i++) c.push(b[i]);
  if (i < b.length) { const q = (cil - d[i - 1]) / (d[i] - d[i - 1] || 1); c.push([mix(b[i - 1][0], b[i][0], q), mix(b[i - 1][1], b[i][1], q)]); }
  return c;
}
const kolej = b => { cara(b, '#34424e', 7); ctx.save(); ctx.setLineDash([9, 11]); ctx.lineCap = 'butt'; cara(b, '#f5f7f6', 3.5); ctx.restore(); };
function bod(x, y, r, barva) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x, y, r + 3, 0, 7); ctx.fill(); ctx.fillStyle = barva; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill(); }
function deska(x, y, w, h, r = 14) { ctx.save(); ctx.shadowColor = 'rgba(25,40,55,.28)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 6; ctx.fillStyle = PAP; ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill(); ctx.restore(); }
// výřez obrázku zlomky [x, y, šířka]; výška podle rámečku
function obrazek(n, x, y, w, h, [ox, oy, os] = [0, 0, 1]) {
  const i = OBR[n], sw = i.width * os, sh = sw * h / w;
  ctx.save(); ctx.beginPath(); ctx.roundRect(x, y, w, h, 6); ctx.clip();
  ctx.drawImage(i, i.width * ox, mez(i.height * oy, 0, Math.max(0, i.height - sh)), sw, sh, x, y, w, h); ctx.restore();
}
const PX = 890, PY = 128, PW = 970;   // panel vpravo
function panel(t, od, do_, nadpis, h, fn, zdroj) {
  const a = okno(t, od, do_); if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a; ctx.translate(1066 + (1 - usek(t, od, od + 0.6)) * 60, 24); ctx.scale(0.86, 0.86); ctx.translate(-PX, -PY); deska(PX, PY, PW, h);
  text(nadpis, PX + 34, PY + 58, 37, { v: 800 }); fn(PX + 34, PY + 84, PW - 68, h - 84);
  if (zdroj) text(zdroj, PX + 34, PY + h - 18, 22, { barva: TLUM });
  ctx.restore();
}
function sloupce(t, x, y, w, h, data, max, barva) {
  const k = w / data.length, sw = Math.min(150, k * 0.6);
  cara([[x, y + h], [x + w, y + h]], '#9aa8b3', 2);
  data.forEach(([rok, n, od, b], i) => {
    const q = usek(t, od, od + 1), v = (h - 48) * n / max * q, X = x + k * i + k / 2;
    ctx.fillStyle = b || barva; ctx.beginPath(); ctx.roundRect(X - sw / 2, y + h - v, sw, v, [6, 6, 0, 0]); ctx.fill();
    if (q > 0) text(cislo(n * q), X, y + h - v - 14, 33, { zar: 'center', v: 800, a: Math.min(1, q * 3) });
    text(rok, X, y + h + 38, 28, { zar: 'center', barva: TLUM });
  });
}
function osaPraci(t, od, x, y, w, r0, r1, radky) {
  const X = r => x + 330 + (w - 370) * (r - r0) / (r1 - r0);
  radky.forEach(([jm, roky, barva], i) => {
    const a = usek(t, od + i * 0.5, od + i * 0.5 + 0.4), Y = y + 34 + i * 66; ctx.save(); ctx.globalAlpha *= a;
    text(jm, x, Y + 10, 29, { v: 700 }); cara([[X(r0), Y], [X(r1), Y]], '#dfe5e8', 3);
    roky.forEach(r => { bod(X(r), Y, 10, barva); text(r, X(r), Y - 19, 21, { zar: 'center', barva: TLUM }); }); ctx.restore();
  });
}
