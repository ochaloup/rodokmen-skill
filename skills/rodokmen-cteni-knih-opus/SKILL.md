---
name: rodokmen-cteni-knih-opus
description: Plné čtení celých knih, jejichž snímky už jsou na disku (matriky, gruntovní knihy, soupisy; čeština, latina, němčina, kurent). Čtou povinně místní modely (bez kreditů), Opus je učí, rozhoduje sporná místa a kontroluje; sám čte jen ruku, kde všechny možnosti místních modelů prokazatelně selhaly. Výsledek opraví a rozšíří rodokmen a pošle pull requesty do matriky-index a mapa-matrik. Eviduje stav po snímcích, takže jde navázat a dočíst nově přidané snímky. Spuštění uživatelem „/rodokmen-cteni-knih-opus [archiv/kniha …]“ je i souhlas s odesláním PR a s jejich licencí. Spouštěcí fráze: „přečti knihu“, „vytěž knihu“, „dočti nové snímky“, „stav čtení knih“.
---

# Čtení celých knih z disku

## Cíl
**Přečíst všechno do detailu: každý zápis na každém snímku, který máme, se všemi jmény a poznámkami.** Z toho:
1. **opravit rodokmen** – každý náš zápis z knihy porovnat s novým čtením,
2. **rozšířit rodokmen** – najít příbuzné, které jsme přehlédli,
3. **dát čtení ostatním** – PR do https://github.com/pe-pan/matriky-index,
4. **ukázat, kde co v knize je** – PR do https://github.com/ondrnovy/mapa-matrik (bez jmen).

Kniha je hotová, až jsou splněné všechny čtyři body u všech jejích snímků na disku. Rozsah sám nezužuj. Co nejde dočíst, hned
řekni a nech v evidenci otevřené.

## Kdo co dělá
**Knihu čte místní model. Je to povinnost, ne přednost.** Opus celou ruku čte sám, jen když jsou vyčerpané všechny kroky
v `reference/cteni.md` → Povinná cesta místním modelem a výsledek každého je zapsaný. „Model čte špatně“ bez těch kroků nestačí.

| kdo | role |
|---|---|
| **místní modely** (víc různých) | čtenář: přečtou celou knihu, naučí se na písaře |
| Opus | učitel (učící řádky), rozhodčí (neshody), kontrolor (jména, data), validátor (zkouška naslepo), vedoucí celé práce; čtenář jen u ruky, kde povinná cesta prokazatelně selhala |
| Fable | druhé čtení učících řádků naslepo; místa, která nerozhodl Opus; rada, když není jasné, jak dál |
| Codex | druhé oko u míst, která nerozhodl ani Fable; nerozhoduje |

Platí i skill `rodokmen` (zápis do dat, brzda, soukromí). `CTENI_DIR` je složka tohoto skillu. Podrobnosti čti, až je potřebuješ:
`reference/cteni.md` (modely, učení, stupně kontroly), `jmena.md` (jména proti sobě), `evidence.md` (stav, nové snímky),
`odeslani.md` (PR), `uceni_modelu.md` (výklad doučení modelu pro uživatele, s cvičením).

## Postup jedné knihy
Výchozí je jedna kniha. Pracovní složka `pracovni/vytezovani/<kniha>/`, stav `data/vytezovani/snimky.tsv`.

1. **Najdi všechny její snímky na disku**, ne jen ve složce knihy (`evidence.md` → Kde všude hledat snímky). Teprve potom `stav.py najdi`.
   **Poznej knihu.** Co to je za pramen, jazyk, písmo, kolik písařů, jak vypadá zápis. Podívej se do
   `data/vytezovani/zkusenosti.md`, co fungovalo u podobné knihy.
2. **Projdi povinnou cestu místním modelem** (`cteni.md`). Najdi modely pro její jazyk a písmo, co nejvíc různých, i nové na internetu. Máš-li společný model z dřívějších knih, první čte on. Ať přečtou celou knihu na pozadí, bez kreditů.
3. **Opus učí** písaře, kteří mají aspoň 20 stran. Víc písařů se učí souběžně. Naučený model knihu přečte znovu.
4. **Změř každého písaře** na kontrolním vzorku a urči stupeň kontroly A, B nebo C (`cteni.md`).
5. **Opus rozhodne a opraví** podle stupně: neshody modelů, neznámá jména, data. Výsledkem jsou celé zápisy.
6. **Jména proti sobě** (`jmena.md`): v knize, s jinými knihami místa, podle domu, se slovníkem místa
   a s rodokmenem. Stejné události ve dvou pramenech proti sobě. Pak obce a svědci proti přepisu a čísla listů proti datům
   (`cteni.md` → Kontroly dat).
