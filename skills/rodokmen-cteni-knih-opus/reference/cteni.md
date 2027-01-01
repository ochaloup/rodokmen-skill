# Modely, učení a stupně kontroly

## Povinná cesta místním modelem
Pro každou ruku projdi kroky v tomto pořadí. Po každém změř jména a data na stejném kontrolním vzorku a výsledek zapiš do
`pracovni/vytezovani/<kniha>/modely.tsv` (`ruka krok model jmena_presne jmena_do1 data pozn`). Skonči, jakmile je ruka ve stupni A nebo B.

1. **Hotové modely na disku:** společný model a modely naučené na podobných rukou a stejném století.
2. **Nové modely na internetu:** Zenodo, Hugging Face, články a dotaz na Gemini podle jazyka, století a písma knihy. Kandidáty
   vyzkoušej. Do `modely.tsv` zapiš i kde ses díval a co neprošlo.
3. **Učení z hotových přepisů, bez nového čtení:** přečtené knihy téhož století, jazyka nebo písaře. Přepis s konci řádků se
   spáruje skriptem s obrázky řádků. Namátkou ověř asi 25 párů na obrázku a každý 25. snímek nech stranou na měření.
4. **Doučení na písaře:** 50 řádků, u těžké ruky 300.
5. **Lepší vstup:** větší rozlišení, jiné dělení na řádky, úprava kontrastu, čtení po sloupcích tabulky.
6. **Slovníky a pravidla:** jména a místa farnosti, pevné formule, posloupnost dat a čísel listů vyberou mezi čteními modelů.

**Opus čte celou ruku sám, až když** všech šest kroků má řádek v `modely.tsv` a ruka je pořád ve stupni C. Krok, který nejde udělat
(nemáme přepis téže doby), má řádek s důvodem. Ruka do 5 stran smí přeskočit kroky 3 až 5. Jedna těžká ruka neznamená, že Opus čte i ostatní.
Nevíš-li, zda pokračovat, zeptej se Fable, ukaž mu `modely.tsv` a řiď se doporučením.
Místní model nezmírňuje cíl: každý zápis se všemi detaily. Co model vynechal, doplní kontrola.

## Postup modelů se bere z matriky-index
Neopisujeme ho. Pokaždé načti aktuální znění: `git fetch upstream` a
`git show upstream/main:.claude/skills/cteni-knihy/SKILL.md`. Nový nebo lepší postup převezmi. U nás jinak:
- nic nestahuje (`ocr.py priprav <archiv>/<kniha> --bez-stazeni`) a na začátku se neptá, co chce člověk dělat sám,
- o souhlasu s odesláním rozhoduje náš skill.

**Které modely:** co nejvíc různých místních modelů, které pro jazyk a písmo knihy dávají smysl, nejméně dva. Důležitější než počet
je, aby byly **jiného druhu**: naučený a základní model téhož typu se pletou stejně a počítají se jako jeden hlas.

