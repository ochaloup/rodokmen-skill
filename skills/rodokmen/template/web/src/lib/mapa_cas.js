// Animace mapy v čase: kdo z předků v kterém roce žil a kde, a jaký kus mapy se má ukazovat.
// Modul nic neimportuje, aby šel vyzkoušet i mimo Astro. Data dostane ze site.json, nic do nich nezapisuje.

const LETOS = new Date().getFullYear();
const DELKA = 67, SNATEK = { M: 26, F: 22 }, RODIC = 30;   // výchozí odhady, délku života nahradí medián doložených předků

const NEJMIN = { osob: 5, obci: 2 };   // s menším počtem doložených předků nebo obcí se animace vůbec nenabídne

const median = (a) => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

const NEJISTE = /(?<!\p{L})(asi|před|po|kolem|snad)(?!\p{L})|\?/u;   // celá slova, „Klasice“ není „asi“

/** Letopočty v textu i s místem výskytu, rozmezí „1700–1705“ jako jeden. Čísla domů, osob a snímků se nepočítají. */
function letopocty(text) {
  const t = text.replace(/(?<!\p{L})(č\.\s*p\.|čp\.|č\.|pag\.|fol\.|sn\.|kn\.|sign\.|deník)\s*\d+/giu, (s) => ' '.repeat(s.length)), ven = [];
  for (const m of t.matchAll(/(?:(\d{1,2})\.\s*)?(?:(\d{1,2})(?:\.\s*|\/))?\b(\d{4})\b/g)) {
    const rok = Number(m[3]), mesic = Number(m[2]), konec = m.index + m[0].length;
    if (rok < 1400 || rok > LETOS) continue;
    const r = rok + (mesic >= 1 && mesic <= 12 ? (mesic - 0.5) / 12 : 0.5), pred = ven.at(-1);
    if (pred && r >= pred.do && /^\s*[–-]\s*$/.test(t.slice(pred.konec, m.index))) { pred.do = r; pred.konec = konec; }
    else ven.push({ od: r, do: r, i: m.index, konec });
  }
  return ven;
}

/** První letopočet v textu, s měsícem jako zlomkem roku. */
export const rokZTextu = (text) => letopocty(text)[0]?.od ?? null;

/**
 * Údaj s několika místy: ke každému místu jeho roky. „1800 v Horní Lhotě, 1820 v Nové Vsi“ → Horní Lhota 1800, Nová Ves 1820.
 * Rok těsně před místem („1820 v Nové Vsi“) patří jemu, ostatní nejbližšímu místu. Rok cizího úmrtí („† 1800“) se nepočítá.
 */
function rokyMist(text, mista) {
  const t = text.replace(/†[^,;()]*/g, (s) => ' '.repeat(s.length)), roky = letopocty(t);
  if (mista.length < 2) return mista.map(() => roky);
  const kde = mista.map((m) => { const x = vzorObce(m).exec(t); return x && { a: x.index, b: x.index + x[0].length }; });
  const ven = mista.map(() => []), zbyle = [];
  for (const r of roky) {
    let nej = kde.findIndex((x) => x && x.a > r.konec && /^\s*(?:(?:od|už|ve?|ze?|na)\s+)*$/.test(t.slice(r.konec, x.a)));
    if (nej < 0) {
      const dal = kde.map((x) => (!x ? Infinity : x.b <= r.i ? r.i - x.b : x.a - r.konec));
      nej = dal.indexOf(Math.min(...dal));
      if (dal[nej] === Infinity) { zbyle.push(r); continue; }
    }
    ven[nej].push(r);
  }
  // místo, jehož název se v textu nepoznal, dostane rok, který žádnému jinému místu těsně nepatří
  kde.forEach((x, i) => { if (!x) ven[i] = zbyle; });
  return ven;
}

const zije = (p) => /^\s*žijící/i.test(p.note ?? '') || /^žijící/i.test(p.name);
/** Osoba, o které se nesmí nic ukázat ani z ní odvodit: žijící, nebo bez úmrtí a mladší sta let (možná žije). */
const chranena = (p, z) => zije(p) || Boolean(z && !z.zemrel && z.od > LETOS - 100);
const druhFaktu = (f) => ({ '*': 'birth', '×': 'marriage', '†': 'death' })[f.trim()[0]] ?? 'home';

