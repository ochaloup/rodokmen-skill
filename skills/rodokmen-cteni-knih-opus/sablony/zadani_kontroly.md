# Kontrola strojového čtení: <kniha>, úsek <úsek>, stupeň <A/B>

Pramen: <co to je, jazyk, písmo, sloupce, vzor jednoho zápisu>. Ruka: <písmena, zkratky, formule, podpisy>. Místa: <jak je psané = dnešní název>.
**Vstup:** strojová čtení `<soubory>`, seznam jmen místa `<soubor>`, snímky `<složka skenů>/NNNN.jpg`.
Výřez: `python3 -I <CTENI_DIR>/tools/pasy.py <složka skenů> pom_<úsek>/a.png 60R:0.03-0.24`, otevři nástrojem Read. Nikdy nečti z celé zmenšené strany.

**Stupeň B:** každý zápis porovnej s výřezem slovo po slovu a oprav ho.
**Stupeň A:** na výřezu ověř neshody modelů, jména, která seznam nezná, všechna data a čísla, okraje, škrty a každý zápis, který nedává smysl. Zbytek převezmi.
- Rozhoduje snímek, ne shoda modelů. První písmeno příjmení a číslice ověř ve zvětšení. Formuli nedoplňuj šablonou.
- Zkontroluj, že model nevynechal zápis: počet na stranu proti obrázku.
- Nerozhodnuté: `[?]`, do `ostatni` „lze číst i …“ a řádek do `nerozhodnuto_<úsek>.tsv` (strana, pořadí, slovo, možnosti, výřez).

**Výstup** `konec_<úsek>.tsv`, sloupce a pravidla: <zkopírovat Výstup ze `zadani_cteni.md`>. V `cetl` uveď model stroje i Opus.
Piš po každé straně. Nic mimo svou složku neměň, nic nestahuj, necommituj, další agenty nespouštěj.
**Zpráva česky, nejvýš 15 řádků:** zápisů, kolik oprav proti stroji (jména, data, ostatní), časté záměny, nejistá místa, zajímavosti.
