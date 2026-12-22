---
name: rodokmen-badatelna
description: Živá podpora při návštěvě knihovny nebo archivu. Hlídá složku, kam se synchronizují fotky z mobilu, každou novou fotku hned zpracuje (kvalita, kniha a strana, přepis, překlad z němčiny/latiny/kurentu, souvislost s rodokmenem) a průběžně radí, co fotit dál. Na vyžádání umí fotky z Androidu přenášet kabelem (adb-sync). Pamatuje si, kterou knihu nebo matriku uživatel právě fotí. Spuštění „/rodokmen-badatelna <složka>“ (absolutní cesta nebo cesta v pracovni/). Spouštěcí fráze: „jsem v knihovně“, „jsem v archivu“, „fotím v badatelně“.
---

# Badatelna – živé zpracování fotek

Uživatel fotí v knihovně nebo archivu mobilem. Fotky se mu samy synchronizují do složky na tomto počítači.
Sleduje tuhle relaci (Remote Control) a čeká na rychlou radu. Často neumí německy, latinsky, kurent ani švabach.
Proto ty čteš, překládáš a říkáš mu česky, kam se podívat a co vyfotit.

**Priorita v badatelně: rychlá rada > přepis > zápis do dat.** Návštěva je drahá a omezená časem.
Na novou fotku odpověz do minuty. Přepis a zápis do dat mohou doběhnout později.

`BADATELNA_DIR` = složka tohoto skillu (systém ji ukázal při načtení jako „Base directory“). Pracuje se v kořeni
projektu rodokmenu (skill `rodokmen`).

## Povolení ke kopiím
Na začátku se zeptej, jestli knihovna nebo archiv dovoluje fotit a přepisovat pro badatelské účely (rodokmen).
Odpověď zapiš do `sezeni.md`. Když ano, přepisuj strany, které souvisí s rodokmenem, celé a doslovně – ať se k textu
dá vrátit bez nové návštěvy. Fotky a doslovné přepisy zůstávají v `pracovni/`; na web jde jen to, co uživatel
schválí: výpisky a krátké citace se stranou (skill `rodokmen`, `reference/pribehy.md` → Knihy a literatura).

## Soubory sezení
Vše je v `pracovni/badatelna/<název složky>/` (mimo git, přežije restart):
| Soubor | Obsah |
|---|---|
| `sezeni.md` | **paměť sezení**: místo, datum, povolení, seznam přání, knihy (obal, signatura, vyfocené strany, chybějící strany), deník fotek, návrhy do dat |
| `TED.md` | jen aktuální stav, při každé změně celý přepsat (formát níže) |
| `zpracovane.txt` | fotky hotové (píše `hlidka.py hotovo`) |
| `nahledy/` | náhledy 1600 px (dělá hlídka), `prepisy/<foto>.md` přepisy od pomocníků |

Po zkrácení kontextu nebo pádu relace **nejdřív přečti `sezeni.md`** a pokračuj. Je to jediný zdroj kontextu.

## Start
1. Pokud ještě neběží skill `rodokmen`, načti ho (pravidla dat). Přečti `data/STAV.md`.
2. Složka z argumentu: absolutní cesta, nebo cesta vůči kořeni projektu, nebo vůči `pracovni/`. Bez argumentu se zeptej.
3. **Seznam přání:** co se má v tomto místě hledat – `data/archivni_dotazy.md`, „Rozpracováno“ v `data/STAV.md`
   a vlastní seznamy úkolů projektu. Místo neznáš → zeptej se jednou větou („Kde jsi – v knihovně, v archivu?“).
4. Existuje `sezeni.md`? Navaž. Jinak ho založ: místo, datum (`date`), seznam přání po knihách/svazcích s čísly stran a důvodem.
5. Spusť hlídku přes **Monitor** (`timeout_ms` 1800000, popis „nové fotky v <složka>“):
   `python3 -I BADATELNA_DIR/hlidka.py hlidej <složka>`
   Při prvním spuštění jsou starší fotky ve složce brány jako hotové (`--vse` = zpracovat i je).
   Když Monitor vyprší, hned ho spusť znovu, bez komentáře. Nezpracované fotky ohlásí znovu sám.
6. Napiš `TED.md` a do relace krátce: co je v plánu, čím začít (nejdůležitější kniha a strana).