/** Místa osoby: z `pins`, když je data mají, jinak podle názvů jejích obcí v textu faktů (i skloňovaných). */
function mistaOsoby(p, obce) {
  // „† 1. 1. 1800 (pohřeb) Lhota čp. 1“: číslo domu znamená bydliště, ne hřbitov
  const umrti = p.pins?.some((x) => x.t === 'death');
  if (p.pins) return p.pins.filter((x) => x.t !== 'grave' || (!umrti && /čp\.\s*\d/.test(x.text))).map((x) => ({ druh: x.t === 'grave' ? 'death' : x.t, misto: x.place, lat: x.lat, lon: x.lon, text: x.text }));
  const ven = [];
  for (const f of p.facts ?? []) {
    if (/^†\s*\(pohřeb\)/.test(f)) continue;
    // místa v závorce a za vnořeným * nebo † patří k jiné události nebo osobě
    const text = f.replace(/\([^)]*\)/g, ' ').replace(/(?<=.{3})[*†].*$/, '');
    const v = (obce ?? []).map((o) => ({ o, i: text.search(o.vzor) })).filter((x) => x.i >= 0).sort((a, b) => a.i - b.i);
    for (const { o } of v) ven.push({ druh: druhFaktu(f), misto: o.name, lat: o.lat, lon: o.lon, text });
  }
  return ven;
}

