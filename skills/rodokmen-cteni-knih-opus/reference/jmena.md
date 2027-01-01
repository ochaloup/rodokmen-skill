# Jména proti sobě

Totéž příjmení se v knize a v okolí opakuje, jednou čitelně a jindy ne. Porovnání je levné a najde chyby, na kterých se čtení
shodla. Pomáhá hlavně srovnání s **jinými knihami téhož místa**, samotná kniha najde málo.

`porovnej_jmena.py <čtení> --fara <precteno.tsv jiných knih místa> --slovnik data/vytezovani/jmena/<místo>.tsv --rodokmen data/osoby.py --vystup k_overeni.tsv`

| důvod | co znamená |
|---|---|
| `kniha` | ojedinělé, o písmeno se liší od častého v téže knize |
| `fara` | v jiných knihách místa není, podobné tam je |
| `nové` | v jiných knihách místa vůbec není |
| `dům` | stejná ves, číslo domu a křestní jméno, jiné příjmení, k tomu stejné jméno ženy nebo podobné příjmení |

1. **Srovnávací knihy:** všechny z téže fary nebo panství, i cizí čtení z indexu a naše `zaznamy.json`. Žádná není? Vezmi okolí.
2. **Kdy:** po rozhodnutí neshod a znovu před PR.
3. **Každý řádek na snímek**, výřezy obou podob vedle sebe. Rozhoduje nejčitelnější zápis, písmena se srovnávají s touž rukou.
4. **Stejní rodiče** (křestní jména otce a matky, blízké roky, podobné příjmení): porovnej je v celé knize i mezi sousedními
   vsemi, rodina se stěhuje nebo ji písař zapíše jinam.
5. **Verdikt:** stejné (jiný pravopis, sjednotit), oprava, jiné jméno, nejisté (`[?]` a druhá možnost).
6. **Naše rodina:** všechny její zápisy ze všech knih a stran polož vedle sebe. Stejní rodiče, dům a léta mají dát jedno
   příjmení. Liší-li se, znovu na všechny snímky.
7. **Oprav všude:** v knize, v ostatních knihách, v rodokmenu a příbězích. Odeslaný index podle `odeslani.md`.

## Slovník jmen místa
`data/vytezovani/jmena/<fara nebo panství>.tsv`, sloupce `druh podoba varianty roky kde`. Druh je příjmení, ves nebo úřad (farář,
rychtář, písař; do `roky` kdy). Varianty jsou podoby v knihách, `kde` je snímek s nejčitelnějším zápisem.
- **Slovník z jiného století nepoužívej jako rozhodčího**, rodiny i psaní jmen se mezitím změnily.
- **Zapisuj jen jména ověřená na snímku**, hned po každém kole porovnání. Co je nejisté, tam nepatří.
- **Další kniha místa** ho dostane do zadání kontroly. Kdo čte naslepo, ho nevidí, jinak by četl, co čeká.
- První slovník místa založ ze sjednocených jmen knih, které už jsou hotové.

Shoda s jinou knihou je podnět, ne důkaz: může jít o jiného člověka nebo jiný pravopis, `text` zůstává doslova. Podobu jména
neměň hromadně podle dojmu. Faráře, písaře a rychtáře porovnej i se seznamem držitelů úřadu. Špatné jméno, které je v kraji
běžné, tahle kontrola nenajde.
