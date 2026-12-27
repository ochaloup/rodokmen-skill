---
name: rodokmen-video-rodu
description: Přehledové video o jednom rodu pro dospělé (asi 4 minuty). Vlevo malovaný strom s přímou linií, vpravo mapa, po které jede kamera, s kartami lidí, výřezy matrik, plány domů, starými fotografiemi a grafy, vypravěč a tichá hudba. Fakta jen z projektu rodokmenu, scénář schvaluje uživatel. Spuštění „/rodokmen-video-rodu <rod>“. Spouštěcí fráze „video o rodu“, „video pro dospělé“, „strom a mapa“.
---

# Video o rodu: strom a mapa

Pro dospělé diváky z rodiny. Pro děti je `rodokmen-animace`, na delší poslech `rodokmen-podcast`.
`VIDEO_DIR` = složka tohoto skillu. Pracuje se v projektu rodokmenu, ve složce `animace/<rod>/<díl>/`.
Zkušební verze: kreslicí pomůcky a výroba jsou hotové, scéna (strom, mapa, záběry) se píše pro každý rod.

## Kroky
1. **Data.** Přímá linie rodu od nejstaršího předka k nejmladšímu členovi, jejich příběhy, zápisy, obce a zajímavosti.
   Má-li linie méně než pět doložených generací, řekni uživateli, že video bude chudé.
2. **Sumář a scénář** podle `reference/scenar.md`. Píše ho silnější model na psaní (v Claude Code agent `model: "fable"`).
   Ty ho zkontroluj proti datům (jména, roky, čísla, příbuzenství, počet předků) a větu po větě podle `cestina.md`.
3. **Schválení.** Ukaž uživateli text po záběrech, sporná místa a otázky na rodinu. Dřív nenamlouvej ani nekresli.
4. **Namluvení** podle `reference/namluveni.md` skillu `rodokmen-podcast`. Hlas a styl drž u všech rodů stejné, zapiš je
   do `animace/POSTUP.md`. Letopočty, jména a výslovnost v nahrávce ověř.
   Oprava: namluv znovu celé odstavce, vlož je v tichu mezi odstavci a do `casy.js` dej `KOTVY` (`kresleni.js`); scéna se nemění.
5. **Časy.** `casy.py` a `pauzy.py` ze skillu `rodokmen-animace` dají začátky vět a pauzy. Do `casy.js` dílu patří
   `UVOD`, `PAUZY` a `KONEC_HLASU`; funkce `V(čas v nahrávce)` je převede na čas ve videu, scéna používá jen ji.
6. **Kreslení.** Zkopíruj `VIDEO_DIR/tools/*` do `animace/`. Scéna načte `casy.js`, `kresleni.js` (text, karta, graf, výřez,
   kamera `klice`) a svou `scena.js`. Celý obraz musí jít nakreslit pro libovolný čas: `window.seek(t)`, `window.DELKA`.
7. **Kontrola.** `node nahled_hd.mjs <scena.html> <složka> 4` uloží snímek po 4 s. Prohlédni všechny: nic nepřetéká, nic
   nezakrývá mapu ani strom, karta sedí k větě, jména a čísla podle dat. Mezi připomínkami uživatele stačí náhledy.
8. **Video.** `bash slozit.sh <scena.html> <vypravec_pauzy.wav> <začátek hlasu v s> <výstup.mp4>`. Pak prohlédni snímky z MP4,
   délku a zvuk. Na web nejvýš 25 MiB.

## Obraz
- **Strom je vidět celou dobu.** Kdo je na řadě, svítí; manželka naskočí vedle. Cesta mezi generacemi roste po kmeni.
- **Mapa** jede plynule, nestřihá do černé. Místa jen se souřadnicemi z dat. Hranice, řeky a trať jen když o nich je řeč.
- **Panel** na mapě ukazuje doklad k větě: výřez zápisu, plán domu, fotografii nebo jeden jednoduchý graf. Vidět aspoň 6 s.
- **Skeny z matrik, knih a novin o rodině do videa patří**, se zdrojem. Vystřihni lištu prohlížeče i kurzor.
- Fotografie s licencí, která nedovoluje úpravy, ukaž celou. Tváře ani staré fotografie nedokresluj.
- Tichá hudba pod hlasem, u úmrtí ustoupí. Úvod bez dlouhé znělky.
