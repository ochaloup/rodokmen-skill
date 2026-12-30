# Evidence po snímcích

`data/vytezovani/snimky.tsv` má jeden řádek na snímek a je jediným zdrojem stavu. Kniha se neodškrtává: hotová je, až jsou
`zapsáno` všechny její snímky na disku. Přidá-li se snímek, sama se vrátí mezi nedokončené. Log projektu drží jen rozhodnutí,
poučení a kde přesně se skončilo.

**Stavy:** nový → strojově → přečteno → zkontrolováno → zapsáno. Mimo řadu „číst znovu“ a „vyřazeno“, vždy s důvodem.

| sloupec | co do něj |
|---|---|
| `zapisu` | počet zápisů, které na snímku začínají; prázdná strana 0 a důvod v poznámce |
| `postup` | stupeň kontroly a verze tohoto skillu, podle které se četlo; po zpřísnění postupu jde vybrat, co číst znovu |
| `navazuje` | číslo snímku, na kterém useknutý zápis začíná nebo pokračuje a který nemáme |
| `rodokmen`, `index`, `mapa` | „ano“ nebo číslo PR; netýká-li se, „ne“; `rodokmen` „ano“ až po kroku 9, do té doby „část“ |

## Kde všude hledat snímky
`stav.py` vidí jen složku knihy. Snímky z dřívějšího hledání předků bývají jinde, proto před každou knihou, a znovu než napíšeš
„na disku není“:
1. Projdi celou pracovní složku projektu, složky z dřívějších kol a sezení i mezipaměť snímků. Hledej všechny podoby názvu
   (celý, zkrácený, signatura, číslo v archivu) a jména souborů jako `s12.jpg`. Pomůže i deník: které snímky už někdo četl.
2. Porovnej nalezená čísla s počtem snímků knihy v archivu. Z každého čísla vezmi největší celou stranu, náhledy, výřezy a koláže ne.
3. U každé nalezené složky otevři aspoň dva snímky a ověř, že jde o tutéž knihu a stejné číslování. Pak je zkopíruj do složky knihy.
4. Do logu napiš, kde se hledalo a která čísla opravdu chybí.

## Nové snímky do hotové knihy
Dělá se ručně po dávkách, když si o to uživatel řekne. Ostatní práce na rodokmenu jen stahuje a evidenci nemění.
1. Nové snímky dej do složky knihy (`<archiv>/<kniha>/skeny/NNNN.jpg`, nejlepší verze). U nejasných nejdřív urči knihu a číslo.
2. `stav.py najdi` vypíše nové, lepší rozlišení a sousedy useknutých zápisů. Ukaž souhrn a pak pusť s `--zapis`.
3. Přečti nové snímky a ty, které mají „číst znovu“. U lepšího rozlišení stačí místa s `[?]` a nízkou jistotou, u souseda
   useknutý zápis. Čtou naučené modely knihy, stupeň kontroly a porovnání jmen zůstávají stejné.
4. Doplňkový PR podle `odeslani.md`: v indexu jen nové řádky.

## Kontrola
- `stav.py over <kniha> <precteno.tsv>` porovná evidenci se skutečným čtením. Bez nuly nesrovnalostí kniha není hotová.
- Starší hotové knihy převezmi `stav.py napln … --cetl <přezdívka>`. Snímky bez zápisu zůstanou otevřené, dokud se neověří.
- Po každém kroku knihy `stav.py nastav` a commit.

## Zkušenosti z knih
`data/vytezovani/zkusenosti.md`, jeden řádek na písaře:
kniha a léta | pramen, jazyk, písmo | model a počet učících řádků | přesnost před a po | jména správně ve vzorku | stupeň | zkouška naslepo | co příště
Podle toho se u další knihy volí model a stupeň a upřesňují hranice. Zapisuj i neúspěch.
