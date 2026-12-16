# Kreslení a časování

Scéna je jedno SVG 1280×720 a časová osa GSAP. Kresba je z `lib/kresba.js`, scéna nad ní jen skládá a časuje.

## Knihovna
- Tvary: `el(tag, atributy, rodič)`, `skupina(rodič, id, x, y, měřítko)`.
- Postavy a věci: `postava(rodič, id, x, y, {kosile, vesta, kabat, saty, kalhoty, puncochy, boty, vlasy, knir, paruka, klobouk,
  koruna, bryle, hul, shrbeny…}, měřítko)`, `krava`, `chalupa`, `plot`, `strom`, `cedule`, `bublina(rodič, id, x, y, text, velikost)`.
- Časová osa `const O = osa($('titulek'))`: `rekni(t, text)` titulek, `pop` objevení, `ukaz`, `pryc`, `chuze(t, co, x, doba)`, `mrk`.
- Konec: `O.hotovo(konec, casy)`. `casy` jsou dvojice [čas v nahrávce, čas ve scéně]; video se mezi nimi lineárně srovná,
  scénu není třeba přečasovat. S pauzami `O.hotovo(konec, sPauzami(casy, PAUZY))`.
- Každý díl si může přidat vlastní pomocníky do `dil.js`; jména nesmí kolidovat s konstantami ve `scena.html`.

## Titulky
- `rekni` titulek sám zalomí nejvýš do dvou řádků a zmenší písmo (28 → 20 px). Co se nevejde, ohlásí náhled i render
  „CHYBA: TITULEK SE NEVEJDE“ – větu rozděl do dvou `rekni`.
- Letopočty a velká čísla číslicemi; rok slovy hlásí „CHYBA: TITULEK MÁ ROK SLOVY“.

## Pauzy
- `pauzy.js`: `PAUZY = [[čas v původní nahrávce, délka, sekundy scény], …]`. Čas těsně před začátkem další věty.
- Po informativní scéně (letopočet, nové téma, číslo) 1,3 s ticha a stojící obraz, pak přechod. 2 s je moc.
- U pointy 3–4 s; třetí číslo říká, kolik sekund scény se za pauzu zpomaleně přehraje, aby se pointa hýbala.
  Animace pointy musí ve scéně začít hned za větou.
- `pauzy.py` vloží ticho do kopie nahrávky (`vypravec_pauzy.wav`); původní nahrávka zůstává.

## Na co si dát pozor
- Zvýraznění (záře, šipka, jmenovka) se hýbe s tím, co zvýrazňuje: když se posouvá fronta, posouvá se i záře.
- Dobové věci: pečeť, ne razítko; podpis negramotného třemi šikmými křížky ×××; oblečení podle stavu.
- Popisky a bubliny nepřekrývají postavy ani jiný text; ověř na náhledu.
- Úvodní pohlednice: vtipné drobnosti ve vsi (zvoník, kluci honí kachnu, kočka krade buřt), rychlost klidně svižná.
