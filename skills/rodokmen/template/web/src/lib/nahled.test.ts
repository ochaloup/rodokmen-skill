// Testy náhledu obrázků: npm test  (Node ≥ 22.18 spouští TypeScript přímo)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { coUkazat, init, jeObrazek, obycejnyKlik } from './nahled.ts';

const O = 'https://rodina.example';
const klik = { button: 0, ctrlKey: false, metaKey: false, shiftKey: false, altKey: false };

test('obrázek je jen soubor s příponou obrázku na stejném webu', () => {
  for (const h of ['/stranky/obec/mapa.jpg', '/a/b.JPEG', 'foto.png', '/x.webp', '/znak.svg', '/a.gif', `${O}/v.avif`]) assert.equal(jeObrazek(h, O), true, h);
  for (const h of ['/stranka/obec/', '/dok.pdf', '/a.jpg.html', 'https://commons.wikimedia.org/wiki/File:A.jpg',
    'https://jiny.web/a.jpg', '', null, undefined, 'mailto:x@y.cz']) assert.equal(jeObrazek(h, O), false, String(h));
  assert.equal(jeObrazek('/mapa.jpg?v=2', O), true);
  assert.equal(jeObrazek('/mapa.jpg#detail', O), true);
});

test('Ctrl, Cmd, Shift, Alt a prostřední tlačítko nechají prohlížeč otevřít kartu', () => {
  assert.equal(obycejnyKlik(klik), true);
  for (const k of ['ctrlKey', 'metaKey', 'shiftKey', 'altKey'] as const) assert.equal(obycejnyKlik({ ...klik, [k]: true }), false, k);
  assert.equal(obycejnyKlik({ ...klik, button: 1 }), false);
  assert.equal(obycejnyKlik({ ...klik, defaultPrevented: true }), false);
});

test('popisek: figcaption má přednost před alt, download a data-nahled="ne" náhled vypnou', () => {
  assert.deepEqual(coUkazat({ href: '/m.jpg', popisek: ' Mapa 1838 ', alt: 'alt' }, klik, O), { src: '/m.jpg', popis: 'Mapa 1838' });
  assert.deepEqual(coUkazat({ href: '/m.jpg', alt: 'Znak' }, klik, O), { src: '/m.jpg', popis: 'Znak' });
  assert.deepEqual(coUkazat({ href: '/m.jpg' }, klik, O), { src: '/m.jpg', popis: '' });
  assert.equal(coUkazat({ href: '/m.jpg', download: true }, klik, O), null);
  assert.equal(coUkazat({ href: '/m.jpg', nahled: 'ne' }, klik, O), null);
  assert.equal(coUkazat({ href: '/stranka/' }, klik, O), null);
  assert.equal(coUkazat({ href: '/m.jpg' }, { ...klik, ctrlKey: true }, O), null);
});

// Malý falešný DOM: jen to, co init() používá.
class El {
  tag: string; attrs: Record<string, string> = {}; children: El[] = []; parent: El | null = null; listeners: Record<string, Function[]> = {};
  className = ''; textContent = ''; dataset: Record<string, string> = {}; open = false; classes = new Set<string>();
  constructor(tag: string) { this.tag = tag; }
  get classList() { const s = this.classes; return { add: (c: string) => s.add(c), remove: (c: string) => s.delete(c), toggle: (c: string) => (s.has(c) ? s.delete(c) : s.add(c)), contains: (c: string) => s.has(c) }; }
  set innerHTML(_h: string) {
    const mk = (tag: string, cls = '') => { const e = new El(tag); e.className = cls; e.parent = this; this.children.push(e); return e; };
    mk('button', 'nahled-zavrit'); mk('img'); mk('p', 'nahled-popis'); const p = mk('p', 'nahled-odkaz'); const a = new El('a'); a.parent = p; p.children.push(a);
  }
  get href() { return this.attrs.href; }
  setAttribute(k: string, v: string) { this.attrs[k] = v; }
  getAttribute(k: string) { return this.attrs[k] ?? null; }
  hasAttribute(k: string) { return k in this.attrs; }
  appendChild(c: El) { c.parent = this; this.children.push(c); }
  addEventListener(t: string, f: Function) { (this.listeners[t] ||= []).push(f); }
  fire(t: string, ev: object = {}) { (this.listeners[t] || []).forEach((f) => f({ target: this, ...ev })); }
  all(): El[] { return this.children.flatMap((c) => [c, ...c.all()]); }
  querySelector(sel: string): El | null {
    const [s, sub] = sel.split(' ');
    const hit = this.all().find((e) => (s.startsWith('.') ? e.className === s.slice(1) : e.tag === s)) || null;
    return sub && hit ? hit.querySelector(sub) : hit;
  }
  closest(sel: string): El | null {
    for (let e: El | null = this; e; e = e.parent) if ((sel === 'a[href]' && e.tag === 'a' && 'href' in e.attrs) || e.tag === sel) return e;
    return null;
  }
  showModal() { this.open = true; }
  close() { this.open = false; this.fire('close'); }
}