/** Vzor názvu obce, který najde i jiné pády: „Pardubice“ → „Pardubi…“, „Horní Lhota“ → „Hor… Lho…“. */
function vzorObce(nazev) {
  const slova = nazev.replace(/\s*[(,].*$/, '').replace(/\s+[IVX]+$/, '').split(/\s+(?:u|nad|pod|na|v|ve)\s+/)[0].split(/\s+/);
  const kmen = (s) => /^ves$/i.test(s) ? `${s[0]}(?:es|s)` : s.slice(0, Math.max(3, s.length - 2)).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(?<!\\p{L})${slova.map((s) => `${kmen(s)}\\p{L}*`).join('\\s+')}`, 'u');
}

/** Vlastní odhad života. Použije se, když web nemá časovou osu (lib/zivoty.js), jinak platí její roky. */
function odhadZivotu(people) {
  const Z = {};
  for (const p of Object.values(people)) {
    const z = { nar: null, umr: null, snatky: [], zmin: [] };
    for (const f of p.facts ?? []) {
      const rok = rokZTextu(f), druh = druhFaktu(f), text = f.slice(0, 40);
      if (rok == null) continue;
      if (druh === 'birth') z.nar ??= { rok, jiste: !NEJISTE.test(text) };
      else if (druh === 'death') z.umr ??= { rok, jiste: !NEJISTE.test(text) };
      else if (druh === 'marriage') z.snatky.push(rok);
      else z.zmin.push(rok);
    }
    const [a, b] = (p.y ?? '').split('–').map((s) => (/\d{4}/.test(s) ? rokZTextu(s) : null));
    if (!z.nar && a && !/†|žil/.test(p.y)) z.nar = { rok: a, jiste: false };
    // „žil 1800–1820“ a „1780 – po 1820“ je jen poslední zmínka, ne úmrtí
    if (!z.umr && b) { if (/žil|–\s*po(?!\p{L})/u.test(p.y)) z.zmin.push(b); else z.umr = { rok: b, jiste: false }; }
    Z[p.slug] = z;
  }
  const veky = Object.values(Z).filter((z) => z.nar?.jiste && z.umr?.jiste).map((z) => z.umr.rok - z.nar.rok).filter((v) => v >= 15 && v <= 105);
  const delka = veky.length >= 10 ? Math.round(median(veky)) : DELKA;
  const hotovo = {};
  const spocti = (slug) => {
    if (slug in hotovo) return hotovo[slug];
    hotovo[slug] = null;   // pojistka proti kruhu v datech
    const p = people[slug], z = Z[slug];
    if (!z) return null;
    const deti = (p.children ?? []).filter((d) => people[d] && !zije(people[d])).map(spocti).filter((d) => d && (d.zemrel || d.od <= LETOS - 100)).map((d) => d.od);
    const kotvy = [...z.snatky.map((r) => r - (SNATEK[p.sex] ?? 24)), ...deti.map((r) => r - RODIC)];
    let od = z.nar?.rok ?? (kotvy.length ? Math.min(...kotvy) : z.zmin.length ? Math.min(...z.zmin) - RODIC : z.umr ? z.umr.rok - delka : null);
    if (od == null) return null;
    const posledni = Math.max(od, ...z.snatky, ...z.zmin.filter((r) => r < od + 100), ...deti);
    const konec = z.umr?.rok ?? Math.max(od + delka, posledni + 1);
    return (hotovo[slug] = { od, do: Math.max(konec, od + 1), odJiste: Boolean(z.nar?.jiste), doJiste: Boolean(z.umr?.jiste), zemrel: Boolean(z.umr), zmin: [] });
  };
  Object.keys(people).forEach(spocti);
  return hotovo;
}

/** Životy z časové osy (lib/zivoty.js) ve stejném tvaru, aby se obě stránky shodovaly. Nesmyslné roky nahradí vlastní odhad. */
function zCasoveOsy(osoby, people) {
  const Z = prevodOsy(osoby);
  let vlastni = null;
  for (const { slug, odhadNarozeni } of [...osoby].sort((a, b) => a.k - b.k)) {   // děti dřív než rodiče
    let z = Z[slug];
    if (!(z.do > z.od)) { const v = (vlastni ??= odhadZivotu(people))[slug]; if (v) z = Z[slug] = v; }
    if (!odhadNarozeni) continue;
    // odhadnutý rodič nemůže být stejně starý jako jeho dítě
    const deti = (people[slug]?.children ?? []).filter((d) => people[d] && Z[d] && !chranena(people[d], Z[d])).map((d) => Z[d].od);
    if (deti.length && z.od > Math.min(...deti) - 14) {
      z.od = Math.min(...deti) - RODIC;
      if (!z.zemrel) z.do = Math.min(z.do, z.od + 100);
    }
  }
  return Z;
}
const prevodOsy = (osoby) => Object.fromEntries(osoby.map((o) => [o.slug, {
  od: o.narozeni?.pozice ?? o.zacatekOdhadu,
  do: o.umrti && !o.umrti.jenMez ? o.umrti.pozice : o.end,
  odJiste: Boolean(o.narozeni?.jista && !o.narozeni.pred), doJiste: Boolean(o.umrti?.jista && !o.umrti.jenMez),
  zemrel: Boolean(o.umrti && !o.umrti.jenMez), zmin: [o.zilOd, o.zilPo].filter(Boolean).map((r) => r + 0.5),
}]));

/**
 * Data animace: { mista: [[název, lat, lon]], osoby: [[slug, jméno, roky, rod, od, do, doloženOd, doloženDo, [[rok, místo], …], další rody]], od, do }.
 * Vrátí null, když není co animovat (viz NEJMIN); stránka pak ovládání vůbec nevykreslí.
 * `osa` = výsledek zivoty() z časové osy, když ji web má. `rody` = site.lines, kvůli předkům společným víc rodům. Žijící se vynechávají.
 */
export function dataAnimace(people, places, osa, rody) {
  const zivot = osa ? zCasoveOsy(osa.osoby, people) : odhadZivotu(people);
  const obce = {};
  for (const pl of places) {
    const o = { ...pl, vzor: vzorObce(pl.name) };
    for (const l of pl.lines) for (const s of l.people) (obce[s] ??= []).push(o);
  }
  const mista = [], cislo = new Map();
  const mistoId = (m) => {
    if (!cislo.has(m.misto)) { cislo.set(m.misto, mista.length); mista.push([m.misto, m.lat, m.lon]); }
    return cislo.get(m.misto);
  };
  const vse = {};
  for (const p of Object.values(people)) vse[p.slug] = mistaOsoby(p, obce[p.slug]).map((m) => {   // „Lhota, hřbitov“ je v obci Lhota
    const obec = /, hřbitov/.test(m.misto) && places.find((x) => x.name === m.misto.split(',')[0]);
    return obec ? { ...m, misto: obec.name, lat: obec.lat, lon: obec.lon } : m;
  });

  const dalsiRody = {};
  for (const l of Object.values(rody ?? {})) for (const s of l.people ?? []) if (people[s] && (people[s].line ?? 0) !== l.k) (dalsiRody[s] ??= []).push(l.k);

  // Ve stejném roce má pevný údaj přednost před pouhým původem (platí poslední).
  const poradi = (a, b) => a.rok - b.rok || (a.slabe ? 0 : 1) - (b.slabe ? 0 : 1);

  // 1. Co o pobytech víme. `slabe` = z údaje plyne jen původ („z Lhoty“, „dcera sedláka v …“), ne že tam osoba v tom roce žila.
  const znamo = {};
  for (const p of Object.values(people)) {
    const z = zivot[p.slug];
    if (!z || chranena(p, z)) continue;
    const vZivote = (r) => r != null && r >= z.od - 1 && r <= z.do + 1;
    const udalosti = [], bezRoku = [], zminky = z.zmin.filter(vZivote), udaje = new Map();
    for (const m of vse[p.slug]) {
      if (m.druh === 'home') { if (!udaje.has(m.text)) udaje.set(m.text, []); udaje.get(m.text).push(m); continue; }
      const rok = m.druh === 'birth' ? z.od : m.druh === 'death' ? z.do : rokZTextu(m.text);
      if (vZivote(rok)) udalosti.push({ rok, druh: m.druh, m });
      else if (m.druh !== 'marriage') bezRoku.push(m);
    }
    for (const [text, mista] of udaje) {
      const rodice = /^(syn|dcera)(?!\p{L})(?!.*pokřtěn)/u.test(text), vnuk = /vnu[kč]/.test(text), roky = rokyMist(text, mista.map((m) => m.misto));
      mista.forEach((m, i) => {
        const x = vzorObce(m.misto).exec(text), pred = x ? text.slice(0, x.index) : '';
        // „2. manželka Anna Nováková z Lhoty“ říká, odkud byla ona
        const cizi = !rodice && /\p{Lu}\p{L}+\s+(?:\([^)]*\)\s*)?ze?\s+(?:vsi\s+)?$/u.test(pred);
        const slabe = (!x && /^ze?\s/.test(text)) || (rodice && !/\d{4}\s+ve?\s+$/.test(pred)) || /(?<!\p{L})(?:ze?|ex|nata|rodem)\s+(?:vsi\s+)?$/u.test(pred);
        const r = roky[i].filter((x) => vZivote(x.od));
        if (!vnuk) zminky.push(...r.flatMap((x) => [x.od, x.do]).filter(vZivote));
        if (rodice && slabe) return udalosti.push({ rok: z.od, druh: 'puvod', slabe, m });
        if ((vnuk || cizi) && slabe) r.length = 0;
        if (cizi) return bezRoku.push({ ...m, slabe });
        if (!r.length) {
          // „z Lhoty, v 1820 v Nové Vsi“, u ženy i jen „z Lhoty“ – odkud pocházela
          if (slabe && (p.sex === 'F' || (!i && mista.length > 1))) udalosti.push({ rok: z.od, druh: 'puvod', slabe, m });
          return bezRoku.push({ ...m, slabe });
        }
        udalosti.push({ rok: r[0].od, do: Math.min(z.do, Math.max(...r.map((x) => x.do))), druh: 'home', slabe, m });
      });
    }
    // Rodiště platí před původem a z „* Lhota“ a „křest Nová Ves“ platí první.
    const rodiste = udalosti.find((u) => u.druh === 'birth');
    if (rodiste) udalosti.splice(0, Infinity, ...udalosti.filter((u) => u === rodiste || !['birth', 'puvod'].includes(u.druh)));
    // Dítě narozené před svatbou přišlo na svět u matky, otec tam bydlet nemusel, když je tehdy doložený jinde.
    const svatby = p.sex === 'M' ? (p.facts ?? []).filter((f) => druhFaktu(f) === 'marriage') : [];
    const svatba = svatby.length && svatby.every((f) => rokZTextu(f) != null && !NEJISTE.test(f.slice(0, 40))) ? Math.min(...svatby.map(rokZTextu)) : -Infinity;
    let prvni = null;
    for (const d of p.children ?? []) {   // kde se narodilo dítě, tam rodiče bydleli
      if (!people[d] || chranena(people[d], zivot[d])) continue;
      const m = vse[d]?.find((x) => x.druh === 'birth'), rok = zivot[d]?.od;
      if (rok < svatba && udalosti.some((u) => u.druh === 'home' && !u.slabe && u.rok <= rok)) continue;
      if (vZivote(rok)) prvni = Math.min(prvni ?? rok, rok);
      if (m && vZivote(rok)) udalosti.push({ rok, druh: 'child', m });
    }
    udalosti.sort(poradi);
    znamo[p.slug] = { p, z, udalosti, bezRoku, zminky, prvni };
  }

  // Zmínka jinde uprostřed doloženého pobytu („v Lhotě 1800–1830, 1810 v Nové Vsi“) není stěhování a pouhé „z Lhoty“
  // není návrat do místa, odkud se osoba už odstěhovala.
  const bezNavratu = (u) => u.filter((x, i) => {
    if (x.druh !== 'home') return true;
    if (u.some((y) => y !== x && y.druh === 'home' && y.m.misto !== x.m.misto && y.rok < x.rok && y.do > x.rok && y.do > x.do)) return false;
    if (!x.slabe) return true;
    const driv = u.slice(0, i).filter((y) => y.druh !== 'marriage');
    return !driv.length || driv.at(-1).m.misto === x.m.misto || !driv.some((y) => y.m.misto === x.m.misto);
  });
  for (const o of Object.values(znamo)) {
    // „sedlák ve Lhotě“ bez roku platí na celý život, když není nic lepšího než původ a svatba
    const doma = o.bezRoku.find((m) => !m.slabe) ?? o.bezRoku[0];
    if (doma && !o.udalosti.some((u) => ['birth', 'home', 'death', 'child'].includes(u.druh))) {
      o.trvale = !doma.slabe;
      const puvod = o.udalosti.find((u) => u.druh === 'puvod'), svatba = o.udalosti.find((u) => u.druh === 'marriage');
      const zbytek = o.udalosti.filter((u) => u.druh !== 'puvod');
      if (!doma.slabe && puvod && svatba && puvod.m.misto !== doma.misto) o.udalosti = [puvod, { rok: svatba.rok, druh: 'home', m: doma }, ...zbytek];
      else if (!doma.slabe || !puvod) o.udalosti = [{ rok: o.z.od, druh: 'puvod', slabe: true, m: doma }, ...zbytek];
    }
    o.udalosti = bezNavratu(o.udalosti);
  }

  // Z událostí pobyty: [[rok, místo]].
  // Svatba bývala u nevěsty: po ní už platí místo, kde manželé potom žili. Svatební obec se bere jen u nevěsty bez jiného
  // staršího místa a tam, kde se po svatbě už nic neví.
  const pobytyZ = ({ p, z, trvale }, udalosti) => {
    const ven = [];
    udalosti.forEach((u, i) => {
      if (u.druh !== 'marriage') return ven.push([u.rok, u.m]);
      if (p.sex === 'F' && !ven.length) ven.push([z.od, u.m]);
      const dal = udalosti.slice(i + 1).find((x) => x.druh !== 'marriage');
      if (dal && udalosti[i - 1]?.druh === 'manzel' && u.rok - udalosti[i - 1].rok <= 1) return;   // už je u manžela
      if (trvale || (p.sex === 'M' && ven.length && dal && dal.m.misto !== u.m.misto && dal.rok - u.rok > 3)) return;   // muž zůstal, kde byl, a stěhoval se až později
      ven.push([u.rok, (dal ?? u).m]);
    });
    if (ven.length) ven[0][0] = Math.min(ven[0][0], z.od);
    return ven;
  };

  // 2. Kdo nemá po založení rodiny vlastní údaj, bydlí tam, kde manžel nebo manželka (odhad).
  const pevne = (u) => (u.druh === 'home' && !u.slabe) || u.druh === 'death';
  const manzel = {};
  for (const [slug, o] of Object.entries(znamo)) {
    const m = znamo[o.p.spouse], odKdy = o.prvni;
    if (!m || o.trvale || odKdy == null || o.udalosti.some((u) => u.druh === 'home' && !u.slabe && u.rok >= odKdy)) continue;
    const doKdy = Math.min(o.z.do, m.z.do + 1), pridat = [];
    const uManzela = m.udalosti.filter((u) => u.druh !== 'marriage');
    if (!m.trvale && !uManzela.some(pevne)) continue;
    if (!o.udalosti.some((u) => u.druh === 'child' && u.rok <= odKdy + 1)) {
      // muž se k ženě přestěhoval, jen když je tam doložená; žena k muži i do jeho rodiště
      const jeho = pobytyZ(m, m.udalosti), tam = (jeho.filter(([rok]) => rok <= odKdy).at(-1) ?? jeho[0])[1];
      if (o.p.sex !== 'M' || m.trvale || uManzela.some((u) => pevne(u) && u.m.misto === tam.misto)) pridat.push({ rok: odKdy, druh: 'manzel', m: tam });
    }
    for (const u of uManzela) if (pevne(u) && u.rok > odKdy && u.rok < doKdy && u.rok < o.z.do) pridat.push({ rok: u.rok, druh: 'manzel', m: u.m });
    if (pridat.length) manzel[slug] = pridat;
  }

  // 3. Z událostí pobyty.
  const osoby = [];
  for (const [slug, { p, z, udalosti: vlastni, zminky }] of Object.entries(znamo)) {
    const dolozene = [...zminky, ...vlastni.filter((u) => ['child', 'marriage'].includes(u.druh)).map((u) => u.rok)];
    if (z.odJiste) dolozene.push(z.od);
    if (z.doJiste) dolozene.push(z.do);
    const udalosti = bezNavratu([...vlastni, ...(manzel[slug] ?? [])].sort(poradi));
    const pobyty = pobytyZ(znamo[slug], udalosti).map(([rok, m]) => [rok, mistoId(m)]);
    if (!pobyty.length) continue;
    const tah = pobyty.filter((x, i) => pobyty[i + 1]?.[0] !== x[0]).filter((x, i, a) => !i || a[i - 1][1] !== x[1]);
    const r1 = (x) => Math.round(x * 10) / 10;
    osoby.push([p.slug, p.name, p.years ?? '', p.line ?? 0, r1(z.od), r1(z.do),
      dolozene.length ? r1(Math.min(...dolozene)) : 0, dolozene.length ? r1(Math.max(...dolozene)) : 0, tah.map(([r, m]) => [r1(r), m]), dalsiRody[slug] ?? []]);
  }
  // Animace má smysl, až když je na čem ji ukázat: dost předků s doloženým rokem a aspoň dvě obce.
  if (osoby.filter((o) => o[7]).length < NEJMIN.osob || new Set(osoby.flatMap((o) => o[8].map(([, m]) => m))).size < NEJMIN.obci) return null;
  return { mista, osoby, od: Math.floor(Math.min(...osoby.map((o) => o[4])) / 10) * 10, do: Math.ceil(Math.max(...osoby.map((o) => o[5]))) };
}

/** Pobyty: jeden záznam = jedna osoba v jednom místě od–do. `rody` = všechny rody, ke kterým osoba patří, první je hlavní. */
export const pobyty = (data) => data.osoby.flatMap((o, i) => o[8].map(([rok, misto], j) => ({ osoba: i, misto, rod: o[3], rody: [o[3], ...(o[9] ?? [])], od: rok, do: o[8][j + 1]?.[0] ?? o[5] })));

const mercY = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * (180 / Math.PI);
const spoj = (a, b) => (!a ? b : !b ? a : [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]);

/**
 * Záběry mapy: [{ rok, box: [lon0, y0, lon1, y1] }] (y v Mercatorovi). Počítají se dopředu z celého průběhu: mapa se rozšíří dřív,
 * než se nové místo objeví, a přiblíží se, až když se to vyplatí na delší dobu. Ojedinělé vzdálené místo (nejvýš
 * `mimo` podíl lidí, ale nikdy víc než `nejvic` předků) záběr neroztáhne, přehrávač na něj ukáže šipkou. `rod(k)` říká, které rody jsou zapnuté.
 */
export function zabery(data, pomer = 1.8, { mimo = 0.06, nejvic = 4, predem = 12, vydrzi = 25, zmena = 1.6, nejmin = 0.7, rod = () => true } = {}) {
  const P = pobyty(data).filter((p) => p.rody.some(rod)), body = data.mista.map(([, lat, lon]) => [lon, mercY(lat)]);
  const velikost = (b) => Math.max((b[2] - b[0]) / pomer, b[3] - b[1], nejmin / pomer);
  const obal = (ids) => ids.reduce((b, i) => spoj(b, [...body[i], ...body[i]]), null);
  const box = [];
  for (let r = data.od; r <= data.do; r++) {
    const n = new Map();
    for (const p of P) if (p.od <= r && p.do >= r) n.set(p.misto, (n.get(p.misto) ?? 0) + 1);
    let ids = [...n.keys()];
    const vsech = [...n.values()].reduce((a, b) => a + b, 0);
    let volno = vsech >= 12 ? Math.min(nejvic, Math.max(1, vsech * mimo)) : 0;
    while (ids.length > 2) {   // odebírá krajní místa, dokud to záběr výrazně zmenší
      const ted = velikost(obal(ids));
      const kraje = [0, 1].flatMap((o) => { const x = [...ids].sort((a, b) => body[a][o] - body[b][o]); return [x, [...x].reverse()]; });
      let nej = null;
      for (const s of kraje) {
        let pryc = 0;
        for (let i = 0; i < s.length - 2; i++) {
          pryc += n.get(s[i]);
          if (pryc > volno) break;
          const v = velikost(obal(s.slice(i + 1)));
          if (v < ted * 0.75 && (!nej || v < nej.v)) nej = { v, ids: s.slice(i + 1), pryc };
        }
      }
      if (!nej) break;
      ids = nej.ids; volno -= nej.pryc;
    }
    box.push(obal(ids));
  }
  const usek = (a, b) => { let v = null; for (let i = Math.max(0, a); i <= Math.min(box.length - 1, b); i++) v = spoj(v, box[i]); return v; };
  const vejde = (vetsi, b) => { const t = velikost(vetsi) * 0.02; return b[0] >= vetsi[0] - t && b[1] >= vetsi[1] - t && b[2] <= vetsi[2] + t && b[3] <= vetsi[3] + t; };
  const ven = [];
  for (let i = 0; i < box.length; i++) {
    const cil = usek(i, i + predem), dlouho = usek(i, i + vydrzi);
    if (!cil) continue;
    const ted = ven.at(-1)?.box;
    if (!ted || !vejde(ted, cil) || velikost(dlouho) * zmena < velikost(ted)) {
      // když stačí nepatrně větší záběr na mnohem delší dobu, vezme se rovnou, ať mapa nepopojíždí
      const box = [250, 150, 100, 60].map((d) => usek(i, i + d)).find((b) => velikost(b) <= velikost(dlouho) * 1.15) ?? dlouho;
      ven.push({ rok: data.od + i, box });
    }
  }
  return ven;
}

/** Zeměpisná šířka z Mercatorova y (opak mercY). */
export const latZY = (y) => (Math.atan(Math.exp((y * Math.PI) / 180)) * 360) / Math.PI - 90;
