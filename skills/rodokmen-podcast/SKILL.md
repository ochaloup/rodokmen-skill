---
name: rodokmen-podcast
description: Příprava rodinného podcastu z rodokmenu. Projde data projektu, udělá velkou rešerši (závěrečné práce, knihy, archivy, web, Gemini), navrhne řadu dílů, probere ji s uživatelem a napíše velmi podrobný sumář dílu, ze kterého jiný model napíše scénář. Na přání scénář sám zadá vhodnému modelu, zkontroluje ho a po změnách v rodokmenu díl aktualizuje. Spuštění „/rodokmen-podcast <rod>“. Spouštěcí fráze: „udělej podcast“, „podcast o rodu“, „sumář podcastu“, „aktualizuj podcast“.
---

# Podcast o rodu

Podcast vede **od českých dějin přes místo k osobním příběhům**. Posluchač se dozví, co se dělo v Čechách, co se dělo v místě,
kde rodina žila, jak tam lidé žili a co pro ně nařízení a události doby znamenaly. Rodina je linka, která ho tím provede.
Posluchači jsou příbuzní, kteří mají dějepis ze základní nebo střední školy. Skill k němu připraví **sumář dílu**: podrobný podklad, ze kterého scénář napíše jiný model.

Pracuje se v kořeni projektu rodokmenu (načti skill `rodokmen` kvůli pravidlům dat a šetrnosti k archivům).
`PODCAST_DIR` = složka tohoto skillu („Base directory“). Návody čti, až je potřebuješ:

| Návod | Kdy | Co v něm je |
|---|---|---|
| `reference/reserse.md` | kroky 0, 2 a 5 | kde a jak hledat, pomocníci, přenos nálezů do rodokmenu, otázky ke každé události, převody, kola s oponentem |
| `reference/dejepis.md` | kroky 2, 4 a 5 | osa dějin, podle které se vymezí díly a jejich části; co posluchač zná ze školy |
| `reference/sumar.md` | krok 5 | co je sumář, druhy tvrzení, osnova |
| `reference/pro_autora.md` | kroky 4, 5 a 6 | jak se má vyprávět, délka částí, odevzdání |

## Zásady
1. **Všechno má zdroj, který jsi stáhl a přečetl.** Shrnutí, odpověď Gemini ani paměť zdroj nejsou. Co zdroj nemá,
   je otevřená otázka.
2. **Od dějin k člověku, s různou vahou vrstev:**

   | Vrstva | Kolik jí je | K čemu je |
   |---|---|---|
   | **Svět** | pár vět na začátku dílu, dál už ne | ukotví posluchače: „V té době vládl ve Francii Ludvík XIV.“ |
   | **Čechy** | krátce v každém období | připomenou, jaká je doba: kdo vládl, co nařídil, válka, daně, víra, úroda |
   | **Místo a kraj** | podrobně | ves, panství, městečko: co se tam stalo, jak to tam vypadalo, kdo tam byl pánem |
   | **Život člověka a rodina** | podrobně, těžiště dílu | jak žil, co pro něj nařízení nebo událost znamenaly, co udělal náš předek |

   Svět je pro posluchače daleko, proto se k němu díl nevrací. Válka, která prošla krajem, patří k Čechám a k místu. U každého
   nařízení a události řekni, **co to znamenalo pro obyčejného člověka**: kolik platil, co musel, co nesměl, co mu přišlo do vsi.
   Chybí-li v některém období Čechy, místo, život lidí nebo rodina, sumář ani scénář není hotový a vrací se do rešerše.
   Dvě chyby jsou stejně velké:
   - **samá rodina:** smlouvy, částky a data, ale posluchač neví, v jaké době je a proč se to děje,
   - **samé dějiny:** výklad nebo cizí příběhy, ve kterých se rodina ztratí.
