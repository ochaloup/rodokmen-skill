# Odeslání do indexu a mapy

**Bez hotové kontroly čtení se větev nezakládá.** Do logu nejdřív: kolik zápisů a řádků prošlo z kolika, kolik se opravilo, kdo četl.

## Pokaždé znovu načíst pravidla
`git fetch upstream` v obou klonech a číst z `upstream/main`, ne z forku ani z paměti:
- **matriky-index:** `CONTRIBUTING.md`, `AGENTS.md`, `docs/FORMAT.md`, `.github/pull_request_template.md`,
- **mapa-matrik:** `docs/PRISPIVANI.md`, `docs/FORMAT.md`.

O formátu a kontrole rozhodují ony. O tom, kdy se ptát a co smíš spustit nebo odeslat, rozhoduje uživatel a tento skill.

## Větev
1. Neposlal knihu mezitím někdo jiný? (`upstream/main`, otevřené PR a issue „Čtu: …“.)
2. Větev v samostatném worktree z čerstvého `upstream/main`, název bez příjmení rodiny.
3. **Index:** řádky, které jsou v `main`, se nemění ani nemažou. Oprava jen způsobem, který dovolují pravidla projektu, jinak poznámkou.
   `cetl` = přezdívka, model/effort a datum (přezdívku si projekt drží ve `STAV.md`, chybí-li, zeptej se). Hranice stáří 100 a 75 let.
4. **Mapa:** body z hotového čtení, bez jmen a bez odhadů. V klíči bodu i místo: na snímku mohou být dvě vsi v témže roce.
   Žádný cizí bod nesmí ubýt. PR, který projde kontrolou, se **sloučí sám**, proto vše zkontroluj předem.
5. Skeny, modely ani údaje o rodině do větve nepatří.

## Co hlídat ve formátu
Rozhoduje aktuální `docs/FORMAT.md`; tohle správce vracel nejčastěji:
- **Konec řádku** v `text` je `|` bez mezer. Slovo přes dva řádky `Gete|nowicz`, bez dělicího znaménka. Sloupce tabulky odděluj ` ¦ `.
- **`snimky.tsv`** patří jen ke knihám z Porta fontium (pořadí na portálu → soubor obrázku). Vyrobí ho nástroj v indexu.
- **Žádný výklad** v `osoby` a `ostatni`: ne „nejspíš“, „zřejmě omyl“, „týž jako“, příbuzenství odjinud. Co je nejisté, má `[?]` nebo „lze číst i …“.
- **`precteno_cele`** jen u snímků, ze kterých jsou opravdu všechny zápisy.

Zápis do větve (nic neodesílají, nejdřív bez úprav vypíšou, co nesedí):
`do_indexu.py <konečné.tsv> <worktree>/knihy/<archiv>/<kniha> --cetl "<přezdívka + model/effort datum>"` a
`do_mapy.py <konečné.tsv> <worktree>/data/<archiv>/<kniha>.json --kdo <účet>`, u knihy dělené po vsích s `--oddily`; po kontrole `--zapis`.

## Před odesláním
- `python3 tools/kontrola.py` i po commitu `--zmeny upstream/main`; u mapy `python3 tools/kontrola_pr.py upstream/main HEAD <účet>`. Nula chyb.
- Znovu `git fetch upstream` a zkouška konfliktu.
- Projdi diff: jen naše knihy, žádný cizí řádek změněný.
- Čísla do popisu počítej ze souborů ve větvi. Popis podle šablony, u každého políčka víš, čím je doložené. V popisu napiš, že četl Claude.

## Po odeslání
- Zkontroluj výsledek kontroly na GitHubu, chybu oprav hned.
- **Výtka správce:** ověř ji na snímku, najdi celý ten druh chyb ve všech knihách, oprav a navrhni uživateli pravidlo do skillu.
  Odpověď správci jen na pokyn uživatele.
