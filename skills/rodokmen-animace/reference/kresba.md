# Kreslení a časování

Scéna je jedno SVG 1280×720 a časová osa GSAP. Kresba je z `lib/kresba.js`, scéna nad ní jen skládá a časuje.

## Knihovna
- Tvary: `el(tag, atributy, rodič)`, `skupina(rodič, id, x, y, měřítko)`.
- Postavy a věci: `postava(rodič, id, x, y, {kosile, vesta, kabat, saty, kalhoty, puncochy, boty, vlasy, knir, paruka, klobouk,
  koruna, bryle, hul, shrbeny…}, měřítko)`, `krava`, `chalupa`, `plot`, `strom`, `cedule`, `bublina(rodič, id, x, y, text, velikost)`.
- Časová osa `const O = osa($('titulek'))`: `rekni(t, text)` věta vypravěče (titulek jen s `{ titulky: true }`), `pop` objevení,
  `ukaz`, `pryc`, `chuze(t, co, x, doba)`, `mrk`.
- Letopočet vlevo dole (díly z historie): `const ROK = rokVRohu($('s'), '1754')` po vytvoření všech scén, pak
  `ROK.rok(tl, t, '1757')` a `ROK.pocitej(tl, t, 1757, 1779, doba)`. Scény přidané později vkládej před `ROK.g`, ať je rok navrchu.
- Konec: `O.hotovo(konec, casy)`. `casy` jsou dvojice [čas v nahrávce, čas ve scéně]; video se mezi nimi lineárně srovná,
  scénu není třeba přečasovat. S pauzami `O.hotovo(konec, sPauzami(casy, PAUZY))`.
- Každý díl si může přidat vlastní pomocníky do `dil.js`; jména nesmí kolidovat s konstantami ve `scena.html`.

## Titulky (jen na přání)
- Výchozí je bez titulků; pozadí scén pak kresli přes celou výšku 720 px. Na přání `osa($('titulek'), { titulky: true })`
  a pruh pod titulky `<rect y="640" height="80">` ve scéně.
- `rekni` titulek sám zalomí nejvýš do dvou řádků a zmenší písmo (28 → 20 px). Co se nevejde, ohlásí náhled i render
  „CHYBA: TITULEK SE NEVEJDE“ – větu rozděl do dvou `rekni`. Rok slovy hlásí „CHYBA: TITULEK MÁ ROK SLOVY“.

## Pauzy
- `pauzy.js`: `PAUZY = [[čas v původní nahrávce, délka, sekundy scény], …]`. Čas těsně před začátkem další věty.
- Po informativní scéně (letopočet, nové téma, číslo) 1 s a stojící obraz, pak přechod. Po vtipu žádná pauza.
- `pauzy.py` pauzu posune do nejbližšího ticha mezi větami a zkrátí ji, aby celé ticho bylo nejvýš 1,8 s. Opravené časy zapíše do `pauzy.js`.
- Pauza musí ležet před přechodem scény, jinak obraz zamrzne v půlce prolínačky. Náhled hlásí „PAUZA UPROSTŘED PŘECHODU“;
  přechod (`pryc`/`ukaz`) pak posuň až za čas pauzy.
- U pointy 3–4 s; třetí číslo říká, kolik sekund scény se za pauzu zpomaleně přehraje, aby se pointa hýbala.
  Animace pointy musí ve scéně začít hned za větou.
- `pauzy.py` vloží pauzy do kopie nahrávky (`vypravec_pauzy.wav`) a vyplní je šumem místnosti z téže mezery
  s prolínačkou, nikdy digitální nulou (to je slyšet jako vypnutí a lupnutí). Původní nahrávka zůstává.

## Na co si dát pozor
- Zvýraznění (záře, šipka, jmenovka) se hýbe s tím, co zvýrazňuje: když se posouvá fronta, posouvá se i záře.
- Dobové věci: pečeť, ne razítko; podpis negramotného třemi šikmými křížky ×××; oblečení podle stavu.
- Popisky a bubliny nepřekrývají postavy ani jiný text; ověř na náhledu.
- Úvodní pohlednice: vtipné drobnosti ve vsi (zvoník, kluci honí kachnu, kočka krade buřt), rychlost klidně svižná.
- Drobnosti v dílu (5–7): hýbou se, když se hlavní děj na chvíli zastaví, nebo stranou od něj; ověř na náhledu začátek a konec.
- Co letí (číslo, mince), doletí na viditelné místo a zůstane; nejlépe tam, kde ho nese další scéna. GSAP bere `x`/`y`
  jako absolutní polohu skupiny, ne posun; posun piš `'+=40'`.
- `svgOrigin` je v souřadnicích celého obrázku (1280×720), ne skupiny: otáčení kolem počátku skupiny posunuté na (x, y) je `svgOrigin: 'x y'`.
- Koupě a předání: peníze jdou od kupce k prodávajícímu, věc (kolík s praporkem za pole, klíč) opačně, obojí vidět.