3. **Linkou je jedna rodina.** Jeden rod, jeho přímí předci a jejich nejbližší. Vedlejší rod jen tam, kde se s hlavním potká.
   Příběh cizího člověka jen jako krátké srovnání, jinak patří do samostatného vedlejšího dílu. Dějiny, místo a život
   té doby cizí příběh nejsou, ty do dílu patří.
4. **Které místo, určuje rodina.** V každé době se mluví o vsi, kde rodina tehdy žila. Pozdější bydliště se nepředbíhá.
5. **Dovozovat se smí a má**, když to zdroj dokládá pro lidi stejného stavu, místa a doby. Vylož, jak věc fungovala,
   že to předek nejspíš dělal a kdy by nemusel.
6. **Dovozují se skutky a podmínky, ne pocity a pohnutky.** „Na robotu nejspíš chodil“ ano. „Celý rod
   hnala touha po vlastní půdě“ ne: s těmi lidmi nikdo nemluvil a každá generace žila v jiných podmínkách.
   Nehledej jeden smysl, povahu ani osud celého rodu.
7. **U každé události se ptej „proč“ a „jak“** a odpověď hledej sám, nečekej, až se zeptá uživatel.
8. **Ukotvit vždy, podrobně vysvětlit jen jednou.** Platí přes všechny díly i všechny rody, které si rodina může pustit.
   - **Ukotvení jednou větou** patří do každého dílu, kde věc zazní: „našli jsme je v gruntovních knihách, to jsou knihy
     o tom, kdo který dům držel“. Bez něj se posluchač ztratí. To není opakování.
   - **Podrobný výklad** (jaké druhy těch knih byly, kdo je psal, co se v nich najde a co ne) je jen v jednom dílu. Jinde
     stačí ukotvení a odkaz: „Podrobně jsme o tom mluvili v podcastu o Bartošových.“
   - Co je kde vyložené, vede `podcast/REJSTRIK.md`. Týká se to pramenů, robotních pravidel, měr, stavů na vsi i dějinných událostí.
9. **Ohled na lidi.** Žijící osoby a jejich soukromí vynech. Bolestné věci zemřelých (nemanželské dítě, rozvod, trest, nemoc)
   řekni věcně, bez hodnocení, a jen když s tím uživatel souhlasí.
10. **Podcast není nikdy hotový.** Všechno ukládej tak, aby šel sumář později doplnit.

## Soubory
| Kde | Co |
|---|---|
| `podcast/<rod>/RADA.md` | řada dílů, rozhodnutí uživatele, stav kroků – **po pádu číst první** |
| `podcast/<rod>/README.md` | tabulka díl → soubor, aby autor scénáře našel správný sumář |
| `podcast/<rod>/reserse/` | paměť rešerše, obsah složky popisuje `reserse.md` |
| `podcast/<rod>/<díl>/sumar.md` | sumář dílu |
| `podcast/<rod>/<díl>/scenar/` | scénář po částech a `poznamky.md` od autora |
| `podcast/<rod>/<díl>/kontrola.md` | nálezy z kontroly scénáře |
| `podcast/<rod>/<díl>/zvuk/` | namluvené části |
| `podcast/<rod>/<díl>/hodnoceni.txt`, `vrstvy.txt` | první poslech, známky posluchačů, značky vrstev |
| `podcast/<rod>/<díl>/kontrola.md`, `dotaznik.md` | nálezy a zadání oprav, otázky pro posluchače |
| `podcast/<rod>/NAVAZAT.md` | stav práce, další kroky a kde co je. Přepiš ho po každém kroku a před koncem práce, ať jde navázat po pádu |
| `podcast/MERENI.csv` | měření všech dílů všech rodů |
| `podcast/REJSTRIK.md` | který díl kterého rodu co vysvětluje podrobně a jaká věta stačí jinde; jeden pro všechny rody |
| `pracovni/podcast/<rod>/zdroje/` | stažené originály; není v gitu ani v záloze |

Všechno o konkrétní rodině patří do jejího projektu, nikdy do tohoto skillu. Prameny, na kterých díl stojí, zkopíruj z `pracovni/` i do `dokumenty/archiv/` podle pravidel projektu.

