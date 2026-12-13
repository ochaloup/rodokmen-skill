---
name: rodokmen-podcast
description: Příprava rodinného podcastu z rodokmenu. Projde data projektu, udělá velkou rešerši (závěrečné práce, knihy, archivy, web, Gemini), navrhne řadu dílů, probere ji s uživatelem a napíše velmi podrobný sumář dílu, ze kterého jiný model napíše scénář. Na přání scénář sám zadá vhodnému modelu, zkontroluje ho a po změnách v rodokmenu díl aktualizuje. Spuštění „/rodokmen-podcast <rod>“. Spouštěcí fráze: „udělej podcast“, „podcast o rodu“, „sumář podcastu“, „aktualizuj podcast“.
---

# Podcast o rodu

Výsledek je **sumář dílu**: obsáhlý podklad se vším, co se dá vyprávět, a s pokyny pro autora. Scénář píše jiný model.
Podcast vypráví **příběh jedné rodiny v dějinách jejího kraje**. Posluchači jsou příbuzní, kteří mají dějepis ze základní
nebo střední školy.

Pracuje se v kořeni projektu rodokmenu (skill `rodokmen`, načti ho kvůli pravidlům dat a šetrnosti k archivům).
`PODCAST_DIR` = složka tohoto skillu („Base directory“). Návody čti, až je potřebuješ:
`reference/reserse.md` (krok 2), `reference/dejepis.md` (co se učí ve škole), `reference/sumar.md` (krok 5),
`reference/pro_autora.md` (pokyny pro autora scénáře, kroky 5 až 7).

## Zásady, které platí vždy
1. **Všechno, co v podcastu zazní, musí vycházet z přečteného zdroje a mít ho u sebe zapsaný.** Ne ze shrnutí, ne z odpovědi Gemini, ne z paměti,
   ne kvůli hezčí větě. Co zdroj nemá, v sumáři není, nebo je to otevřená otázka.
2. **Drží se rodina.** Jeden rod, jeho přímí předci a jejich nejbližší. Vedlejší rod jen tam, kde se s hlavním potká.
   Cizí příběh z kraje jen jako krátké srovnání. Víc takové látky = samostatný vedlejší díl.
3. **Místo se řídí rodinou.** V každé době se mluví o vsi, kde rodina tehdy žila. Pozdější bydliště nepředbíhat:
   kam se rod přistěhoval roku 1908, o tom díl o 18. století nevypráví.
4. **Dovozovat se smí a má**, když to rešerše dokládá pro lidi stejného stavu, místa a doby. Vylož, jak věc fungovala,
   že to předek nejspíš dělal, kdy nemusel a jaké měl jiné možnosti.
5. **Stále ukotvovat.** Kdo to je, čí je syn, kde je doma, kolik mu je, který je rok. I opakovaně.
6. **U každé události se ptát proč.** Proč tehdy, proč takhle, kdo u toho byl, co se v rodině dělo ten rok.
7. **Každé číslo převést na něco, co si jde představit**, z téže doby a kraje.
8. Podcast není hotové dílo. Všechno ukládej tak, aby šel sumář později doplnit.

## Soubory
| Kde | Co |
|---|---|
| `podcast/<rod>/RADA.md` | schválená řada dílů, rozhodnutí uživatele, stav kroků – **po pádu číst první** |
| `podcast/<rod>/reserse/` | výpisky ze zdrojů, časová osa, listy předků, `NASKENOVAT.md` (v gitu) |
| `podcast/<rod>/<díl>/sumar.md` | sumář dílu pro autora scénáře |
| `podcast/<rod>/<díl>/scenar/NN_nazev.txt` | scénář po částech (píše autor) |
| `podcast/<rod>/<díl>/kontrola.md` | výsledek kontroly scénáře |
| `podcast/REJSTRIK.md` | co už kde bylo vysvětleno, za všechny rody na webu |
| `pracovni/podcast/<rod>/zdroje/` | stažené originály (PDF, stránky, skeny). Není v gitu ani v záloze |

`pracovni/` se může ztratit. Ke každému staženému zdroji proto ve výpisku zapiš odkaz a datum. Prameny, na kterých díl
stojí, zkopíruj i do `dokumenty/archiv/` podle pravidel projektu.

## Krok 0 – Příprava (bez otázek)
1. `RADA.md` existuje → přečti ho a pokračuj tam, kde se skončilo.
2. Projdi data: `data/osoby.py`, `data/pribehy_osob.md`, `data/pribeh.md`, `data/zajimavosti.md`, `data/stranky/`,
   `data/rozpory_a_novinky.md`, `dokumenty/archiv/README.md`, `data/research_log.md` (grep podle jmen), stávající podcasty.
3. Sestav tabulku předků: roky, kde kdy žil, stav a řemeslo, doložené události, jistota vazby, kolik je látky.
4. Najdi oblouk rodiny: co získali, ztratili, o co se několik generací snažili.

## Krok 1 – Doptání, kolo první
Na nic se neptej naprázdno. **Každá otázka má zjištění z dat, možnosti a tvoje doporučení.** Vynech, co je v datech
nebo v `RADA.md`. Témata: rod a větev, počet a hranice dílů, opěrné téma, zvláštní díly (voják, emigrace, vzpomínky,
místo), rodinná vyprávění, co je citlivé. Na konci vždy nabídni: **„Souhlasím se všemi návrhy, pokračuj.“**
Odpovědi zapiš do `RADA.md`.

