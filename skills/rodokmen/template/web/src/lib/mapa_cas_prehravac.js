// Přehrávač animace mapy v čase. Kreslí do vlastní vrstvy téže mapy (Leaflet), běžná mapa je po tu dobu jen schovaná.
import L from 'leaflet';
import { pobyty, zabery, latZY } from './mapa_cas.js';

const RYCHLOST = { pomalu: 2.5, normalne: 5, rychle: 12 };   // roků za sekundu
const NABEH = 2;       // za kolik let místo při stěhování, narození a úmrtí plynule vyroste nebo zmizí
const JISTE = 0.9, ODHAD = 0.4;   // krytí tečky podle toho, jestli jsou lidé v tom roce doložení

const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const predku = (n) => `${n} ${n === 1 ? 'předek' : n > 1 && n < 5 ? 'předci' : 'předků'}`;

/** el = prvek mapy s vlastností _mapa (viz FamilyMap.astro), panel = ovládání, data = dataAnimace(), rody = { k: { name, color } }. */
export function pripravMapuVCase(el, panel, data, rody) {
  const map = el._mapa;
  const $ = (t) => panel.querySelector(`[data-c="${t}"]`);
  const klid = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const P = pobyty(data).sort((a, b) => a.od - b.od);
  const popisek = L.DomUtil.create('div', 'mc-rok', el), sipky = L.DomUtil.create('div', 'mc-sipky', el);
  const legenda = [...(el.parentElement?.querySelectorAll('.fmap-legend input[data-line]') ?? [])];
  const vidRod = (k) => legenda.find((c) => c.dataset.line === String(k))?.checked ?? true;

  // Předek společný víc rodům se kreslí u prvního, který je zapnutý.
  const rodOsoby = (p) => p.rody.find(vidRod);

  map.createPane('cas').style.zIndex = 420;
  const platno = L.svg({ pane: 'cas', padding: 0.5 }), vrstva = L.layerGroup();
  // Při plynulém přejezdu posouvá Leaflet vrstvu jen jako obrázek, tečky ale animace mezitím mění a počítají se už podle
  // nového výřezu – posunuly by se dvakrát. Proto se v každém kroku přejezdu vrstva přepočítá celá.
  let pocatek = null;
  map.on('move', () => {
    const p = map.getPixelOrigin();
    if (platno._map && pocatek && !p.equals(pocatek)) platno._reset();
    pocatek = p.clone();
  });
  // Jedna tečka = místo a rod. Víc rodů v jednom místě stojí v kroužku kolem středu, stejně jako na běžné mapě.
  const rodyMista = data.mista.map(() => new Set());
  for (const p of P) for (const r of p.rody) rodyMista[p.misto].add(r);
  const tecky = new Map();
  const tecka = (misto, rod) => {
    const klic = `${misto}|${rod}`;
    if (!tecky.has(klic)) {
      const [nazev, lat, lon] = data.mista[misto], r = [...rodyMista[misto]].sort((a, b) => a - b);
      const uhel = (2 * Math.PI * r.indexOf(rod)) / r.length, d = r.length > 1 ? 0.006 : 0;
      const m = L.circleMarker([lat + d * Math.cos(uhel), lon + (d * Math.sin(uhel)) / Math.cos((lat * Math.PI) / 180)],
        { pane: 'cas', renderer: platno, radius: 1, color: '#3b2e22', weight: 1, fillColor: (rody[rod] ?? rody[0]).color });
      const t = { m, misto, rod, nazev, lat, lon, vaha: 0, lide: [], kolem: [], naMape: false };
      const lide = () => (t.lide.length ? t.lide : t.kolem);   // tečka, která právě vyrůstá nebo mizí, patří tomu, kdo přichází nebo odchází
      const hlava = () => `<strong>${esc(nazev)}</strong> <span class="y">${Math.floor(rok)}</span><br><span class="pl" style="--c:${esc((rody[rod] ?? rody[0]).color)}">${esc((rody[rod] ?? rody[0]).name)}</span>`;
      m.bindTooltip(() => `${esc(nazev)} · ${esc((rody[rod] ?? rody[0]).name)} (${lide().length})`);
      m.bindPopup(() => `${hlava()}<br>${lide().map((i) => { const o = data.osoby[i]; return `<a href="/osoba/${esc(o[0])}/">${esc(o[1])}</a> <span class="y">${esc(o[2])}</span>`; }).join('<br>')}`, { maxHeight: 260 });
      m.on('click', () => hraj(false));
      tecky.set(klic, t);
    }
    return tecky.get(klic);
  };

  let od = data.od, konec = data.do;   // časová osa zapnutých rodů, viz pripravOsu
  let rok = od, zapnuto = false, bezi = false, snimek = 0, minule = 0, scena = -1, sceny = [], sleduj = true, nase = false, drzi = false, domov = null;

  let prazdnyVyber = false;
  const sirky = new Map();   // šířky štítků podle textu, ať se neměří v každém kroku

  const kresli = () => {
    for (const t of tecky.values()) { t.vaha = 0; t.jiste = 0; t.lide = []; t.kolem = []; }
    let zivych = 0;
    for (const p of P) {
      if (p.od - NABEH / 2 > rok) break;
      if (p.do + NABEH / 2 < rok ) continue;
      const rod = rodOsoby(p);
      if (rod === undefined) continue;
      const w = Math.min(1, (rok - p.od) / NABEH + 0.5, (p.do - rok) / NABEH + 0.5);
      if (w <= 0) continue;
      const t = tecka(p.misto, rod), o = data.osoby[p.osoba];
      t.vaha += w; t.kolem.push(p.osoba);
      if (o[7] && rok >= o[6] - 1 && rok <= o[7] + 1) t.jiste += w;
      if (p.od <= rok && p.do >= rok) { t.lide.push(p.osoba); zivych++; }
    }
    for (const t of tecky.values()) {
      const videt = t.vaha > 0.02;
      if (videt) {
        t.m.setStyle({ fillOpacity: ODHAD + (JISTE - ODHAD) * (t.jiste / t.vaha) });
        t.m.setRadius((3 + 3.6 * Math.sqrt(t.vaha)) * Math.min(1, t.vaha * 1.5));
      }
      if (videt !== t.naMape) { t.naMape = videt; if (videt) vrstva.addLayer(t.m); else vrstva.removeLayer(t.m); }
    }
    popisek.innerHTML = `<b>${Math.floor(rok)}</b><span>${prazdnyVyber ? legenda.some((c) => c.checked) ? 'u zapnutých rodů není koho ukázat' : 'zapněte aspoň jeden rod' : zivych ? predku(zivych) : ''}</span>`;
    $('posuv').value = String(Math.floor(rok));
    $('posuv').setAttribute('aria-valuetext', `rok ${Math.floor(rok)}, ${predku(zivych)}`);
    kresliSipky();
  };

  // Lidé mimo záběr: šipka u okraje s nejbližším názvem. Místa stejným směrem se sloučí.
  const kresliSipky = () => {
    const { x: w, y: h } = map.getSize(), smery = new Map();
    for (const t of tecky.values()) {
      if (!t.lide.length) continue;
      const b = map.latLngToContainerPoint([t.lat, t.lon]);
      if (b.x >= 0 && b.y >= 0 && b.x <= w && b.y <= h) continue;
      const dx = b.x - w / 2, dy = b.y - h / 2, uhel = Math.atan2(dy, dx), dil = (Math.round(uhel / (Math.PI / 4)) + 8) % 8;   // západ vychází jako 4 i −4
      const s = smery.get(dil) ?? { n: 0, mista: new Map(), dx, dy, uhel };
      s.n += t.lide.length;
      s.mista.set(t.nazev, (s.mista.get(t.nazev) ?? 0) + t.lide.length);
      smery.set(dil, s);
    }
    sipky.replaceChildren(...[...smery.values()].map((s) => {
      const k = Math.min((w / 2 - 80) / Math.abs(s.dx || 1), (h / 2 - 26) / Math.abs(s.dy || 1));
      const d = document.createElement('div'), sip = document.createElement('i');
      d.style.left = `${w / 2 + s.dx * k}px`; d.style.top = `${h / 2 + s.dy * k}px`;
      sip.textContent = '➤'; sip.style.transform = `rotate(${s.uhel}rad)`;
      const nej = [...s.mista].sort((a, b) => b[1] - a[1])[0][0];
      d.append(sip, ` ${nej}${s.mista.size > 1 ? ` a další (${s.mista.size - 1})` : ''}, ${predku(s.n)}`);
      return d;
    }));
    // Štítek se vejde celý do mapy a neleží na jiném, na roku ani na tlačítkách přiblížení.
    const hotove = [popisek, el.querySelector('.leaflet-control-zoom')].filter(Boolean)
      .map((e) => { const a = e.getBoundingClientRect(), b = el.getBoundingClientRect(); return { x: (a.left + a.right) / 2 - b.left, y: (a.top + a.bottom) / 2 - b.top, pul: a.width / 2, vys: a.height / 2 }; });
    for (const d of sipky.children) {
      if (!sirky.has(d.textContent)) sirky.set(d.textContent, d.offsetWidth);
      const pul = Math.min(sirky.get(d.textContent), w - 12) / 2, x = Math.min(w - 6 - pul, Math.max(6 + pul, parseFloat(d.style.left)));
      let y = parseFloat(d.style.top);
      const krok = y > h / 2 ? -28 : 28, kryje = () => hotove.some((s) => Math.abs(s.y - y) < s.vys + 14 && Math.abs(s.x - x) < s.pul + pul + 4);
      for (let i = 0; i < 8 && kryje(); i++) y += krok;
      d.style.left = `${x}px`; d.style.top = `${y}px`;
      hotove.push({ x, y, pul, vys: 13 });
    }
  };

  const okraj = () => { const { x, y } = map.getSize(); return [Math.min(40, x * 0.1), Math.min(40, y * 0.1)]; };
  const zaber = (hned, trvani = 14 / RYCHLOST[$('rychlost').value]) => {
    let i = sceny.findIndex((s) => s.rok > rok);
    i = Math.max(0, (i < 0 ? sceny.length : i) - 1);   // před prvním předkem platí už první záběr
    const { x, y } = map.getSize();
    if (!x || !y || !sleduj || drzi || !sceny.length || (i === scena && !(hned && nase))) return;   // skok v čase utne i rozjetý přejezd
    scena = i;
    const [x0, y0, x1, y1] = sceny[i].box, hranice = L.latLngBounds([latZY(y0), x0], [latZY(y1), x1]);
    const volby = { padding: okraj(), maxZoom: 10 };
    nase = true;
    if (hned || klid) map.fitBounds(hranice, { ...volby, animate: false });
    else map.flyToBounds(hranice, { ...volby, duration: Math.max(1, trvani) });
    if (hned || klid) nase = false; else map.once('moveend', () => { nase = false; });
  };
  const pripravSceny = () => { const { x, y } = map.getSize(), [ox, oy] = okraj(); sceny = zabery(data, (x - 2 * ox) / (y - 2 * oy), { rod: vidRod }); scena = -1; };
  // Osa začíná rok před prvním a končí posledním rokem, kdy ještě někdo ze zapnutých rodů žil. Když je všechno vypnuté, platí celá.
  const pripravOsu = () => {
    const v = P.filter((p) => rodOsoby(p) !== undefined);
    prazdnyVyber = !v.length;
    od = v.length ? Math.max(data.od, Math.floor(v[0].od) - 1) : data.od;
    konec = v.length ? Math.max(od + 1, Math.floor(Math.max(...v.map((p) => p.do)) - 0.05)) : data.do;
    rok = Math.min(konec, Math.max(od, rok));
    $('posuv').min = String(od); $('posuv').max = String(konec);
    $('od').textContent = od; $('do').textContent = konec;
  };
  const nastavSledovani = (ano) => { sleduj = ano; $('sleduj').checked = ano; scena = -1; if (ano && zapnuto) zaber(false, 1); };

  const krok = (cas) => {
    if (!bezi) return;
    const dt = Math.min(0.1, (cas - minule) / 1000);
    minule = cas;
    rok = Math.min(konec, rok + dt * RYCHLOST[$('rychlost').value]);
    zaber(false);
    kresli();
    if (rok >= konec) return hraj(false);
    snimek = requestAnimationFrame(krok);
  };
  const napisTlacitka = () => { $('hraj').textContent = bezi ? 'Pozastavit' : rok >= konec ? 'Přehrát znovu' : 'Pokračovat'; };
  const hraj = (ano) => {
    if (prazdnyVyber) ano = false;
    bezi = ano;
    cancelAnimationFrame(snimek);
    napisTlacitka();
    if (!ano) return;
    map.closePopup();
    if (rok >= konec) { rok = od; scena = -1; }
    scena = -1;   // popisek místa mohl mapu posunout
    minule = performance.now();
    snimek = requestAnimationFrame(krok);
  };

  const otevri = () => {
    if (zapnuto) return;
    zapnuto = true;
    domov = { stred: map.getCenter(), zoom: map.getZoom(), krok: map.options.zoomSnap };
    map.options.zoomSnap = 0;   // záběry jsou plynulé, ne po celých stupních přiblížení
    map.closePopup();
    el.classList.add('v-case');
    $('panel').hidden = false; $('start').hidden = true;
    map.invalidateSize({ animate: false });
    vrstva.addTo(map);
    panel.scrollIntoView({ block: 'start', behavior: klid ? 'auto' : 'smooth' });
    pripravOsu(); rok = od;
    pripravSceny(); nastavSledovani(true); zaber(true); kresli(); hraj(true);
    $('hraj').focus({ preventScroll: true });
  };
  const zavri = () => {
    hraj(false);
    zapnuto = false;
    map.stop(); map.closePopup();
    vrstva.remove(); sipky.replaceChildren();
    el.classList.remove('v-case');
    $('panel').hidden = true; $('start').hidden = false;
    map.options.zoomSnap = domov.krok;
    map.invalidateSize({ animate: false });
    const zpet = () => { if (!zapnuto) map.setView(domov.stred, domov.zoom, { animate: false }); };
    if (map._animatingZoom) map.once('zoomend', () => setTimeout(zpet)); else zpet();   // během přiblížení Leaflet setView ignoruje
    $('start').focus({ preventScroll: true });
  };

  $('start').addEventListener('click', otevri);
  $('zavri').addEventListener('click', zavri);
  $('hraj').addEventListener('click', () => hraj(!bezi));
  $('posuv').addEventListener('input', (e) => { map.closePopup(); rok = Number(e.target.value); hraj(false); zaber(true); kresli(); });
  $('sleduj').addEventListener('change', (e) => { if (!e.target.checked && nase) { map.stop(); nase = false; } nastavSledovani(e.target.checked); });
  legenda.forEach((c) => c.addEventListener('change', () => { if (zapnuto) { map.closePopup(); pripravOsu(); if (prazdnyVyber) hraj(false); else napisTlacitka(); pripravSceny(); zaber(false, 1); kresli(); } }));
  // Když si mapu posune nebo přiblíží návštěvník sám nebo posouvání vypne, výřez zůstane, dokud ho zase nezapne.
  // Kdo je mimo výřez, na toho ukazují šipky u okraje.
  // Stisk na mapě zastaví rozjetý přejezd, po puštění se dokončí.
  let utnuto = false;
  el.addEventListener('pointerdown', (e) => { if (!zapnuto) return; drzi = true; utnuto = nase && !e.target.closest?.('.leaflet-control'); if (nase) { nase = false; scena = -1; } }, true);
  for (const u of ['pointerup', 'pointercancel']) window.addEventListener(u, () => { if (!drzi) return; drzi = false; if (zapnuto && utnuto) setTimeout(() => zaber(false, 1)); });
  el.addEventListener('wheel', (e) => { if (zapnuto && (e.ctrlKey || e.metaKey)) { nase = false; nastavSledovani(false); } }, { capture: true, passive: true });
  // Tlačítka + a −, dvojklik a klávesy ovládají mapu i během přejezdu: ten skončí a výřez je dál na návštěvníkovi.
  const rucne = () => { if (!zapnuto) return; if (nase) { map.stop(); nase = false; } nastavSledovani(false); };
  el.addEventListener('click', (e) => { if (e.target.closest?.('.leaflet-control-zoom')) rucne(); }, true);
  el.addEventListener('dblclick', (e) => { if (!e.target.closest?.('.leaflet-control')) rucne(); }, true);
  el.addEventListener('keydown', (e) => { if (!e.ctrlKey && !e.metaKey && !e.altKey && /^(Arrow(Left|Right|Up|Down)|[+=-])$/.test(e.key)) rucne(); }, true);
  map.on('dragstart', () => { if (zapnuto) nastavSledovani(false); });
  map.on('zoomstart', () => { if (zapnuto && !nase) nastavSledovani(false); });
  map.on('move', () => { if (zapnuto) kresliSipky(); });
  let cekani = 0;
  map.on('resize', () => {
    clearTimeout(cekani);
    cekani = setTimeout(() => { const { x, y } = map.getSize(); if (zapnuto && x && y) { pripravSceny(); zaber(true); kresli(); } }, 150);
  });
  $('start').hidden = false;
}