**Doptávání (kroky 1 a 4):** na nic se neptej naprázdno. Ke každé otázce dej zjištění z dat, možnosti a svoje doporučení.
Vynech, co už víš z dat, z `RADA.md` nebo z úkolů
projektu, a co si můžeš ověřit sám (přihlášení, hotový soubor). Na konci vždy nabídni **„Souhlasím se všemi návrhy, pokračuj.“** Odpovědi zapiš
do `RADA.md`, a to rovnou na správné místo: zastaralé rozhodnutí přepiš, nepřidávej pod něj opravu.

## Krok 0 – Příprava
1. Existuje-li `RADA.md`, přečti ho a pokračuj tam, kde se skončilo.
2. Udělej inventuru: předci, zdroje, které už máme, dosavadní podcasty.
3. Projdi po generacích, co rodina měla, co získala a co ztratila.
4. Polož generace na osu z `dejepis.md`: kdo prožil kterou velkou událost a kolik mu bylo. Tím vzniknou první hranice dílů
   a seznam otázek „jak tohle dolehlo na jejich ves“.

## Krok 1 – Doptání, kolo první
Rod a větev, představa o dílech, podrobné díly, rodinná vyprávění, citlivé věci.

## Krok 2 – Rešerše
Nejdůležitější a nejdelší krok, nezkracuj ho. Dějiny, místo a život té doby se zkoumají stejně důkladně jako rodina. Končí obrazy doby,
časovou osou a listy předků, které prošly oponentem, a nálezy doplněnými do rodokmenu.

## Krok 3 – Knihy k naskenování
Do `NASKENOVAT.md`: kniha, které kapitoly a proč, kde ji mají, kterého dílu se týká. Úkol zapiš i do seznamu úkolů projektu
a řekni ho uživateli, ale **nečekej na něj**. Focení vede skill `rodokmen-badatelna`. Až fotky přijdou, následuje krok 9.

## Krok 4 – Doptání, kolo druhé
Ukaž, co rešerše našla, a navrhni 2–3 podoby řady. U každého dílu: pracovní název, historické období a jeho 3–5 opěrných událostí, předci a roky,
téma, co se v rodině změnilo, nejsilnější příběhy, slabá místa, délka. K doporučené podobě přidej 2–4 úryvky po 5–10 větách, na kterých se domluví tón.

Řada má dva druhy dílů a potřebuje oba:
- **Časové díly** vedou rodinu dějinami. Jeden je zhruba jedno století a asi 40 minut. **Díl vymezují dějiny:** vezmi období
  z `dejepis.md`, které má vlastní ráz (třeba od konce třicetileté války po války Marie Terezie), a přesnou hranici posuň
  k nejbližší změně v rodině. Délka se řídí látkou: hodina je strop, a jen když to látka opravdu potřebuje. Přes hodinu navrhni rozdělení, pod 25 minut spojení nebo další rešerši.
- **Podrobné díly** zůstanou u jedné věci a jdou do hloubky: voják a jeho cesta válkou (výcvik, fronta, bitvy, zajetí, místa,
  návrat), emigrace, dětství podle vzpomínek, jedno místo. Mají vlastní rešerši a sumář stejně důkladné jako časový díl.
  Časový díl z nich řekne jen to hlavní a odkáže na ně.

**Téma** patří dílu, ne celé řadě. Je to věcná otázka na dobu, například „jak těžké bylo tehdy získat dům a jak si
s tím poradila naše rodina“. Vychází z doložených událostí a v dalším díle může být jiné.

**První díl řady musí říct, odkud to všechno víme.** Povinná část o nejstarším předkovi, jen v tomhle jednom dílu řady.
Posluchač se z ní dozví:
- kdo je nejstarší doložený předek, proč zrovna on a jak se k němu došlo, krok za krokem od známých lidí zpátky,
- jaké prameny o rodině jsou (matriky, pozemkové knihy, soupisy, urbáře, rodinné knihy), k čemu je kdo psal, koho zapsaly
  a koho vynechaly, od kterého roku jsou a kde dnes leží,