| pramen | zkus (stav 12/2026, nabídku pokaždé ověř) |
|---|---|
| čeština 17.–19. století | PP-OCRv6 (základ k učení), TužkaOCR; hotový otevřený český model rukopisu jsme nenašli |
| latina 16.–19. století | navíc McCATMuS (kraken, https://zenodo.org/records/13788177), TRIDIS v2 (https://huggingface.co/magistermilitum/tridis_v2_HTR_historical_manuscripts, spíš starší písmo) |
| německý kurent | navíc TrOCR: https://huggingface.co/dh-unibe/trocr-kurrent (19. století), https://huggingface.co/dh-unibe/trocr-kurrent-XVI-XVII, https://huggingface.co/dh-unibe/trocr-german-kurrent-xvi-xix-from-kurrent-v2; celé strany a tabulky https://huggingface.co/13fragments/kurrent-transcriber-1b; české země 19. století https://zenodo.org/records/11673242 (kraken) |
| kniha ve více jazycích | vybírej po oddílech, ne pro celou knihu |

1. Podívej se do `zkusenosti.md`, na Zenodo a Hugging Face (i podle data, ne jen podle oblíbenosti) a zeptej se Gemini, jestli není
   něco nového nebo bližšího. Co Gemini najde, ověř na stránce modelu. „Nic dalšího není“ piš jen s tím, kde ses díval.
2. Každého kandidáta změř na týchž asi 20 kontrolních řádcích každé ruky. Nech si ho, když čte skoro jako nejlepší, nebo když
   trefí jména, která ostatní minuly. Ostatní vyřaď a výsledek zapiš do `zkusenosti.md`, i neúspěch.
3. Jen modely, které běží na tomto počítači, s licencí pro takové použití a bez spouštění cizího kódu z repozitáře modelu
   (`trust_remote_code`). Stažení nad 2 GB řekni předem. Snímky se nikam neposílají.
4. U nové ruky zkus i modely, které jsme už naučili na podobné ruce. Naučené modely nemaž.

**První čtení dělá společný model.** Je-li v projektu větší model naučený na řádcích z víc knih téhož jazyka a písma (cestu drží
`zkusenosti.md`), začni jím a na písaře ho douč. Snadná ruka 50 řádků, těžká 300. Víc už skoro nepomáhá. Změřeno na knize, kterou
model neviděl: snadné ruce 94–97 % znaků, těžké 85–88 % a jen asi polovina slov s velkým písmenem bez chyby. Proto i s ním platí
stupně kontroly níže a jména vždy ověřuje Opus na výřezu.

## Učení
- Učí se **písař s aspoň 20 stranami**. Neučí se ten, u kterého se základní modely shodnou tak, že návod říká „bez tréninku“.
- **Učící řádky potřebují největší jistotu**, model jejich chybu zopakuje v celé knize. Opus je přečte ze zvětšeného výřezu,
  Fable naslepo jen z obrázku. Porovnej znak po znaku i s velikostí písmen a tečkami. Rozdíl rozhodne výřez; sporný řádek
  se neučí. Kontrolní řádky stejně pečlivě, stojí na nich uváděná přesnost.
- Máme-li ověřené zápisy téže ruky, předvyplní řádky (`archy.py … --precteno`). Je to jen návrh ke kontrole.
- **Kolik řádků:** 50 až 70 stačí na souvislý text. Čte-li model po naučení jména špatně a ruka má přes 50 stran, ať Opus přečte
  ukázku ze dvou míst knihy přesně po řádcích a z ní se skriptem spárují stovky řádků. Pár dvojic si prohlédni na obrázku.
  Zkušenost: 900 a 1200 řádků zvedlo jména nejvýš o písmeno vedle z 69 na 91 % a z 54 na 83 %. Stačí 6 epoch.
- **Měř jména, ne znaky.** Model s 88 % znaků mohl mít správně jen 38 % jmen.
- **Souběžně:** každý písař s `OMP_NUM_THREADS=4`, start po 8 s, na 16 jádrech tři. Víc až podle `zatez.py`.
- Nepomohlo-li učení, zkus jednou víc řádků nebo jiný model. Pak použij lepší z obou a jdi dál.

## Stupeň kontroly pro každého písaře
Přesnost na znak nestačí, rozhodují jména a data. Opus přečte naslepo 30 náhodných zápisů písaře a porovná je s modely.

| stupeň | kdy | co dělá Opus |
|---|---|---|
| **A** | jména a data má model ve vzorku správně aspoň v 95 % | sestaví zápisy ze strojového textu, na snímek se dívá u neshod modelů, neznámých jmen, dat a okrajů |
| **B** | něco mezi | projde jednou každý zápis: strojový text vedle výřezu, opraví ho |
| **C** | model čte špatně (jména pod 60 %) i po celé povinné cestě, nebo má písař jen pár stran | čte sám z výřezu |

Hranice jsou výchozí odhad, upřesni je podle `zkusenosti.md`. **Druhé celé čtení Opusem se nedělá.** Místo něj jsou jména
proti sobě a zkouška naslepo. Najde-li zkouška víc než ojedinělou chybu ve jménech, datech nebo vsích, písař dostane přísnější stupeň.

**Shoda není důkaz.** Modely i Opus se pletou stejně: podobná písmena, opakované formule, zvyklé jméno místo neobvyklého. Model
naučený na chybném řádku navíc potvrdí chybu učitele.

## Práce Opusu
- Zadání vyplň ze `sablony/`: `zadani_kontroly.md` (stupeň A a B, i rozhodčí), `zadani_cteni.md` (stupeň C a vzorek),
  `zadani_zk.md` (zkouška naslepo). Nejdřív si sám prohlédni pár stran každé ruky a popiš do zadání její písmena, zkratky,
  formule, místa a podpisy. Co se neurčí předem, udělá každý agent jinak.
- Agent dostane úsek jedné ruky (25–35 dvoustran) a píše průběžně do svého souboru. Po pádu pokračuje za posledním zápisem.
- Opravy dělá skript se seznamem oprav, ať jde pustit znovu. Strojové čtení se nemění.
- Fable a Codex dostanou jen obrázek, ne naše čtení ani otázku, o které písmeno jde. Codexu dávky po 25, od nejnejistějších,
  nic mladšího než 1900. Nemá-li limit, přeskoč ho a zapiš to.

## Kontroly dat
Vyber, co má u pramene smysl: počet zápisů na stranu, pořadí a mezery v datech, věk proti datům, den křtu a narození, čísla domů
i v textu, u gruntů součty, splátky a návaznost držitelů. Oprava v údajích patří i do `text`.

- **Obce, svědci a světci:** `porovnej_pole.py` najde jména v polích `obec` a `ostatni`, která v doslovném přepisu nejsou. Pusť ho na
  celou knihu před zkouškou naslepo, porovnání příjmení tyhle chyby nevidí. U obce ověř i okraj a nadpis oddílu.
- **Čísla, která jdou popořadě** (ohledací listy, čísla zápisů): `poradi.py` ukáže číslo nebo datum, které nesedí, a s `--mezery`
  chybějící čísla. Číslují-li se za faru, dej mu všechny její knihy naráz. Chybějící číslo nemusí být vynechaný zápis.
- **Roční součty faráře** porovnej s počtem přečtených zápisů. Rozdíl = spočítej zápisy na snímcích toho roku.

**Stejná událost ve dvou pramenech:** kde máme druhý pramen, porovnej je. **Vždy křty proti úmrtím dětí** (jméno, otec, ves, věk),
dál svatba a křty dětí, úmrtí a nová
svatba vdovce, držitel a dům v gruntu proti matrice a soupisu. U cizích lidí stačí, co jde spárovat skriptem, u naší rodiny
projdi všechno. Rozpor = znovu na oba snímky. Sedí-li čtení a prameny si odporují, nech obě znění a u naší rodiny to zapiš mezi rozpory.