## Krok 2 – Velká rešerše
Podle `reference/reserse.md`. Nejdůležitější a nejdelší krok, nezkracuj ho. Povinně: vše v projektu, **bakalářské,
magisterské a disertační (PhD) práce**, odborné články a knihy, místní web, kroniky a muzea. **Každý dotaz pusť dvakrát:**
vlastním vyhledáváním i přes Gemini (v terminálu, jinak na webu přes Playwright nebo Chrome).
Každý zdroj se stáhne, přečte a dostane vlastní výpisek. Teprve z výpisků vznikne časová osa a listy předků.

## Krok 3 – Knihy k naskenování
Do `reserse/NASKENOVAT.md`: kniha, které kapitoly a proč, kde ji mají, kterého dílu se týká, stav. Řekni to uživateli
a **nečekej na to**, díl se připraví i bez nich. Úkol zapiš i do seznamu úkolů projektu. Focení vede skill
`rodokmen-badatelna`. Až fotky přijdou → krok 8.

## Krok 4 – Doptání, kolo druhé
Ukaž, co rešerše našla, a navrhni 2–3 podoby řady s doporučením. U každého dílu: pracovní název, předci a roky, opěrné
téma, oblouk, nejsilnější příběhy, slabá místa, délka. K doporučené podobě přidej 2–4 úryvky po 5–10 větách, ať má uživatel co
kritizovat (slouží k domluvě o tónu, do sumáře jen jako vzor). Znovu nabídni „Souhlasím se všemi návrhy, pokračuj“. Připomínky zapiš do `RADA.md` jako pravidla.

Výchozí tvar časového dílu: **jeden díl zhruba jedno století, asi 40 minut**. Délka se řídí látkou. Přes 50 minut
navrhni rozdělení, pod 25 minut spojení nebo další rešerši. První díl řady začíná nejstarším předkem: jak se na něj
přišlo, jak fungují archivy a proč se dál do minulosti zatím nedošlo.

## Krok 5 – Sumář dílu
Podle `reference/sumar.md`. Jeden sumář = jeden díl. Je **velmi obsáhlý a v odrážkách**: všechny údaje se zdroji,
souvislosti, podrobnosti příběhů a návrhy vyprávění. Není to text podcastu a neladí se v něm formulace. Nic v něm nezkracuj kvůli délce podcastu a nerozděluj ho na pětiminutové kusy. Dělení na části, stropy
a délka jsou jen v metadatech jako doporučení autorovi.
První verze sumáře není hotová. Vždy projde koly podle `reference/sumar.md` → **Kola oprav**: oponent s čistou hlavou
ji ověří a hledá odpovědi na každé „proč“ a „jak“, pak se doplní a oponent ji projde znovu. Dělej to sám, uživatel to
nemá objevovat za tebe.
Nakonec porovnej s `podcast/REJSTRIK.md` a ostatními díly: co je vyložené jinde, označ „jen připomenout, viz díl …“.

## Krok 5.5 – Kdo napíše scénář
Zeptej se, s doporučením podle toho, co je k dispozici:
- **A) Jiný model mimo Claude Code.** Uživatel mu dá jediný soubor `sumar.md`. Řekni mu přesně, kam má výsledek uložit
  a jak má vypadat (`reference/pro_autora.md`, Odevzdání).
- **B) Napíše to pomocník tady.** Agent s modelem silným na text (doporuč `fable`, jinak `opus`). Dostane cestu k `sumar.md`
  a připomínky z `RADA.md`. Píše celý díl najednou, aby držel pohromadě, a ukládá po částech. Nepouští se do rešerše.

## Krok 6 – Kontrola scénáře
1. `python3 -I PODCAST_DIR/tools/podcast.py kontrola podcast/<rod>/<díl>` – délka částí, hustota jmen a čísel.
   Jsou to **ukazatele, ne zákazy**. Nikdy kvůli nim nevyhazuj dobrý obsah a nezkracuj díl.
2. Přečti díl celý. Každé tvrzení musí být v sumáři. Co tam není, najdi ve zdroji, nebo škrtni.
3. Není dovozené podané jako doložené? Je vždy jasné, o kom je řeč, kde a kdy? Není někde „a proč?“ bez odpovědi?
4. Drží se díl rodiny a vsi, kde tehdy žila? Neopakuje výklad z jiného dílu?
5. Nález s návrhem opravy zapiš do `kontrola.md`. Opravy udělá autor, drobnosti ty.
Pak doplň `podcast/REJSTRIK.md`.

## Krok 7 – Zvuk
Uživatel namluví části v převodníku textu na řeč a uloží je jako `zvuk/<stejný název>.wav`. Pak:
`podcast.py namluveno <díl>` (zapamatuje texty) a `slep.py <výstup.mp3> <části…>` (znělka a spojení).

## Krok 8 – Aktualizace
Spouštěč: nový údaj v rodokmenu, oskenovaná kniha, připomínka posluchače.
1. Nový zdroj → výpisek → časová osa a list předka → **celý sumář** dílu. Zvedni verzi a doplň oddíl „Změny“:
   co je nové, proč a kterých částí scénáře se to týká.
2. Autor dostane nový sumář i dosavadní scénář a přepíše jen dotčené části. Názvy ostatních souborů se nemění.
3. `podcast.py stav <díl>` ukáže, které části je potřeba znovu namluvit. Ostatní zvuk zůstává.