- proč se staršího předka nejspíš už nedohledá: co začíná pozdě, shořelo, ztratilo se nebo chudé lidi nezapisovalo,
- co je u něj jisté a co domněnka, kde jsme se spletli a jestli ještě existuje něco, co by pomohlo.

**Výklad o archivech samých** (druhy knih, kdo a proč je psal, jak se v nich hledá) zazní podrobně jen u prvního rodu, který
se dělá, asi 4–6 minut. U dalších rodů ta část zůstává, ale kratší, 2–3 minuty: kde jsme našli právě tyhle předky, proč
starší nenajdeme a co je u nich jiné. Každý pramen se jen ukotví jednou větou a na podrobnosti se odkáže.

## Krok 5 – Sumář
Jeden díl = jeden sumář. `python3 -I PODCAST_DIR/tools/podcast.py sumar podcast/<rod>/<díl>` ověří, že každé období má Čechy,
místo, život lidí, ženy a děti, dopad na člověka a rodinu, a že první díl má oddíl „Jak jsme předky našli“; dokud hlásí chybu, sumář nejde dál. Pak projde koly s oponentem. Nakonec projdi `podcast/REJSTRIK.md` (není-li, založ ho z hotových dílů všech rodů)
a vyplň oddíl 9: u každé věci, která v dílu zazní, buď „vyložit podrobně tady“, nebo „ukotvit větou a odkázat na díl …“.
Co se vykládá podrobně tady, zapiš do rejstříku hned, ať to další díl nepřevezme.

## Krok 6 – Scénář
Zeptej se, kdo ho napíše, a doporuč podle toho, co je k dispozici:
- **Jiný model mimo Claude Code.** Uživatel mu dá jediný soubor `sumar.md`. Řekni mu, jak má výsledek vypadat a kam ho uložit.
- **Pomocník tady.** Agent s modelem silným na text (doporuč `fable`, jinak `opus`). Dostane cestu k `sumar.md`.
  Nic nedohledává.

## Krok 7 – Kontrola scénáře
1. Přečti díl celý a porovnej se sumářem. Tvrzení, které v něm není, najdi ve zdroji a do sumáře doplň, nebo škrtni.
2. Projdi ho podle `pro_autora.md`. U každé části si odpověz: Ví posluchač, jaká je doba a co se děje v Čechách?
   Umí si představit místo a ví, co se tam tehdy dělo? Dozvěděl se, jak lidé žili a co pro ně události znamenaly? Je řečeno, čím se to dotklo rodiny?
   Část, které některá odpověď chybí, se přepíše. Světové dějiny mimo začátek dílu škrtni.
   U prvního dílu: ví posluchač, jak jsme nejstaršího předka našli, z jakých pramenů a proč starší nejspíš nebude?
   Dál: je dovozené poznat od doloženého? Je pořád jasné, o kom je řeč, kde a kdy?
   Nezůstalo „a proč?“ bez odpovědi? Nepřipisuje lidem pocity nebo jednu společnou
   pohnutku?
3. **Opakování.** `python3 -I PODCAST_DIR/tools/podcast.py opakovani podcast/<rod>/<díl>` vypíše místa, kde se mluví o věcech
   podrobně vyložených jinde. Ta místa přečti vedle dílu, na který rejstřík ukazuje, a rozhodni:
   - jedna dvě věty, aby posluchač věděl, o čem je řeč → nechat; když chybí, doplnit,
   - druhy, postupy, výjimky a historie, které už jinde zazněly, i jinými slovy → zkrátit na ukotvení a odkaz,
   - nový případ z téhle rodiny → nechat, ale bez opakovaného výkladu kolem.
   Porovnej i úvody prvních dílů všech rodů.