function stranka() {
  const body = new El('body');
  const fig = new El('figure'); body.appendChild(fig);
  const a = new El('a'); a.setAttribute('href', `${O}/stranky/obec/mapa.jpg`); fig.appendChild(a);
  const img = new El('img'); img.setAttribute('alt', 'Mapa'); a.appendChild(img);
  const cap = new El('figcaption'); cap.textContent = 'Ves na skice 1838'; fig.appendChild(cap);
  const odkaz = new El('a'); odkaz.setAttribute('href', `${O}/stranka/obec/`); body.appendChild(odkaz);
  const docListeners: Function[] = [];
  const doc = {
    location: { origin: O }, body,
    createElement: (t: string) => new El(t),
    addEventListener: (_t: string, f: Function) => docListeners.push(f),
  };
  const klikni = (cil: El, mod = {}) => {
    let zabrano = false;
    docListeners.forEach((f) => f({ ...klik, ...mod, target: cil, preventDefault: () => { zabrano = true; } }));
    return zabrano;
  };
  return { doc, body, img, odkaz, klikni };
}

test('klik na obrázek otevře okno s obrázkem a popiskem, stránka zůstane', () => {
  const s = stranka();
  init(s.doc as unknown as Document);
  assert.equal(s.klikni(s.img), true, 'výchozí otevření odkazu se má zarazit');
  const dlg = s.body.children.find((c) => c.tag === 'dialog')!;
  assert.ok(dlg, 'okno se přidá do stránky');
  assert.equal(dlg.open, true);
  assert.equal(dlg.querySelector('img')!.getAttribute('src'), `${O}/stranky/obec/mapa.jpg`);
  assert.equal(dlg.querySelector('.nahled-popis')!.textContent, 'Ves na skice 1838');
  assert.equal(dlg.querySelector('.nahled-odkaz a')!.getAttribute('href'), `${O}/stranky/obec/mapa.jpg`);
  dlg.querySelector('img')!.fire('click');
  assert.equal(dlg.classList.contains('plna'), true, 'klik na obrázek přepne skutečnou velikost');
  dlg.fire('click');
  assert.equal(dlg.open, false, 'klik vedle obrázku okno zavře');
  assert.equal(dlg.classList.contains('plna'), false);
  s.klikni(s.img);
  assert.equal(s.body.children.filter((c) => c.tag === 'dialog').length, 1, 'okno se vytvoří jen jednou');
});

test('do načtení nového obrázku je okno schované, starý obrázek se neukáže', () => {
  const s = stranka();
  init(s.doc as unknown as Document);
  s.klikni(s.img);
  const dlg = s.body.children.find((c) => c.tag === 'dialog')!;
  const img = dlg.querySelector('img')!;
  assert.equal(dlg.classList.contains('nacita'), true, 'před načtením schované');
  img.fire('load');
  assert.equal(dlg.classList.contains('nacita'), false, 'po načtení vidět');
  dlg.close();
  s.klikni(s.img);
  assert.equal(dlg.classList.contains('nacita'), false, 'týž obrázek je načtený, load znovu nepřijde');
  dlg.close();
  s.img.parent!.setAttribute('href', `${O}/stranky/obec/znak.png`);
  s.klikni(s.img);
  assert.equal(dlg.classList.contains('nacita'), true, 'jiný obrázek: zase schované');
  img.fire('error');
  assert.equal(dlg.classList.contains('nacita'), false, 'chyba načtení okno neschová navždy');
});

test('odkaz na stránku a Ctrl+klik na obrázek okno neotevřou', () => {
  const s = stranka();
  init(s.doc as unknown as Document);
  assert.equal(s.klikni(s.odkaz), false);
  assert.equal(s.klikni(s.img, { ctrlKey: true }), false);
  assert.equal(s.body.children.some((c) => c.tag === 'dialog'), false);
});