7. **Nerozhodnutá místa:** Fable, pak Codex, konečné slovo má Opus nad výřezem.
8. **Zkouška naslepo** (`zkouska.py`): aspoň 60 zápisů. Chyba = projít celý ten druh chyb, případně přísnější stupeň.
9. **Rodokmen, před odesláním, i když ještě chybí snímky:** `rodokmen.py` vypíše každý náš zápis z knihy a každý další zápis
   našich rodin. Ke každému řádku napiš verdikt nad snímkem, ne z přepisu: sedí / opraven rodokmen / opravena kniha / nový
   příbuzný / jiná rodina. Porovnej datum, jména, ves, povolání i kmotry. Liší-li se datum nebo zápis v knize chybí, chyba je
   na jedné ze stran. Pak opravy, nálezy, příběhy a deník. `rodokmen=ano` v evidenci až po `rodokmen.py --over` bez chyby.
   Co kniha naznačí, ale nedoloží (nejistý předek, jiná fara, chybějící křest), zapiš hned jako úkol do `data/PLAN.md`:
   číslo osoby, co hledat, v které knize a letech. Do `STAV.md` dej jen odkaz na úkol. Z plánu si ho vezme smyčka.
10. **Odeslání** obou PR, pak `stav.py napln` a `stav.py over` bez nesrovnalosti.
11. **Poučení a zpráva.** Řádek do `zkusenosti.md`. Uživateli: nové o rodině, počty, výsledek zkoušky, nejistá místa,
    odkazy na PR.

## Pravidla, která platí vždy
- **Rozhoduje snímek**, ne většina modelů, ne jiná kniha a ne to, co dává smysl. Co nejde rozhodnout, má `[?]`.
- Claude čte jen ze zvětšených výřezů, nikdy z celé zmenšené strany.
- **Dvě podoby jména:** `text` doslova, `osoby` a `ostatni` dnešní češtinou. Výklad do nich nepatří.
- **Nic se nestahuje.** Výjimka: chybí do 10 snímků, zkus je přes brzdu; po první blokaci konec.
- Do rodokmenu jen naše rodina.
- Všechno hned na disk. Sezení může kdykoli skončit.

## Souhlas
Spustil-li skill uživatel, má souhlas s větví a pushem do jeho forků, s otevřením PR v obou projektech a s licencí (index CC BY 4.0,
mapa CC0). Znovu se neptej. Načetl-li sis skill sám, připrav větve a zeptej se. Souhlas neplatí pro nasazení webu, push
rodokmenu ani odpovědi správcům.

## Víc knih najednou
**Knihy jedné fary čti za sebou**, model naučený na první stačí často i na další a slovník jmen už je hotový. Platí to pro stejné
století a jazyk; u jiného změř model i slovník znovu.

Jen když si o to uživatel řekne. Agentů spusť, kolik je potřeba. Před každou další knihou spusť `zatez.py`, ukaž čísla a
zeptej se, jestli ji opravdu začít. Bez odpovědi pokračuj v rozdělaných.

## Jak se skill učí
Kniha je pokaždé jiná. Co se ukázalo u jedné, patří do `data/vytezovani/zkusenosti.md`, ne sem. Potvrdí-li se to u další
odlišné knihy, navrhni uživateli pravidlo do skillu, a raději uprav stávající, než přidat nové.

## Nástroje (`python3 -I CTENI_DIR/tools/<nástroj>`, z kořene projektu)
| nástroj | k čemu |
|---|---|
| `stav.py` | evidence: `najdi`, `nastav`, `napln`, `over`, `knihy` |
| `porovnej_jmena.py` | příjmení proti sobě |
| `porovnej_cteni.py` | rozdíly dvou čtení |
| `rodokmen.py` | naše zápisy a rodiny proti knize, `--over` hlídá verdikty |
| `pasy.py` | zvětšené pásy strany |
| `porovnej_pole.py` | obce, svědci a světci v polích proti doslovnému přepisu |
| `poradi.py` | čísla listů a zápisů proti datům, chybějící čísla |
| `do_indexu.py`, `do_mapy.py` | hotové čtení do větve indexu a mapy |
| `zkouska.py` | zkouška naslepo: výběr a porovnání |
| `zatez.py` | vejde se na počítač další kniha? |
