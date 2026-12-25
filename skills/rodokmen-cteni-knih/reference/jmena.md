# Jména proti sobě

Totéž příjmení se v knize a v okolí opakuje, jednou čitelně a jindy ne. Porovnání je levné a najde chyby, na kterých se čtení
shodla. Pomáhá hlavně srovnání s **jinými knihami téhož místa**, samotná kniha najde málo.

`porovnej_jmena.py <čtení> --fara <precteno.tsv jiných knih místa> --rodokmen data/osoby.py --vystup k_overeni.tsv`

| důvod | co znamená |
|---|---|
| `kniha` | ojedinělé, o písmeno se liší od častého v téže knize |
| `fara` | v jiných knihách místa není, podobné tam je |
| `nové` | v jiných knihách místa vůbec není |
| `dům` | stejná ves, číslo domu a křestní jméno, jiné příjmení, k tomu stejné jméno ženy nebo podobné příjmení |

1. **Srovnávací knihy:** všechny z téže fary nebo panství, i cizí čtení z indexu a naše `zaznamy.json`. Žádná není? Vezmi okolí.
2. **Kdy:** po rozhodnutí neshod a znovu před PR.
3. **Každý řádek na snímek**, výřezy obou podob vedle sebe. Rozhoduje nejčitelnější zápis, písmena se srovnávají s touž rukou.
4. **Verdikt:** stejné (jiný pravopis, sjednotit), oprava, jiné jméno, nejisté (`[?]` a druhá možnost).
5. **Naše rodina:** všechny její zápisy ze všech knih a stran polož vedle sebe. Stejní rodiče, dům a léta mají dát jedno
   příjmení. Liší-li se, znovu na všechny snímky.
6. **Oprav všude:** v knize, v ostatních knihách, v rodokmenu a příbězích. Odeslaný index podle `odeslani.md`.

Shoda s jinou knihou je podnět, ne důkaz: může jít o jiného člověka nebo jiný pravopis, `text` zůstává doslova. Podobu jména
neměň hromadně podle dojmu. Faráře, písaře a rychtáře porovnej i se seznamem držitelů úřadu. Špatné jméno, které je v kraji
běžné, tahle kontrola nenajde.