## Fotky přes USB kabel (adb-sync, jen na vyžádání)
Možnost, ne automatika. Nabídni ji jednou větou, když fotky nechodí (bez sítě v badatelně, cloud zpožďuje, mobil
Android bez synchronizace), nebo když se uživatel ptá, jak dostat fotky z mobilu rychle. Sám ji nespouštěj.
- Skript `BADATELNA_DIR/adb-sync.sh` kopíruje každou fotku, která přibude v mobilu, do složky
  na počítači. Starší fotky v mobilu ignoruje. Nápověda: `adb-sync.sh -h`.
- Potřeba: Android a USB kabel; v počítači `adb` (Debian/Ubuntu `sudo apt install adb`), bash 4+, `numfmt`.
  V mobilu jednou: 7× klepnout na „Číslo sestavení“, v „Možnostech pro vývojáře“ zapnout „Ladění USB“,
  po připojení potvrdit „Povolit“ a „Vždy povolit z tohoto počítače“. Kontrola: `adb devices` ukáže stav `device`.
- Spuštění na pozadí (Bash `run_in_background`), cíl = hlídaná složka:
  `bash BADATELNA_DIR/adb-sync.sh -s /sdcard/DCIM/Camera <složka>`
  Hlídka pak fotky hlásí sama. Instalaci `adb` a potvrzení v mobilu dělá uživatel (příkaz mu dej s `!`).

## Každá nová fotka (událost „NOVÁ FOTKA <cesta> | náhled <cesta>“)
Přijde-li jich víc najednou, ber je po řadě. Rady dej jednou za celou dávku.
1. **Prohlédni náhled** (Read). Kvalita: ostrost, celá strana, prsty, odlesk, oříznutý okraj. Text drobný nebo
   pochybný → výřez z originálu: `python3 -I BADATELNA_DIR/hlidka.py vyrez <foto> x0,y0,x1,y1`
   (zlomky 0–1 podle náhledu, výstup 2400 px do `pracovni/badatelna/vyrezy/`). Špatná fotka → hned **„PŘEFOŤ“** s důvodem.
   Fotka obrazovky, kde stránka zabírá jen část → poraď přiblížit a dát kurzor stranou.
   **Než začneš číst, `grep` jméno/čp. v `data/zaznamy.json`** – známý zápis stačí poznat, nečti ho znovu.
2. **Zařaď ji:**
   - **obal, titulní list, tiráž, štítek svazku** → nová aktivní kniha. Zapiš do `sezeni.md` název, autora, rok,
     signaturu (u matriky farnost, druh, roky, signaturu nebo inventární číslo). Chybí-li tiráž, požádej o ni (citace).
   - **obsah, rejstřík** → vyhledej hesla ze seznamu přání (obce, příjmení, čp.) a hned napiš čísla stran.
     Nová hesla, která souvisí s rodem (příjmení rodu, obce předků), přidej do přání.
   - **textová strana / matriční list** → číslo strany (folia), co na ní je, jestli je tam něco z přání.
     Strana patří jiné knize, než je aktivní → řekni to a zeptej se, nebo podle typografie přepni.
   - Bez obalu nevíš, co je to za knihu → požádej o obal nebo titulní list.
3. **Odpověz v relaci** pevným krátkým formátem (uživatel čte na mobilu):
   ```
   📷 s. 245 (kronika obce) ✓ ostré – Novák Martin, Lhota čp. 14: je to náš č. 344 (stejný dům, roky sedí)
   ➡️ Dál: s. 201 (Malý čp. 60), pak s. 352–354
   ```
   Řádek „📷“ = co je na fotce a co to znamená pro rodokmen. Řádek „➡️“ = konkrétní další krok (strana, heslo, rok).
   U matriky přidej, co na stránce hledat: „hledej ve 2. sloupci jméno *Nowak*, čp. 6 je v 1. sloupci“.
   Německá slova piš tak, jak je uvidí na stránce, a česky vedle. Navigace podle čísel a roků, ne podle čtení textu.