4. `python3 -I PODCAST_DIR/tools/podcast.py kontrola podcast/<rod>/<díl>` ukáže délku částí a hustotu jmen a letopočtů.
   Jsou to ukazatele, ne zákazy.
   **Jazykové zlozvyky:** `podcast.py zlozvyky podcast/<rod>/<díl>` vypíše vycpávková slova, opakované obraty a stejné začátky vět.
   Přidej, co jmenoval první poslech. Každý výskyt přečti ve větě: vysvětlivku jednou řekni dvojtečkou, jednou „to je“, jindy
   ji škrtni. Nenahrazuj jedno oblíbené slovo druhým a nech, co se opakuje schválně (jméno, refrén, připomenutí místa).
   Po opravě spusť příkaz znovu, nový zlozvyk často vznikne při odstraňování starého.
5. **Poměr vrstev.** Do `<díl>/vrstvy.txt` dej ke každé části řádek `01_petr: S C M R R Z`, jednu značku na odstavec podle toho,
   o čem hlavně je: `S` svět, `C` Čechy, `M` místo, `Z` život lidí, `R` rodina, `H` hledání předků. Značkuje kontrolor, ne autor.
   `podcast.py pomer podcast/<rod>/<díl>` spočítá podíly slov. Svět je jen v první části,
   v každé části jsou Čechy, místo nebo život i rodina. Hledání se do poměru nepočítá.
6. **První poslech** novým agentem bez sumáře, viz `reference/mereni.md`. Pak `podcast.py mereni podcast/<rod>/<díl>`.
7. Nálezy s návrhem oprav zapiš do `kontrola.md`. Opraví je autor, drobnosti ty. **Po každé opravě porovnej změněné věty se sumářem
   znovu.** Při žádosti o víc obrazu si autor rád přimyslí drobnost, a škrtáním výhrad vznikají falešné jistoty. Pak doplň `podcast/REJSTRIK.md`.

## Krok 8 – Zvuk
Uživatel části namluví v převodníku textu na řeč a uloží jako `zvuk/<název části>.wav`.

**Doporučení: Google AI Studio**, zdarma v prohlížeči po přihlášení účtem Google, https://aistudio.google.com/generate-speech.
Osvědčil se model `gemini-3.8-flash-tts` s hlasem **Algieba** (jeden mluvčí, prosinec 2026). Části se vkládají ručně a stahují
jako WAV. Přes API klíč je totéž placené. Modely, hlasy i limity se mění: před prací ověř, co je právě k dispozici, a nech
uživatele poslechnout minutu na zkoušku. Celý rod nechej jedním hlasem i modelem, jinak je přechod mezi částmi slyšet.

První část nechej namluvit zkusmo, hned jak je zkontrolovaná. Ukáže tón, tempo a jména, která hlas komolí, dřív než je hotový celek.

Pak:
1. Porovnej začátek a konec každé nahrávky s textem (stačí přepsat prvních a posledních deset vteřin).
2. `podcast.py namluveno podcast/<rod>/<díl>` zapamatuje texty, ke kterým je zvuk hotový.
3. `slep.py <výstup.mp3> <části…>` přidá znělku a spojí části.

**Po poslechu každého dílu** polož uživateli otázky z `reference/mereni.md`, zapiš známky a znovu spusť `podcast.py mereni`.
Než začneš další díl nebo další rod, přečti `podcast/MERENI.csv` a podle `mereni.md` rozhodni, které nejvýš dvě věci změnit.

## Krok 9 – Aktualizace
Spouštěč: nový údaj v rodokmenu, naskenovaná kniha, připomínka posluchače.
1. Nový zdroj → výpisek → list předka a časová osa → sumář. Nové údaje projdou oponentem. Zvedni verzi sumáře a vyplň oddíl Změny.
2. Autor dostane nový sumář a dosavadní scénář a přepíše jen dotčené části.
3. `podcast.py stav podcast/<rod>/<díl>` ukáže, co je potřeba znovu namluvit. Ostatní zvuk zůstává.
