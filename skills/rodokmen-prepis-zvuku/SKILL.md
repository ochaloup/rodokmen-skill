---
name: rodokmen-prepis-zvuku
description: Přepis rodinných nahrávek (vyprávění, rozhovory, setkání; m4a, mp3, wav) do čitelné češtiny s rozlišením mluvčích A, B, C. Rozpoznává místně na tomto počítači (Faster Whisper), porovná několik průchodů, udělá dvě kola oprav, ověří jména proti rodokmenu a každou nejistotu označí. Spouštěcí fráze: „přepiš nahrávku“, „mám nahrávku babičky“, „přepis zvuku“, „kdo na nahrávce mluví“, „převeď vyprávění do textu“.
---

# Přepis rodinných nahrávek

**Cíl: text, který rodina přečte bez zadrhnutí a kterému může věřit.** Automat dá jen surovinu. Čitelný a poctivý přepis
vzniká až dvěma koly oprav a ověřením. Žádné kolo nevynechávej, ani u krátké nahrávky.

Platí i skill `rodokmen` (zápis do dat, soukromí). `ZVUK_DIR` je složka tohoto skillu. První instalace, složky a příkazy:
`reference/prikazy.md`. Co se zkoušelo a proč je nastavení takové: `reference/zkusenosti.md`.

## Pravidla
- **Zvuk neopouští počítač.** Po síti se stahují jen modely. Žádná webová služba na přepis bez výslovného souhlasu.
- Originál nahrávky neměň. Surové průchody nikdy nepřepisuj, opravy patří do redakce.
- **Claude neslyší.** Nikdy netvrď „ověřeno poslechem“. To smí napsat jen člověk, který místo opravdu poslechl.
- **Shoda dvou průchodů není důkaz.** Oba modely umí udělat stejnou chybu. Plynulá věta může být vymyšlená.
- Jméno, rok, místo a příbuzenský vztah nesmí vzniknout z domněnky. Nejisté má `[otazník?]`, nečitelné `[nesrozumitelné]`.
- Rodokmen pomáhá s pravopisem, ne s obsahem. Když mluvčí řekne něco jiného než matrika, přepiš, co řekl, a rozpor zapiš zvlášť.

## Postup

**0. Okolnosti.** Zjisti od uživatele nebo ze souboru: kdy, kde, při jaké příležitosti, kdo nahrával a kdo mluví. Čas začátku je
v názvu nebo jako konec mínus délka (`ffprobe`). Zapiš do `metadata.json`. Existují-li ruční popisky témat, jsou pro
jména spolehlivější než automat (staré bývají ve Windows-1250).

**1. Průchody** (`rozpoznej.py`), vždy aspoň tři celé: Turbo z původního zvuku, plný large-v3 z původního zvuku, Turbo
s vyrovnanou hlasitostí. Běží na pozadí a po přerušení naváže.

**2. Mluvčí** (`mluvci.py`). Písmena jsou společná pro celou sadu. Je to odhad podle hlasu, venku a při překřikování slabý. Písmeno
rozhoduj z hlasu **a** z obsahu: kdo se ptá a kdo odpovídá, kdo říká „můj táta“, koho oslovují. Jméno k písmenu piš s důvodem.
Nejistou repliku označ `A?`. Děti smí mít společné písmeno.

**3. První kolo oprav: smysl** (`podklad.py`). Přečti všechny průchody vedle sebe celé, ne jen sondy. U každé věty vyber nebo slož znění, které
má oporu v některém průchodu a dává smysl v tématu. Piš redakci po úsecích s tématem. Ponech nářečí, hovorové tvary
a styl mluvčího. Vynech jen koktání, vycpávky a zacyklení. Boční hovor a hry dětí shrň do řádku `*:`.
Co nedává smysl v žádném průchodu, nedomýšlej.

**4. Druhé kolo oprav: čeština a jména.** Spusť `sestav.py` a projdi celý text znovu, tentokrát jen jako čtenář:
- slova, která slovník nezná, a věty, které česky nedávají smysl: vrať se k průchodům, oprav, nebo označ;
- slova bez opory v průchodech: každé musí být zjevná oprava zkomoleniny (`měl píší` → `měl knížky`), jinak `[?]`;
- vynechané úseky: buď doplň, nebo řádkem `*:` řekni, co tam je;
- jména a místa proti `data/osoby.py`, `data/mista.json` a `data/udaje_od_rodiny.md`; roky a věk proti sobě navzájem.

**5. Sporná místa.** Kde na slově záleží (jméno, rok, vztah), rozpoznej výřez 2–4 minuty znovu oběma modely, venku
s potlačeným větrem (`prikazy.md`). `--napoveda` jen na krátký výřez a nikdy jako opora: jméno, které dal jen průchod s nápovědou, se do
dat nezapisuje ani jako „nejspíš“.

**6. Ověření.** `sestav.py` musí skončit bez chyb. Pak přečti hotový Markdown od začátku do konce naposledy a namátkou aspoň
deset úseků porovnej s průchody. Do `KONTROLA.md` napiš, co je nejisté a **stojí za poslech**, s časem a důvodem, nejdůležitější nahoře.

**7. Vytěžení: dvě čtení hotového přepisu.** Nikdy z paměti po redakci. Výsledkem je `VYTEZENI.md` vedle přepisu
(formát v `prikazy.md`): každé téma má aspoň jeden řádek, i když se z něj nic nebere.
- **První čtení, co zaznělo.** Jdi téma po tématu a vypiš každý fakt o každé osobě, i vyslovený mimochodem: vztah, narození, úmrtí
  a příčina, sňatky, děti, povolání, školy, bydliště, stěhování. Data rodokmenu zatím neotvírej, ať vidíš, co říká nahrávka.
- **Druhé čtení, porovnání s rodokmenem.** Čti přepis znovu od začátku. U každého řádku otevři záznam osoby v `data/osoby.py`
  (i `SIDE` a příbuzné kolem), její příběh a `data/udaje_od_rodiny.md`. Zapiš, co tam stojí, a výsledek: *potvrzuje*, *doplňuje*,
  *odporuje*, nebo *vynecháno* s důvodem. Přepočítej věk a roky. Přidej, co první čtení přehlédlo.
- U bezejmenných („jeho bratr“, „babiččina sestra“) zkus osobu najít v datech. Ptej se jen na to, co data neřeknou.
- Mluví-li dva o téže věci různě, zapiš a uživateli řekni obě verze a kdo je řekl.
- `vytezeno.py` musí skončit bez chyb. Hlídá jen vynechaná témata, ne přehlédnutý fakt uvnitř tématu; od toho je druhé čtení.

**8. Do rodokmenu.** Teprve z `VYTEZENI.md`. Přepis, tabulka a metadata do `data/deniky/`, zvuk zůstává v `pracovni/`. Co rodina řekla, do
`data/udaje_od_rodiny.md` (kdo, kdy, nahrávka a čas), rozpory do `data/rozpory_a_novinky.md`, stopy do plánu, hledání do deníku. Fakt
z vyprávění má stav `fam`, nikdy `doc`. Na web jen se souhlasem; hovor o žijících, nemocech, penězích a sporech nejdřív ukaž uživateli.
Chce-li uživatel něco vynechat, projdi zápis po položkách a škrtni jen to, ne i fakta kolem.
Opraví-li uživatel, co zaznělo, oprav data; v přepisu nech slova mluvčího a přidej řádek `*:`.

**9. Zpráva uživateli.** Nejdřív co nového nahrávka říká o rodině, pak kdo je které písmeno a pět až deset míst k poslechu.
