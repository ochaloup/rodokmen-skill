# Čtení ze snímku: <kniha>, <úsek nebo seznam zápisů>

Pramen: <co to je, jazyk, písmo, sloupce, vzor jednoho zápisu>. Ruka: <písmena, zkratky, formule, podpisy>. Místa: <jak je psané = dnešní název>.
Snímky `<složka skenů>/NNNN.jpg`, dvoustrana L a R. Výřez: `python3 -I <CTENI_DIR>/tools/pasy.py <složka skenů> pom_<úsek>/a.png 60R:0.03-0.24 60R:0.21-0.42`, otevři nástrojem Read; drobné písmo a jména zvětši víc (`:x0-x1`). Nikdy nečti z celé zmenšené strany.
Neotvírej strojové čtení, cizí výstupy ani data rodokmenu, ať čteš bez předpokladu.

Čti každý zápis celý: všechny osoby, vztahy, povolání, místa, čísla, okraje, škrty, pozdější poznámky. První písmeno příjmení a číslice ověř ve zvětšení. Formuli nepiš šablonou. Zápis patří tam, kde začíná; useknutý označ v `ostatni`.

## Výstup
`zapisy_<úsek>.tsv`, hlavička a sloupce oddělené tabulátorem: `snimek datum typ obec osoby ostatni jistota cetl odkaz text`
- `snimek` 60R; `datum` 1723-01-17, bez dne 1723-01; `typ` a role osob podle `docs/FORMAT.md` indexu.
- `obec` dnešní název a číslo domu, jen jisté.
- `osoby` dnešními jmény v 1. pádě, `role: jméno; role: jméno`. Vztah, který v zápisu není, sem nepatří.
- `ostatni` oddělené středníkem: ostatní lidé, povolání, částky, poznámky. Jen co je v zápisu, žádný výklad.
- `jistota` vysoká/střední/nízká; nejisté čtení `[?]`. `cetl`: `<přezdívka> + <model>/<effort> <datum>`; `odkaz` prázdný.
- `text`: celý zápis doslovně, konce řádků ` / `, sloupce ` | `, zkratky nerozepsané, `[škrtnuto: …]`, `[poznámka: …]`.

Piš po každé straně přímo z výřezu. Na konci zkontroluj sloupce, data a počet zápisů na stranu. Nic mimo svou složku neměň, nic nestahuj, necommituj, další agenty nespouštěj.
**Zpráva česky, nejvýš 15 řádků:** počet zápisů, nejistá místa a jména, odchylky v datech, zajímavosti.