4. **Přepis** jen u stran, které souvisí s rodokmenem (strany z přání, rejstřík, zápisy rodu).
   Pusť pomocníka na pozadí (Agent, `model: "sonnet"`, `run_in_background`), nejvýš 2 najednou. Zadání:
   - cesta k originálu, kniha a strana ze `sezeni.md`, koho a co hledáme (jména, čp., obce),
   - číst z originálu ve výřezech (`python3 -I tools/overit.py <foto> x0,y0,x1,y1 <prefix>`), ne z náhledu,
   - výstup do `pracovni/badatelna/<složka>/prepisy/<foto>.md`: **doslovný přepis celé strany** (i u novodobé
     knihy) a český překlad, je-li text cizojazyčný; seznam osob (jméno, role, rok, čp., obec), nejistá místa „(?)“, nečitelná „[…]“,
   - do zadání vlož větu o povolení ze `sezeni.md` (kdo a kdy fotit a přepisovat dovolil), jinak pomocník přepis
     knihy chráněné autorským právem může odmítnout,
   - u každé osoby výsledek `grep` v `data/osoby.py`, `data/zaznamy.json` a `data/research_log.md` (známá / nová),
   - do `data/` nic nepíše. Síť nepotřebuje.
   Kurent a matriční zápisy rodu čti **sám** (pomocníkům na těžké ruce nevěř, viz skill `rodokmen`).
   Krátké strany (heslo v rejstříku, jedna věta) přepiš sám rovnou.
5. **Výsledek pomocníka:** ověř klíčová čtení sám na originálu. Do `sezeni.md` zapiš „návrh do dat“ (osoba,
   údaj, zdroj, `doc`/`prob`). Novinka nebo rozpor → řekni to v relaci jako krátký příběh. Změní-li to přání
   (nové jméno, další strana), uprav seznam a `TED.md`.
6. `python3 -I BADATELNA_DIR/hlidka.py hotovo <složka> <foto>`, deník fotek v `sezeni.md`
   (foto → kniha, strana, kvalita, 1 řádek obsahu, stav přepisu), přepiš `TED.md`.

## TED.md – vždy celý přepsat
**Nikdy přes Write/Edit** (relace by ukázala rušivý diff). Jen jedním příkazem, každý řádek jako argument:
`python3 -I BADATELNA_DIR/hlidka.py ted <složka> "# Teď (…)" "Aktivní: …" "➡️ Teď fotit: …"`
```
# Teď (<čas>, <místo>)
Aktivní: <kniha / svazek>
➡️ Teď fotit: s. 201, 352–354
🔁 Přefotit: s. 247 (rozmazané dole)
Z této knihy chybí: s. 183, 290, seznam pramenů (~s. 558)
Další kniha: místopis okresu, nejdřív obsah (místní rejstřík)
Nálezy dnes: 3 (Novák čp. 14 = č. 344 …)
Přepisy běží: 2 · hotovo fotek: 14/16
```
Jen aktuální věci, žádná historie (ta je v `sezeni.md`).

## Upozornění na mobil
`PushNotification` jen tehdy, když uživatel musí jednat hned: přefotit, velký nález, kniha je hotová a má
vzít další, studovna/archiv hlásí problém. Ne u každé fotky. Zpráva < 200 znaků, česky, nejdřív co udělat.

## Když fotky nechodí
Mezi fotkami nedělej jiný výzkum na archivech (zahltilo by to relaci). Připravuj data: dokončuj ověření,
návrhy do dat, příští strany. Po ~10 minutách klidu zapiš hotové věci do dat (viz níže).

## Konec sezení (uživatel řekne „konec“, „jdu domů“, nebo dlouho nic)
1. Zastav Monitor (TaskStop). Zkontroluj `hlidka.py stav <složka>` – nic nesmí čekat.
2. Zapiš do dat podle skillu `rodokmen` (6 kroků zápisu, příběhy osob, `kontrola.py`):
   - **knihy:** fotky a doslovné přepisy zůstávají v `pracovni/badatelna/<složka>/`; do dat jdou údaje s citací
     (autor, název, strana) a výpisky,
   - **matriky a archiválie:** originál přes `tools/vyrez.py` (výřez zápisu), ostatní do `dokumenty/`.
3. Deník `data/research_log.md` (i co se nenašlo), v `data/archivni_dotazy.md` označ vyfocené a zapiš, co zbývá
   na příště (po knihách a stranách), `data/STAV.md`. Pak navrhni uložení (git commit).
4. V relaci: co se dnes našlo (příběhem), kolik nových osob a údajů, co fotit příště.
